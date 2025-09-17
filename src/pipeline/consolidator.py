"""
Material Consolidator - Stage 5: Final aggregation and consolidation of materials
"""
import pandas as pd
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict
import hashlib

from .review_interface import ReviewEntry, ReviewSessionData
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ConsolidatedMaterial:
    """A consolidated material entry with aggregated quantities"""
    material_key: str  # Unique identifier for grouping
    material_type: str
    description: str
    espesor: Optional[float]
    ancho: Optional[float]
    largo: Optional[float]
    
    # Aggregated values
    total_quantity: float
    total_length: Optional[float]  # For linear materials
    total_area: Optional[float]    # For sheet materials
    total_weight: Optional[float]  # If density available
    
    # Source tracking
    source_entries: List[str]  # IDs of original entries
    source_pages: List[int]
    occurrence_count: int
    
    # Confidence and validation
    consolidation_confidence: float
    needs_validation: bool = False


@dataclass
class ConsolidationResult:
    """Results from material consolidation"""
    consolidated_materials: List[ConsolidatedMaterial]
    original_material_count: int
    consolidated_material_count: int
    consolidation_ratio: float
    total_quantity: float
    total_length: Optional[float]
    total_area: Optional[float]
    consolidation_summary: Dict
    warnings: List[str]


class MaterialConsolidator:
    """
    Stage 5: Consolidate and aggregate similar materials
    Groups materials by type and dimensions, calculates totals
    """
    
    def __init__(self):
        # Material density table (kg/m³) for weight calculations
        self.material_densities = {
            'PTR': 7850,    # Steel
            'PLACA': 7850,  # Steel plate
            'HSS': 7850,    # Hollow structural steel
            'ANGULO': 7850, # Steel angle
            'VIGA': 7850,   # Steel beam
            'TUBO': 7850,   # Steel tube
            'BARRA': 7850,  # Steel bar
            'SOLERA': 7850, # Steel flat bar
            'FB': 7850,     # Flat bar
            'PL': 7850,     # Plate
            'RB': 7850,     # Round bar
            'HRS': 7850,    # Hot rolled steel
        }
        
        # Linear materials (measured by length)
        self.linear_materials = {'PTR', 'HSS', 'ANGULO', 'VIGA', 'TUBO', 'BARRA', 'SOLERA', 'FB', 'RB'}
        
        # Sheet materials (measured by area)  
        self.sheet_materials = {'PLACA', 'PL'}
        
        # Tolerance for dimension matching (inches)
        self.dimension_tolerance = 0.001
    
    def consolidate_materials(self, review_session: ReviewSessionData) -> ConsolidationResult:
        """
        Consolidate materials from review session
        
        Args:
            review_session: Completed review session data
            
        Returns:
            ConsolidationResult with aggregated materials
        """
        logger.info(f"Starting consolidation of {review_session.total_materials} materials")
        
        # Group materials by similarity
        material_groups = self._group_similar_materials(review_session.entries)
        logger.info(f"Grouped materials into {len(material_groups)} unique groups")
        
        # Consolidate each group
        consolidated_materials = []
        warnings = []
        
        for group_key, entries in material_groups.items():
            try:
                consolidated = self._consolidate_material_group(entries, group_key)
                consolidated_materials.append(consolidated)
                
                logger.debug(f"Consolidated {len(entries)} entries into '{consolidated.description}' "
                           f"(qty: {consolidated.total_quantity})")
                
            except Exception as e:
                warning_msg = f"Error consolidating group {group_key}: {str(e)}"
                logger.warning(warning_msg)
                warnings.append(warning_msg)
        
        # Calculate totals and statistics
        result = self._calculate_consolidation_result(
            consolidated_materials, 
            review_session.total_materials,
            warnings
        )
        
        logger.info(f"Consolidation completed: {result.original_material_count} → {result.consolidated_material_count} materials "
                   f"(ratio: {result.consolidation_ratio:.1%})")
        
        return result
    
    def _group_similar_materials(self, entries: List[ReviewEntry]) -> Dict[str, List[ReviewEntry]]:
        """Group materials by similarity (type + dimensions)"""
        
        groups = defaultdict(list)
        
        for entry in entries:
            # Create grouping key based on material properties
            group_key = self._create_material_key(entry)
            groups[group_key].append(entry)
            
            logger.debug(f"Material {entry.id} assigned to group: {group_key}")
        
        return dict(groups)
    
    def _create_material_key(self, entry: ReviewEntry) -> str:
        """Create unique key for grouping similar materials"""
        
        # Base components
        components = [
            entry.material_type.upper(),
            self._round_dimension(entry.espesor),
            self._round_dimension(entry.ancho)
        ]
        
        # For linear materials, don't include length in grouping key
        # (different lengths of same cross-section should be grouped)
        if entry.material_type not in self.linear_materials:
            components.append(self._round_dimension(entry.largo))
        
        # Create hash of components
        key_string = "|".join(str(c) for c in components)
        return hashlib.md5(key_string.encode()).hexdigest()[:8]
    
    def _round_dimension(self, dimension: Optional[float]) -> str:
        """Round dimension to tolerance for grouping"""
        
        if dimension is None:
            return "None"
        
        # Round to 3 decimal places for grouping
        return f"{dimension:.3f}"
    
    def _consolidate_material_group(self, entries: List[ReviewEntry], group_key: str) -> ConsolidatedMaterial:
        """Consolidate a group of similar materials"""
        
        if not entries:
            raise ValueError("Cannot consolidate empty group")
        
        # Use first entry as template
        template = entries[0]
        
        # Calculate aggregated quantities
        total_quantity = sum(entry.quantity or 1 for entry in entries)
        
        # Calculate total length for linear materials
        total_length = None
        if template.material_type in self.linear_materials:
            total_length = sum(
                (entry.largo or 0) * (entry.quantity or 1) 
                for entry in entries 
                if entry.largo is not None
            )
            if total_length == 0:
                total_length = None
        
        # Calculate total area for sheet materials
        total_area = None
        if template.material_type in self.sheet_materials:
            total_area = sum(
                (entry.ancho or 0) * (entry.largo or 0) * (entry.quantity or 1)
                for entry in entries
                if entry.ancho and entry.largo
            )
            if total_area == 0:
                total_area = None
        
        # Calculate weight if possible
        total_weight = self._calculate_total_weight(template, total_length, total_area, total_quantity)
        
        # Source tracking
        source_entries = [entry.id for entry in entries]
        source_pages = sorted(list(set(entry.page_number for entry in entries)))
        
        # Calculate consolidation confidence
        consolidation_confidence = sum(entry.confidence_score for entry in entries) / len(entries)
        
        # Determine if validation is needed
        needs_validation = any(entry.needs_review for entry in entries) or len(entries) > 5
        
        # Create representative description
        description = self._create_consolidated_description(template)
        
        return ConsolidatedMaterial(
            material_key=group_key,
            material_type=template.material_type,
            description=description,
            espesor=template.espesor,
            ancho=template.ancho,
            largo=template.largo if template.material_type not in self.linear_materials else None,
            total_quantity=total_quantity,
            total_length=total_length,
            total_area=total_area,
            total_weight=total_weight,
            source_entries=source_entries,
            source_pages=source_pages,
            occurrence_count=len(entries),
            consolidation_confidence=consolidation_confidence,
            needs_validation=needs_validation
        )
    
    def _create_consolidated_description(self, template: ReviewEntry) -> str:
        """Create consolidated description for material"""
        
        parts = [template.material_type]
        
        if template.espesor:
            parts.append(f"espesor {template.espesor}")
        if template.ancho:
            parts.append(f"ancho {template.ancho}")
        if template.largo and template.material_type not in self.linear_materials:
            parts.append(f"largo {template.largo}")
        
        return " ".join(parts)
    
    def _calculate_total_weight(self, template: ReviewEntry, total_length: Optional[float], 
                              total_area: Optional[float], total_quantity: float) -> Optional[float]:
        """Calculate total weight if density is available"""
        
        density = self.material_densities.get(template.material_type)
        if not density:
            return None
        
        try:
            if total_length and template.espesor and template.ancho:
                # Linear material: volume = length × cross_section_area
                cross_section_area = template.espesor * template.ancho * 0.0254 * 0.0254  # in² to m²
                volume = total_length * 0.0254 * cross_section_area  # Convert inches to meters
                return volume * density  # kg
            
            elif total_area and template.espesor:
                # Sheet material: volume = area × thickness
                area_m2 = total_area * 0.0254 * 0.0254  # in² to m²
                thickness_m = template.espesor * 0.0254  # in to m
                volume = area_m2 * thickness_m
                return volume * density  # kg
            
        except (TypeError, ValueError):
            pass
        
        return None
    
    def _calculate_consolidation_result(self, consolidated_materials: List[ConsolidatedMaterial],
                                      original_count: int, warnings: List[str]) -> ConsolidationResult:
        """Calculate final consolidation statistics"""
        
        consolidated_count = len(consolidated_materials)
        consolidation_ratio = 1 - (consolidated_count / original_count) if original_count > 0 else 0
        
        total_quantity = sum(mat.total_quantity for mat in consolidated_materials)
        
        total_length = sum(
            mat.total_length for mat in consolidated_materials 
            if mat.total_length is not None
        )
        total_length = total_length if total_length > 0 else None
        
        total_area = sum(
            mat.total_area for mat in consolidated_materials
            if mat.total_area is not None  
        )
        total_area = total_area if total_area > 0 else None
        
        # Summary by material type
        consolidation_summary = self._create_consolidation_summary(consolidated_materials)
        
        return ConsolidationResult(
            consolidated_materials=consolidated_materials,
            original_material_count=original_count,
            consolidated_material_count=consolidated_count,
            consolidation_ratio=consolidation_ratio,
            total_quantity=total_quantity,
            total_length=total_length,
            total_area=total_area,
            consolidation_summary=consolidation_summary,
            warnings=warnings
        )
    
    def _create_consolidation_summary(self, materials: List[ConsolidatedMaterial]) -> Dict:
        """Create summary statistics by material type"""
        
        summary = {}
        
        by_type = defaultdict(list)
        for material in materials:
            by_type[material.material_type].append(material)
        
        for material_type, type_materials in by_type.items():
            type_summary = {
                'count': len(type_materials),
                'total_quantity': sum(m.total_quantity for m in type_materials),
                'total_occurrences': sum(m.occurrence_count for m in type_materials)
            }
            
            # Add length for linear materials
            if material_type in self.linear_materials:
                type_length = sum(m.total_length for m in type_materials if m.total_length)
                if type_length > 0:
                    type_summary['total_length'] = type_length
            
            # Add area for sheet materials  
            if material_type in self.sheet_materials:
                type_area = sum(m.total_area for m in type_materials if m.total_area)
                if type_area > 0:
                    type_summary['total_area'] = type_area
            
            summary[material_type] = type_summary
        
        return summary
    
    def export_consolidation_report(self, result: ConsolidationResult) -> pd.DataFrame:
        """Export consolidation results as DataFrame for reporting"""
        
        data = []
        
        for material in result.consolidated_materials:
            row = {
                'Tipo': material.material_type,
                'Descripción': material.description,
                'Espesor': material.espesor,
                'Ancho': material.ancho,
                'Largo': material.largo,
                'Cantidad Total': material.total_quantity,
                'Longitud Total': material.total_length,
                'Área Total': material.total_area,
                'Peso Total (kg)': material.total_weight,
                'Ocurrencias': material.occurrence_count,
                'Páginas Fuente': ', '.join(map(str, material.source_pages)),
                'Confianza': f"{material.consolidation_confidence:.2f}",
                'Necesita Validación': material.needs_validation
            }
            data.append(row)
        
        df = pd.DataFrame(data)
        
        # Sort by material type and quantity
        df = df.sort_values(['Tipo', 'Cantidad Total'], ascending=[True, False])
        
        return df