"""
Review Interface - Stage 4: Manual review and editing of extracted materials
"""
import pandas as pd
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict

from .dimension_analyzer import AnalyzedMaterial, DimensionAnalysisResult
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ReviewEntry:
    """Single entry in the review interface"""
    id: str
    description: str
    quantity: Optional[float]
    espesor: Optional[float]
    ancho: Optional[float]
    largo: Optional[float]
    material_type: str
    page_number: int
    confidence_score: float
    needs_review: bool
    user_edited: bool = False
    user_notes: str = ""


@dataclass
class ReviewSessionData:
    """Complete review session data"""
    entries: List[ReviewEntry]
    total_materials: int
    materials_needing_review: int
    review_completion_rate: float
    session_metadata: Dict


class ReviewInterface:
    """
    Stage 4: Manual review interface for dimension editing
    Provides data structures and methods for user review of extracted materials
    """
    
    def __init__(self):
        self.current_session = None
        
    def create_review_session(self, analysis_results: List[DimensionAnalysisResult]) -> ReviewSessionData:
        """
        Create a review session from dimension analysis results
        
        Args:
            analysis_results: Results from DimensionAnalyzer
            
        Returns:
            ReviewSessionData ready for user interface
        """
        logger.info(f"Creating review session from {len(analysis_results)} analysis results")
        
        all_entries = []
        total_materials = 0
        materials_needing_review = 0
        
        for result in analysis_results:
            for analyzed_material in result.analyzed_materials:
                entry = self._convert_to_review_entry(analyzed_material)
                all_entries.append(entry)
                total_materials += 1
                
                if entry.needs_review:
                    materials_needing_review += 1
        
        review_completion_rate = 0.0  # Initially no reviews completed
        
        session_metadata = {
            "created_timestamp": pd.Timestamp.now().isoformat(),
            "total_analysis_results": len(analysis_results),
            "extraction_methods_used": self._get_extraction_methods_summary(analysis_results)
        }
        
        self.current_session = ReviewSessionData(
            entries=all_entries,
            total_materials=total_materials,
            materials_needing_review=materials_needing_review,
            review_completion_rate=review_completion_rate,
            session_metadata=session_metadata
        )
        
        logger.info(f"Review session created: {total_materials} materials, "
                   f"{materials_needing_review} need review ({materials_needing_review/total_materials*100:.1f}%)")
        
        return self.current_session
    
    def get_review_dataframe(self, session_data: Optional[ReviewSessionData] = None) -> pd.DataFrame:
        """
        Convert review session to pandas DataFrame for display/editing
        
        Args:
            session_data: Review session data, uses current session if None
            
        Returns:
            DataFrame with editable columns
        """
        if session_data is None:
            session_data = self.current_session
            
        if session_data is None:
            return pd.DataFrame()
        
        # Convert entries to DataFrame
        data = []
        for entry in session_data.entries:
            data.append({
                'ID': entry.id,
                'Descripción': entry.description,
                'Cantidad': entry.quantity if entry.quantity is not None else 1,
                'Espesor': entry.espesor,
                'Ancho': entry.ancho,
                'Largo': entry.largo,
                'Tipo': entry.material_type,
                'Página': entry.page_number,
                'Confianza': entry.confidence_score,
                'Necesita Revisión': entry.needs_review,
                'Editado por Usuario': entry.user_edited,
                'Notas': entry.user_notes
            })
        
        df = pd.DataFrame(data)
        logger.info(f"Created review DataFrame with {len(df)} rows")
        return df
    
    def update_from_dataframe(self, df: pd.DataFrame, session_data: Optional[ReviewSessionData] = None) -> ReviewSessionData:
        """
        Update review session from edited DataFrame
        
        Args:
            df: Edited DataFrame with user changes
            session_data: Session to update, uses current session if None
            
        Returns:
            Updated ReviewSessionData
        """
        if session_data is None:
            session_data = self.current_session
            
        if session_data is None:
            raise ValueError("No session data available")
        
        logger.info(f"Updating review session from DataFrame with {len(df)} rows")
        
        # Update entries from DataFrame
        updated_entries = []
        
        for i, row in df.iterrows():
            # Find corresponding entry by ID
            original_entry = None
            for entry in session_data.entries:
                if entry.id == row['ID']:
                    original_entry = entry
                    break
            
            if original_entry is None:
                logger.warning(f"Could not find original entry for ID: {row['ID']}")
                continue
            
            # Check if dimensions were modified
            dimensions_changed = (
                original_entry.espesor != row.get('Espesor') or
                original_entry.ancho != row.get('Ancho') or
                original_entry.largo != row.get('Largo') or
                original_entry.quantity != row.get('Cantidad')
            )
            
            # Create updated entry
            updated_entry = ReviewEntry(
                id=row['ID'],
                description=row['Descripción'],
                quantity=row.get('Cantidad'),
                espesor=row.get('Espesor'),
                ancho=row.get('Ancho'),
                largo=row.get('Largo'),
                material_type=row.get('Tipo', original_entry.material_type),
                page_number=row.get('Página', original_entry.page_number),
                confidence_score=row.get('Confianza', original_entry.confidence_score),
                needs_review=row.get('Necesita Revisión', original_entry.needs_review),
                user_edited=original_entry.user_edited or dimensions_changed,
                user_notes=row.get('Notas', original_entry.user_notes)
            )
            
            updated_entries.append(updated_entry)
            
            if dimensions_changed:
                logger.debug(f"Material {updated_entry.id} was edited by user")
        
        # Calculate new completion rate
        user_edited_count = sum(1 for entry in updated_entries if entry.user_edited)
        materials_needing_review = sum(1 for entry in updated_entries if entry.needs_review)
        
        if materials_needing_review > 0:
            review_completion_rate = user_edited_count / materials_needing_review
        else:
            review_completion_rate = 1.0  # No materials need review
        
        # Update session data
        updated_session = ReviewSessionData(
            entries=updated_entries,
            total_materials=len(updated_entries),
            materials_needing_review=materials_needing_review,
            review_completion_rate=review_completion_rate,
            session_metadata=session_data.session_metadata
        )
        
        self.current_session = updated_session
        
        logger.info(f"Review session updated: {user_edited_count} materials edited, "
                   f"completion rate: {review_completion_rate:.1%}")
        
        return updated_session
    
    def get_materials_needing_review(self, session_data: Optional[ReviewSessionData] = None) -> pd.DataFrame:
        """Get only materials that need review"""
        
        if session_data is None:
            session_data = self.current_session
            
        if session_data is None:
            return pd.DataFrame()
        
        review_entries = [entry for entry in session_data.entries if entry.needs_review]
        
        if not review_entries:
            logger.info("No materials need review")
            return pd.DataFrame()
        
        # Convert to simplified DataFrame focused on review
        data = []
        for entry in review_entries:
            data.append({
                'ID': entry.id,
                'Descripción': entry.description[:50] + "..." if len(entry.description) > 50 else entry.description,
                'Espesor': entry.espesor,
                'Ancho': entry.ancho, 
                'Largo': entry.largo,
                'Confianza': f"{entry.confidence_score:.2f}",
                'Razón': self._get_review_reason(entry)
            })
        
        df = pd.DataFrame(data)
        logger.info(f"Found {len(df)} materials needing review")
        return df
    
    def get_session_summary(self, session_data: Optional[ReviewSessionData] = None) -> Dict:
        """Get summary statistics for review session"""
        
        if session_data is None:
            session_data = self.current_session
            
        if session_data is None:
            return {}
        
        summary = {
            "total_materials": session_data.total_materials,
            "materials_needing_review": session_data.materials_needing_review,
            "review_completion_rate": session_data.review_completion_rate,
            "materials_with_dimensions": sum(1 for entry in session_data.entries 
                                           if any([entry.espesor, entry.ancho, entry.largo])),
            "materials_by_type": self._count_by_material_type(session_data.entries),
            "confidence_distribution": self._get_confidence_distribution(session_data.entries),
            "pages_processed": len(set(entry.page_number for entry in session_data.entries))
        }
        
        return summary
    
    def _convert_to_review_entry(self, analyzed_material: AnalyzedMaterial) -> ReviewEntry:
        """Convert AnalyzedMaterial to ReviewEntry"""
        
        # Safe quantity parsing
        quantity = None
        if analyzed_material.raw_material.quantity:
            try:
                quantity = float(analyzed_material.raw_material.quantity)
            except (ValueError, TypeError):
                # Try to extract number from string
                import re
                qty_str = str(analyzed_material.raw_material.quantity)
                number_match = re.search(r'\d+(?:\.\d+)?', qty_str)
                if number_match:
                    try:
                        quantity = float(number_match.group())
                    except ValueError:
                        quantity = 1.0  # Default to 1 if can't parse
                else:
                    quantity = 1.0  # Default to 1 if no number found
        
        return ReviewEntry(
            id=analyzed_material.raw_material.id_value,
            description=analyzed_material.raw_material.description,
            quantity=quantity,
            espesor=analyzed_material.dimensions.espesor,
            ancho=analyzed_material.dimensions.ancho,
            largo=analyzed_material.dimensions.largo,
            material_type=analyzed_material.material_type,
            page_number=analyzed_material.raw_material.source_page,
            confidence_score=(analyzed_material.dimensions.confidence + analyzed_material.material_confidence) / 2,
            needs_review=analyzed_material.needs_review
        )
    
    def _get_extraction_methods_summary(self, analysis_results: List[DimensionAnalysisResult]) -> Dict:
        """Get summary of extraction methods used"""
        
        methods = {}
        for result in analysis_results:
            for material in result.analyzed_materials:
                method = material.dimensions.extraction_method
                methods[method] = methods.get(method, 0) + 1
        
        return methods
    
    def _get_review_reason(self, entry: ReviewEntry) -> str:
        """Get human-readable reason why material needs review"""
        
        if entry.confidence_score < 0.5:
            return "Baja confianza"
        elif entry.material_type == "UNKNOWN":
            return "Tipo desconocido"
        elif not any([entry.espesor, entry.ancho, entry.largo]):
            return "Sin dimensiones"
        else:
            return "Revisión sugerida"
    
    def _count_by_material_type(self, entries: List[ReviewEntry]) -> Dict:
        """Count materials by type"""
        
        counts = {}
        for entry in entries:
            counts[entry.material_type] = counts.get(entry.material_type, 0) + 1
        
        return counts
    
    def _get_confidence_distribution(self, entries: List[ReviewEntry]) -> Dict:
        """Get confidence score distribution"""
        
        high = sum(1 for entry in entries if entry.confidence_score >= 0.8)
        medium = sum(1 for entry in entries if 0.5 <= entry.confidence_score < 0.8)
        low = sum(1 for entry in entries if entry.confidence_score < 0.5)
        
        return {"high": high, "medium": medium, "low": low}