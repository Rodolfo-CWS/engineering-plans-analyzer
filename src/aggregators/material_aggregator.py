"""
Material Aggregator - Intelligent grouping and aggregation of materials
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import logging

from ..parsers.material_parser import ParsedMaterial
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MaterialGroup:
    """Aggregated group of similar materials"""
    material_key: str
    material_type: str
    base_dimensions: Dict[str, float]
    total_quantity: int
    total_length: float
    entries: List['MaterialEntry'] = field(default_factory=list)
    confidence: float = 0.0
    normalized_description: str = ""
    unit_weight_estimate: Optional[float] = None
    total_weight_estimate: Optional[float] = None
    measurement_type: str = 'piece'  # 'linear', 'area', 'volume', 'piece'
    total_measurement_value: float = 0.0  # Total measurement (length, area, volume, etc.)
    measurement_unit: str = ""  # Unit description
    
    # New separated description fields for calculations
    material_description: str = ""  # Descriptive text in Spanish
    thickness_inches: Optional[float] = None  # Espesor en pulgadas
    length_inches: Optional[float] = None  # Largo en pulgadas
    width_inches: Optional[float] = None  # Ancho en pulgadas (only for area materials)
    measurement_category: str = ""  # "Lineal" or "Área"


@dataclass
class MaterialEntry:
    """Individual material entry within a group"""
    original_text: str
    page_number: int
    quantity: int
    length: float
    dimensions: Dict[str, float]
    confidence: float
    source_metadata: Dict
    measurement_value: float = 0.0  # Individual measurement value
    measurement_description: str = ""  # Description of measurement


class MaterialAggregator:
    """
    Intelligent aggregation engine for materials
    Handles complex grouping, deduplication, and summation logic
    """
    
    def __init__(self):
        self.material_weights = self._initialize_weight_database()
    
    def aggregate_materials(self, parsed_materials: List[Tuple[ParsedMaterial, int]]) -> Dict[str, MaterialGroup]:
        """
        Aggregate materials by type and dimensions
        
        Args:
            parsed_materials: List of (ParsedMaterial, page_number) tuples
        
        Returns:
            Dictionary of MaterialGroup objects keyed by material_key
        """
        logger.info(f"Aggregating {len(parsed_materials)} material entries")
        
        # Group materials by material_key
        groups = defaultdict(list)
        
        for material, page_number in parsed_materials:
            if material:
                groups[material.material_key].append((material, page_number))
        
        # Create aggregated groups
        aggregated_groups = {}
        
        for material_key, material_entries in groups.items():
            group = self._create_material_group(material_key, material_entries)
            if group:
                aggregated_groups[material_key] = group
                logger.debug(f"Created group {material_key}: {group.total_quantity} pcs, {group.total_length:.2f} length")
        
        logger.info(f"Created {len(aggregated_groups)} aggregated material groups")
        return aggregated_groups
    
    def _create_material_group(self, material_key: str, 
                             material_entries: List[Tuple[ParsedMaterial, int]]) -> Optional[MaterialGroup]:
        """Create a MaterialGroup from similar materials"""
        
        if not material_entries:
            return None
        
        # Get the first material as a template
        template_material, _ = material_entries[0]
        
        # Initialize group
        group = MaterialGroup(
            material_key=material_key,
            material_type=template_material.normalized_type,
            base_dimensions=self._extract_base_dimensions(template_material.dimensions),
            total_quantity=0,
            total_length=0.0,
            entries=[],
            confidence=0.0,
            measurement_type=template_material.measurement_type,
            total_measurement_value=0.0,
            measurement_unit=""
        )
        
        # Aggregate all entries
        total_confidence = 0.0
        total_measurement_value = 0.0
        
        for material, page_number in material_entries:
            # Create entry
            length = material.dimensions.get('length', 0.0)
            entry = MaterialEntry(
                original_text=material.original_text,
                page_number=page_number,
                quantity=material.quantity,
                length=length,
                dimensions=material.dimensions,
                confidence=material.confidence,
                source_metadata=material.parsing_metadata,
                measurement_value=material.measurement_value,
                measurement_description=material.measurement_description
            )
            
            group.entries.append(entry)
            
            # Accumulate totals
            group.total_quantity += material.quantity
            group.total_length += length * material.quantity
            total_measurement_value += material.measurement_value
            total_confidence += material.confidence
        
        # Set aggregated measurement values
        group.total_measurement_value = total_measurement_value
        
        # Set measurement unit from template
        if template_material.measurement_description:
            # Extract unit from description 
            if "linear feet" in template_material.measurement_description:
                group.measurement_unit = "linear feet"
            elif "square feet" in template_material.measurement_description:
                group.measurement_unit = "square feet"
            elif "cubic feet" in template_material.measurement_description:
                group.measurement_unit = "cubic feet"
            elif "pieces" in template_material.measurement_description:
                group.measurement_unit = "pieces"
            else:
                group.measurement_unit = "units"
        
        # Calculate average confidence
        group.confidence = total_confidence / len(material_entries)
        
        # Generate normalized description
        group.normalized_description = self._generate_normalized_description(group)
        
        # Generate separated description fields
        self._generate_separated_description(group)
        
        # Estimate weights if possible
        self._estimate_weights(group)
        
        return group
    
    def _extract_base_dimensions(self, dimensions: Dict[str, float]) -> Dict[str, float]:
        """Extract base dimensions (excluding length) for grouping"""
        return {k: v for k, v in dimensions.items() if k != 'length'}
    
    def _generate_normalized_description(self, group: MaterialGroup) -> str:
        """Generate a normalized description for the material group"""
        
        material_type = group.material_type
        dims = group.base_dimensions
        
        if material_type == 'PTR':
            if 'width' in dims and 'height' in dims and 'thickness' in dims:
                return f"PTR {dims['width']:.3f}\" × {dims['height']:.3f}\" × {dims['thickness']:.3f}\""
        
        elif material_type == 'IPE':
            if 'height' in dims:
                return f"IPE {int(dims['height'])}"
        
        elif material_type == 'ANGLE':
            if 'leg1' in dims and 'leg2' in dims and 'thickness' in dims:
                return f"ANGLE {dims['leg1']:.3f}\" × {dims['leg2']:.3f}\" × {dims['thickness']:.3f}\""
        
        elif material_type == 'PLATE':
            if 'thickness' in dims and 'width' in dims:
                return f"PLATE {dims['thickness']:.3f}\" × {dims['width']:.3f}\""
        
        elif material_type == 'PIPE':
            if 'diameter' in dims:
                schedule = dims.get('schedule', '')
                if schedule:
                    return f"PIPE {dims['diameter']:.3f}\" SCH {int(schedule)}"
                else:
                    return f"PIPE {dims['diameter']:.3f}\""
        
        # Fallback
        dim_str = " × ".join(f"{v:.3f}" for v in dims.values())
        return f"{material_type} {dim_str}" if dim_str else material_type
    
    def _generate_separated_description(self, group: MaterialGroup):
        """Generate separated description fields for calculations"""
        
        material_type = group.material_type
        dims = group.base_dimensions
        
        # Determine measurement category
        if material_type in ['PTR', 'HSS', 'IPE', 'PIPE', 'ANGLE', 'CHANNEL', 'REBAR']:
            group.measurement_category = "Lineal"
        elif material_type in ['PLATE', 'SHEET']:
            group.measurement_category = "Área"
        else:
            group.measurement_category = "Pieza"
        
        # Extract dimensions
        thickness = dims.get('thickness', dims.get('gauge_thickness', dims.get('wall_thickness')))
        
        # For linear materials (PTR, HSS, etc.)
        if group.measurement_category == "Lineal":
            group.thickness_inches = thickness
            group.length_inches = group.total_length  # Use total aggregated length
            group.width_inches = None  # Not applicable for linear materials
            
            # Generate Spanish description
            if material_type == 'PTR':
                width = dims.get('width', 0)
                height = dims.get('height', 0)
                if thickness and width and height:
                    group.material_description = f"PTR de {width:.2f}\"×{height:.2f}\" con {thickness:.3f} pulg de espesor"
                else:
                    group.material_description = f"PTR {self._format_dimensions_text(dims)}"
            
            elif material_type == 'HSS':
                width = dims.get('width', 0)
                height = dims.get('height', 0)
                if thickness and width and height:
                    group.material_description = f"HSS de {width:.2f}\"×{height:.2f}\" con {thickness:.3f} pulg de espesor"
                else:
                    group.material_description = f"HSS {self._format_dimensions_text(dims)}"
            
            elif material_type == 'PIPE':
                diameter = dims.get('diameter', 0)
                if thickness and diameter:
                    group.material_description = f"Tubo de {diameter:.2f}\" diámetro con {thickness:.3f} pulg de espesor"
                else:
                    group.material_description = f"Tubo {self._format_dimensions_text(dims)}"
            
            elif material_type == 'ANGLE':
                leg1 = dims.get('leg1', 0)
                leg2 = dims.get('leg2', 0)
                if thickness and leg1 and leg2:
                    group.material_description = f"Ángulo de {leg1:.2f}\"×{leg2:.2f}\" con {thickness:.3f} pulg de espesor"
                else:
                    group.material_description = f"Ángulo {self._format_dimensions_text(dims)}"
            
            else:
                group.material_description = f"{material_type} {self._format_dimensions_text(dims)}"
        
        # For area materials (PLATE, SHEET)
        elif group.measurement_category == "Área":
            group.thickness_inches = thickness
            
            # For area materials, try to extract individual piece dimensions
            width = dims.get('width', 0)
            length = dims.get('length', 0)
            
            # If we have individual piece dimensions, use them
            if width > 0 and length > 0:
                group.length_inches = length
                group.width_inches = width
            else:
                # Try to extract from first entry if available
                if group.entries:
                    first_entry = group.entries[0]
                    entry_dims = first_entry.dimensions
                    group.length_inches = entry_dims.get('length', 0)
                    group.width_inches = entry_dims.get('width', 0)
            
            # Generate Spanish description
            if material_type == 'PLATE':
                if thickness:
                    if group.length_inches and group.width_inches:
                        group.material_description = f"Placa de espesor {thickness:.3f} pulg"
                    else:
                        group.material_description = f"Placa de espesor {thickness:.3f} pulg"
                else:
                    group.material_description = f"Placa {self._format_dimensions_text(dims)}"
            
            elif material_type == 'SHEET':
                if thickness:
                    group.material_description = f"Lámina de espesor {thickness:.3f} pulg"
                else:
                    group.material_description = f"Lámina {self._format_dimensions_text(dims)}"
            
            else:
                group.material_description = f"{material_type} {self._format_dimensions_text(dims)}"
        
        # For piece materials
        else:
            group.thickness_inches = thickness
            group.length_inches = dims.get('length')
            group.width_inches = dims.get('width')
            group.material_description = f"{material_type} {self._format_dimensions_text(dims)}"
    
    def _format_dimensions_text(self, dims: Dict[str, float]) -> str:
        """Format dimensions for text display"""
        if not dims:
            return ""
        
        dim_parts = []
        for key, value in dims.items():
            if key in ['width', 'height', 'diameter', 'leg1', 'leg2']:
                dim_parts.append(f"{value:.2f}\"")
            elif key in ['thickness', 'gauge_thickness', 'wall_thickness']:
                dim_parts.append(f"espesor {value:.3f}\"")
        
        return " × ".join(dim_parts) if dim_parts else str(list(dims.values())[0]) if dims else ""
    
    def _estimate_weights(self, group: MaterialGroup):
        """Estimate material weights based on dimensions and material type"""
        
        try:
            material_type = group.material_type
            dims = group.base_dimensions
            
            if material_type == 'PTR' and all(k in dims for k in ['width', 'height', 'thickness']):
                # PTR weight calculation (simplified)
                # Weight per foot ≈ (outer perimeter - inner perimeter) * thickness * steel_density
                outer_perimeter = 2 * (dims['width'] + dims['height'])
                inner_perimeter = 2 * ((dims['width'] - 2*dims['thickness']) + 
                                     (dims['height'] - 2*dims['thickness']))
                cross_sectional_area = (outer_perimeter - inner_perimeter) * dims['thickness']
                
                # Steel density ≈ 0.284 lb/in³
                steel_density = 0.284
                weight_per_inch = cross_sectional_area * steel_density
                
                group.unit_weight_estimate = weight_per_inch  # lbs per inch
                group.total_weight_estimate = weight_per_inch * group.total_length
            
            elif material_type == 'PLATE' and all(k in dims for k in ['thickness', 'width']):
                # Plate weight per linear foot
                steel_density = 0.284  # lb/in³
                cross_sectional_area = dims['thickness'] * dims['width']
                weight_per_inch = cross_sectional_area * steel_density
                
                group.unit_weight_estimate = weight_per_inch
                group.total_weight_estimate = weight_per_inch * group.total_length
            
            # Add more material types as needed
            
        except Exception as e:
            logger.warning(f"Could not estimate weight for {group.material_key}: {e}")
    
    def _initialize_weight_database(self) -> Dict[str, Dict]:
        """Initialize database of material weights and properties"""
        return {
            'steel_density': 0.284,  # lb/in³
            'aluminum_density': 0.098,  # lb/in³
            'standard_ptr_weights': {
                # Add standard PTR weights per foot
            },
            'standard_ipe_weights': {
                # Add standard IPE weights per meter
            }
        }
    
    def detect_anomalies(self, groups: Dict[str, MaterialGroup]) -> List[Dict]:
        """
        Detect potential anomalies in aggregated data
        Returns list of anomaly descriptions
        """
        anomalies = []
        
        for material_key, group in groups.items():
            # Check for unusually high quantities
            if group.total_quantity > 100:
                anomalies.append({
                    'type': 'high_quantity',
                    'material_key': material_key,
                    'description': f"High quantity detected: {group.total_quantity} pieces",
                    'severity': 'warning'
                })
            
            # Check for unusually long lengths
            if group.total_length > 1000:  # > 1000 inches
                anomalies.append({
                    'type': 'high_length',
                    'material_key': material_key,
                    'description': f"High total length: {group.total_length:.1f} inches",
                    'severity': 'warning'
                })
            
            # Check for low confidence entries
            low_confidence_entries = [e for e in group.entries if e.confidence < 0.5]
            if len(low_confidence_entries) > 0:
                anomalies.append({
                    'type': 'low_confidence',
                    'material_key': material_key,
                    'description': f"{len(low_confidence_entries)} entries with low confidence",
                    'severity': 'info'
                })
            
            # Check for missing dimensions
            if not group.base_dimensions:
                anomalies.append({
                    'type': 'missing_dimensions',
                    'material_key': material_key,
                    'description': "Material has no parsed dimensions",
                    'severity': 'error'
                })
        
        return anomalies
    
    def generate_summary_statistics(self, groups: Dict[str, MaterialGroup]) -> Dict:
        """Generate summary statistics for the aggregation"""
        
        total_materials = len(groups)
        total_entries = sum(len(group.entries) for group in groups.values())
        total_quantity = sum(group.total_quantity for group in groups.values())
        total_weight = sum(group.total_weight_estimate or 0 for group in groups.values())
        
        # Calculate confidence distribution
        all_confidences = []
        for group in groups.values():
            all_confidences.extend(entry.confidence for entry in group.entries)
        
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0
        
        # Material type distribution
        type_distribution = defaultdict(int)
        for group in groups.values():
            type_distribution[group.material_type] += group.total_quantity
        
        return {
            'total_material_groups': total_materials,
            'total_entries_processed': total_entries,
            'total_quantity': total_quantity,
            'total_estimated_weight_lbs': total_weight,
            'average_confidence': avg_confidence,
            'material_type_distribution': dict(type_distribution),
            'groups_with_weights': sum(1 for g in groups.values() if g.total_weight_estimate),
            'groups_without_dimensions': sum(1 for g in groups.values() if not g.base_dimensions)
        }
    
    def export_detailed_breakdown(self, groups: Dict[str, MaterialGroup]) -> List[Dict]:
        """Export detailed breakdown for reporting"""
        
        breakdown = []
        
        for group in groups.values():
            group_data = {
                'material_key': group.material_key,
                'material_type': group.material_type,
                'normalized_description': group.normalized_description,
                'total_quantity': group.total_quantity,
                'total_length_inches': group.total_length,
                'total_length_feet': group.total_length / 12,
                'unit_weight_lbs_per_inch': group.unit_weight_estimate,
                'total_weight_lbs': group.total_weight_estimate,
                'confidence': group.confidence,
                'entry_count': len(group.entries),
                'base_dimensions': group.base_dimensions,
                'entries': [
                    {
                        'page': entry.page_number,
                        'original_text': entry.original_text,
                        'quantity': entry.quantity,
                        'length': entry.length,
                        'confidence': entry.confidence
                    }
                    for entry in group.entries
                ]
            }
            breakdown.append(group_data)
        
        # Sort by total quantity descending
        breakdown.sort(key=lambda x: x['total_quantity'], reverse=True)
        
        return breakdown