"""
Report Generator - Create structured reports from aggregated materials
"""
from typing import Dict, List, Optional
import pandas as pd
from datetime import datetime
import json
from pathlib import Path

from .material_aggregator import MaterialGroup
from ..utils.logger import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    """
    Generate various types of reports from aggregated material data
    """
    
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def generate_excel_report(self, groups: Dict[str, MaterialGroup], 
                            filename: Optional[str] = None) -> str:
        """
        Generate comprehensive Excel report with multiple sheets
        
        Returns:
            Path to generated Excel file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"material_analysis_{timestamp}.xlsx"
        
        filepath = self.output_dir / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Sheet 1: Summary by Material Type
            summary_df = self._create_summary_dataframe(groups)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Sheet 2: Detailed Material List
            detailed_df = self._create_detailed_dataframe(groups)
            detailed_df.to_excel(writer, sheet_name='Detailed List', index=False)
            
            # Sheet 3: Page-by-Page Breakdown
            page_breakdown_df = self._create_page_breakdown_dataframe(groups)
            page_breakdown_df.to_excel(writer, sheet_name='Page Breakdown', index=False)
            
            # Sheet 4: Weight Estimates
            weight_df = self._create_weight_estimates_dataframe(groups)
            if not weight_df.empty:
                weight_df.to_excel(writer, sheet_name='Weight Estimates', index=False)
            
            # Sheet 5: Quality & Confidence
            quality_df = self._create_quality_dataframe(groups)
            quality_df.to_excel(writer, sheet_name='Quality Analysis', index=False)
        
        logger.info(f"Excel report generated: {filepath}")
        return str(filepath)
    
    def generate_json_report(self, groups: Dict[str, MaterialGroup], 
                           filename: Optional[str] = None) -> str:
        """Generate JSON report for API/web consumption"""
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"material_analysis_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        # Convert to serializable format
        report_data = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'total_groups': len(groups),
                'total_entries': sum(len(group.entries) for group in groups.values())
            },
            'summary': self._generate_json_summary(groups),
            'materials': []
        }
        
        for group in groups.values():
            material_data = {
                'material_key': group.material_key,
                'material_type': group.material_type,
                'description': getattr(group, 'material_description', group.normalized_description),
                'measurement_category': getattr(group, 'measurement_category', 'N/A'),
                'thickness_inches': round(getattr(group, 'thickness_inches', 0), 3) if getattr(group, 'thickness_inches', None) else None,
                'length_inches': round(getattr(group, 'length_inches', 0), 3) if getattr(group, 'length_inches', None) else None,
                'width_inches': round(getattr(group, 'width_inches', 0), 3) if getattr(group, 'width_inches', None) else None,
                'normalized_description': group.normalized_description,
                'total_quantity': group.total_quantity,
                'total_length_inches': round(group.total_length, 3),
                'total_length_feet': round(group.total_length / 12, 3),
                'confidence': round(group.confidence, 3),
                'base_dimensions': {k: round(v, 3) for k, v in group.base_dimensions.items()},
                'weight_estimates': {
                    'unit_weight_lbs_per_inch': round(group.unit_weight_estimate, 3) if group.unit_weight_estimate else None,
                    'total_weight_lbs': round(group.total_weight_estimate, 3) if group.total_weight_estimate else None
                },
                'entries': [
                    {
                        'page': entry.page_number,
                        'original_text': entry.original_text,
                        'quantity': entry.quantity,
                        'length': round(entry.length, 3),
                        'confidence': round(entry.confidence, 3)
                    }
                    for entry in group.entries
                ]
            }
            report_data['materials'].append(material_data)
        
        # Sort by quantity
        report_data['materials'].sort(key=lambda x: x['total_quantity'], reverse=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"JSON report generated: {filepath}")
        return str(filepath)
    
    def generate_csv_summary(self, groups: Dict[str, MaterialGroup], 
                           filename: Optional[str] = None) -> str:
        """Generate simple CSV summary for easy import"""
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"material_summary_{timestamp}.csv"
        
        filepath = self.output_dir / filename
        
        summary_df = self._create_summary_dataframe(groups)
        summary_df.to_csv(filepath, index=False)
        
        logger.info(f"CSV summary generated: {filepath}")
        return str(filepath)
    
    def _create_summary_dataframe(self, groups: Dict[str, MaterialGroup]) -> pd.DataFrame:
        """Create summary DataFrame grouped by material type"""
        
        data = []
        for group in groups.values():
            data.append({
                'Material Type': group.material_type,
                'Description': getattr(group, 'material_description', group.normalized_description),
                'Total Quantity (pcs)': group.total_quantity,
                'Thickness (inches)': round(getattr(group, 'thickness_inches', 0), 3) if getattr(group, 'thickness_inches', None) else 'N/A',
                'Length (inches)': round(getattr(group, 'length_inches', 0), 2) if getattr(group, 'length_inches', None) else 'N/A',
                'Width (inches)': round(getattr(group, 'width_inches', 0), 2) if getattr(group, 'width_inches', None) else 'N/A',
                'Category': getattr(group, 'measurement_category', 'N/A'),
                'Total Length (inches)': round(group.total_length, 2),
                'Total Length (feet)': round(group.total_length / 12, 2),
                'Weight (lbs)': round(group.total_weight_estimate, 2) if group.total_weight_estimate else 'N/A',
                'Confidence': f"{group.confidence:.1%}",
                'Source Pages': ', '.join(str(e.page_number) for e in group.entries),
                'Entry Count': len(group.entries)
            })
        
        df = pd.DataFrame(data)
        
        # Sort by material type, then by quantity
        df = df.sort_values(['Material Type', 'Total Quantity (pcs)'], ascending=[True, False])
        
        return df
    
    def _create_detailed_dataframe(self, groups: Dict[str, MaterialGroup]) -> pd.DataFrame:
        """Create detailed DataFrame with all entries"""
        
        data = []
        for group in groups.values():
            for entry in group.entries:
                data.append({
                    'Material Type': group.material_type,
                    'Description': getattr(group, 'material_description', group.normalized_description),
                    'Category': getattr(group, 'measurement_category', 'N/A'),
                    'Thickness (inches)': round(getattr(group, 'thickness_inches', 0), 3) if getattr(group, 'thickness_inches', None) else 'N/A',
                    'Original Text': entry.original_text,
                    'Page': entry.page_number,
                    'Quantity': entry.quantity,
                    'Length (inches)': round(entry.length, 3),
                    'Length (feet)': round(entry.length / 12, 3),
                    'Dimensions': str(entry.dimensions),
                    'Confidence': f"{entry.confidence:.1%}",
                    'Material Key': group.material_key
                })
        
        df = pd.DataFrame(data)
        df = df.sort_values(['Material Type', 'Page'])
        
        return df
    
    def _create_page_breakdown_dataframe(self, groups: Dict[str, MaterialGroup]) -> pd.DataFrame:
        """Create page-by-page breakdown"""
        
        # Collect all entries by page
        page_data = {}
        for group in groups.values():
            for entry in group.entries:
                page = entry.page_number
                if page not in page_data:
                    page_data[page] = []
                
                page_data[page].append({
                    'Material Type': group.material_type,
                    'Description': group.normalized_description,
                    'Original Text': entry.original_text,
                    'Quantity': entry.quantity,
                    'Length': entry.length,
                    'Confidence': entry.confidence
                })
        
        # Create DataFrame
        data = []
        for page, entries in sorted(page_data.items()):
            for entry in entries:
                data.append({
                    'Page': page,
                    'Material Type': entry['Material Type'],
                    'Description': entry['Description'],
                    'Original Text': entry['Original Text'],
                    'Quantity': entry['Quantity'],
                    'Length (inches)': round(entry['Length'], 3),
                    'Confidence': f"{entry['Confidence']:.1%}"
                })
        
        return pd.DataFrame(data)
    
    def _create_weight_estimates_dataframe(self, groups: Dict[str, MaterialGroup]) -> pd.DataFrame:
        """Create weight estimates DataFrame"""
        
        data = []
        for group in groups.values():
            if group.total_weight_estimate:
                data.append({
                    'Material Type': group.material_type,
                    'Description': group.normalized_description,
                    'Total Quantity': group.total_quantity,
                    'Total Length (inches)': round(group.total_length, 2),
                    'Unit Weight (lbs/inch)': round(group.unit_weight_estimate, 4) if group.unit_weight_estimate else None,
                    'Total Weight (lbs)': round(group.total_weight_estimate, 2),
                    'Base Dimensions': str(group.base_dimensions)
                })
        
        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values('Total Weight (lbs)', ascending=False)
        
        return df
    
    def _create_quality_dataframe(self, groups: Dict[str, MaterialGroup]) -> pd.DataFrame:
        """Create quality and confidence analysis DataFrame"""
        
        data = []
        for group in groups.values():
            confidences = [entry.confidence for entry in group.entries]
            
            data.append({
                'Material Type': group.material_type,
                'Description': group.normalized_description,
                'Entry Count': len(group.entries),
                'Average Confidence': f"{sum(confidences) / len(confidences):.1%}",
                'Min Confidence': f"{min(confidences):.1%}",
                'Max Confidence': f"{max(confidences):.1%}",
                'Low Confidence Entries': sum(1 for c in confidences if c < 0.5),
                'Has Dimensions': 'Yes' if group.base_dimensions else 'No',
                'Has Weight Estimate': 'Yes' if group.total_weight_estimate else 'No'
            })
        
        df = pd.DataFrame(data)
        df = df.sort_values('Average Confidence', ascending=False)
        
        return df
    
    def _generate_json_summary(self, groups: Dict[str, MaterialGroup]) -> Dict:
        """Generate summary statistics for JSON report"""
        
        total_quantity = sum(group.total_quantity for group in groups.values())
        total_weight = sum(group.total_weight_estimate or 0 for group in groups.values())
        total_entries = sum(len(group.entries) for group in groups.values())
        
        # Material type distribution
        type_counts = {}
        for group in groups.values():
            if group.material_type not in type_counts:
                type_counts[group.material_type] = 0
            type_counts[group.material_type] += group.total_quantity
        
        # Confidence distribution
        all_confidences = []
        for group in groups.values():
            all_confidences.extend(entry.confidence for entry in group.entries)
        
        return {
            'total_material_groups': len(groups),
            'total_quantity': total_quantity,
            'total_estimated_weight_lbs': round(total_weight, 2),
            'total_entries_processed': total_entries,
            'average_confidence': round(sum(all_confidences) / len(all_confidences), 3) if all_confidences else 0,
            'material_type_distribution': type_counts,
            'groups_with_weights': sum(1 for g in groups.values() if g.total_weight_estimate),
            'high_confidence_entries': sum(1 for c in all_confidences if c >= 0.8),
            'low_confidence_entries': sum(1 for c in all_confidences if c < 0.5)
        }