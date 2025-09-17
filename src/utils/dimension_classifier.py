"""
Dimension Classifier - Detect if material is measured lineally or by area
"""
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
import re

from .logger import get_logger

logger = get_logger(__name__)


@dataclass
class DimensionClassification:
    """Classification result for material dimensions"""
    measurement_type: str  # 'linear', 'area', 'volume', 'piece'
    primary_dimension: str  # 'length', 'area', 'volume', 'count'
    unit_type: str  # 'feet', 'inches', 'square_feet', 'square_inches', etc.
    calculation_method: str  # How to calculate totals
    description: str  # Human readable description


class DimensionClassifier:
    """
    Classify materials by their measurement type:
    - Linear: PTR, pipes, beams (measured by length)
    - Area: Plates, sheets (measured by area) 
    - Volume: Concrete, fill material (measured by volume)
    - Piece: Bolts, fasteners (counted by quantity)
    """
    
    def __init__(self):
        # Material type to measurement classification
        self.material_classifications = {
            'PTR': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'HSS': {
                'measurement_type': 'linear', 
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'IPE': {
                'measurement_type': 'linear',
                'primary_dimension': 'length', 
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'PIPE': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet', 
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'ANGLE': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths', 
                'description': 'Measured by linear feet'
            },
            'CHANNEL': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'PLATE': {
                'measurement_type': 'area',
                'primary_dimension': 'area',
                'unit_type': 'square_feet',
                'calculation_method': 'sum_areas',
                'description': 'Measured by square feet'
            },
            'SHEET': {
                'measurement_type': 'area',
                'primary_dimension': 'area', 
                'unit_type': 'square_feet',
                'calculation_method': 'sum_areas',
                'description': 'Measured by square feet'
            },
            'BOLT': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            },
            'REBAR': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'EVA_FOAM': {
                'measurement_type': 'area',
                'primary_dimension': 'area',
                'unit_type': 'square_feet',
                'calculation_method': 'sum_areas',
                'description': 'Measured by square feet'
            },
            'LONA_INDUSTRIAL': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'VELCRO': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'STACKING_CAP': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            },
            'TEXTIL': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            },
            'PLASTICO_EPDM': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'REFUERZO': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            },
            'AGARRADERA': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            },
            'PUNTABROCA': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            },
            'CANAL_FORMADO': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            }
        }
        
        # Keywords that indicate specific measurement types
        self.measurement_keywords = {
            'linear': [
                'linear', 'lineal', 'length', 'longitud', 'long', 
                'feet', 'foot', 'ft', 'pies', 'metros', 'm',
                'running', 'corriente'
            ],
            'area': [
                'area', 'square', 'cuadrado', 'sq', 'sf', 'ft²', 'm²',
                'sheet', 'lamina', 'plate', 'placa', 'plancha'
            ],
            'volume': [
                'volume', 'cubic', 'cubico', 'cu', 'cf', 'ft³', 'm³',
                'yard', 'yarda', 'concrete', 'concreto'
            ],
            'piece': [
                'piece', 'pieces', 'pcs', 'each', 'ea', 'pieza', 'piezas',
                'unit', 'units', 'unidad', 'unidades'
            ]
        }
    
    def classify_material(self, material_type: str, 
                         dimensions: Dict[str, float],
                         original_text: str = "") -> DimensionClassification:
        """
        Classify how a material should be measured
        
        Args:
            material_type: Material type (PTR, PLATE, etc.)
            dimensions: Dictionary of dimensions
            original_text: Original description text
        
        Returns:
            DimensionClassification object
        """
        # Start with default classification for material type
        if material_type in self.material_classifications:
            base_classification = self.material_classifications[material_type].copy()
        else:
            # Default classification
            base_classification = {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            }
        
        # Override based on text analysis
        text_classification = self._analyze_text_for_measurement_type(original_text)
        if text_classification:
            base_classification.update(text_classification)
        
        # Override based on dimensions analysis  
        dim_classification = self._analyze_dimensions_for_measurement_type(
            material_type, dimensions
        )
        if dim_classification:
            base_classification.update(dim_classification)
        
        return DimensionClassification(**base_classification)
    
    def _analyze_text_for_measurement_type(self, text: str) -> Optional[Dict]:
        """Analyze text for measurement type indicators"""
        if not text:
            return None
            
        text_lower = text.lower()
        
        # Count keyword occurrences for each measurement type
        scores = {}
        for measurement_type, keywords in self.measurement_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                scores[measurement_type] = score
        
        if not scores:
            return None
        
        # Get the measurement type with highest score
        best_type = max(scores.keys(), key=lambda k: scores[k])
        
        classification_map = {
            'linear': {
                'measurement_type': 'linear',
                'primary_dimension': 'length',
                'unit_type': 'feet',
                'calculation_method': 'sum_lengths',
                'description': 'Measured by linear feet'
            },
            'area': {
                'measurement_type': 'area',
                'primary_dimension': 'area',
                'unit_type': 'square_feet', 
                'calculation_method': 'sum_areas',
                'description': 'Measured by square feet'
            },
            'volume': {
                'measurement_type': 'volume',
                'primary_dimension': 'volume',
                'unit_type': 'cubic_feet',
                'calculation_method': 'sum_volumes',
                'description': 'Measured by cubic feet'
            },
            'piece': {
                'measurement_type': 'piece',
                'primary_dimension': 'count',
                'unit_type': 'pieces',
                'calculation_method': 'sum_quantities',
                'description': 'Counted by pieces'
            }
        }
        
        return classification_map.get(best_type)
    
    def _analyze_dimensions_for_measurement_type(self, material_type: str, 
                                               dimensions: Dict[str, float]) -> Optional[Dict]:
        """Analyze dimensions to infer measurement type"""
        
        if not dimensions:
            return None
        
        # Special case: Plates with width and length but no explicit length dimension
        # should be treated as area-based
        if material_type in ['PLATE', 'SHEET']:
            if 'width' in dimensions and 'length' in dimensions:
                # Has both width and length - definitely area-based
                return {
                    'measurement_type': 'area',
                    'primary_dimension': 'area', 
                    'unit_type': 'square_feet',
                    'calculation_method': 'sum_areas',
                    'description': 'Measured by square feet (width × length)'
                }
            elif len([k for k in dimensions.keys() if k not in ['thickness']]) == 2:
                # Has two non-thickness dimensions - probably area
                return {
                    'measurement_type': 'area',
                    'primary_dimension': 'area',
                    'unit_type': 'square_feet', 
                    'calculation_method': 'sum_areas',
                    'description': 'Measured by square feet'
                }
        
        # Linear materials with explicit length
        if material_type in ['PTR', 'HSS', 'PIPE', 'ANGLE', 'CHANNEL', 'IPE']:
            if 'length' in dimensions:
                return {
                    'measurement_type': 'linear',
                    'primary_dimension': 'length',
                    'unit_type': 'feet',
                    'calculation_method': 'sum_lengths',
                    'description': 'Measured by linear feet'
                }
        
        return None
    
    def calculate_measurement_value(self, material_type: str,
                                  dimensions: Dict[str, float],
                                  quantity: int,
                                  classification: DimensionClassification) -> Tuple[float, str]:
        """
        Calculate the measurement value based on classification
        
        Returns:
            Tuple of (measurement_value, unit_description)
        """
        
        if classification.calculation_method == 'sum_lengths':
            length = dimensions.get('length', 0)
            total_length = length * quantity
            return total_length, f"{total_length:.2f} linear feet"
        
        elif classification.calculation_method == 'sum_areas':
            # Calculate area from available dimensions
            area = self._calculate_area(dimensions)
            total_area = area * quantity
            return total_area, f"{total_area:.2f} square feet"
        
        elif classification.calculation_method == 'sum_volumes':
            # Calculate volume from available dimensions
            volume = self._calculate_volume(dimensions)
            total_volume = volume * quantity
            return total_volume, f"{total_volume:.2f} cubic feet"
        
        elif classification.calculation_method == 'sum_quantities':
            return float(quantity), f"{quantity} pieces"
        
        else:
            # Fallback to quantity
            return float(quantity), f"{quantity} units"
    
    def _calculate_area(self, dimensions: Dict[str, float]) -> float:
        """Calculate area from dimensions"""
        
        # Method 1: Explicit width × length
        if 'width' in dimensions and 'length' in dimensions:
            area_inches = dimensions['width'] * dimensions['length']
            return area_inches / 144  # Convert to square feet
        
        # Method 2: Two largest non-thickness dimensions
        non_thickness_dims = {k: v for k, v in dimensions.items() 
                             if k not in ['thickness', 'gauge']}
        
        if len(non_thickness_dims) >= 2:
            dim_values = sorted(non_thickness_dims.values(), reverse=True)
            area_inches = dim_values[0] * dim_values[1]  
            return area_inches / 144  # Convert to square feet
        
        # Method 3: Single dimension squared (square sheet)
        if len(non_thickness_dims) == 1:
            dim_value = list(non_thickness_dims.values())[0]
            area_inches = dim_value * dim_value
            return area_inches / 144
        
        return 0.0
    
    def _calculate_volume(self, dimensions: Dict[str, float]) -> float:
        """Calculate volume from dimensions"""
        
        # Need at least 3 dimensions for volume
        if len(dimensions) >= 3:
            dim_values = list(dimensions.values())
            volume_inches = dim_values[0] * dim_values[1] * dim_values[2]
            return volume_inches / 1728  # Convert to cubic feet
        
        return 0.0
    
    def get_aggregation_key(self, material_type: str,
                          base_dimensions: Dict[str, float],
                          classification: DimensionClassification) -> str:
        """
        Generate aggregation key based on measurement type
        
        For linear materials: group by cross-section (exclude length)
        For area materials: group by thickness only
        For piece materials: group by all specifications
        """
        
        if classification.measurement_type == 'linear':
            # Group by cross-section, exclude length
            key_dimensions = {k: v for k, v in base_dimensions.items() 
                            if k != 'length'}
        
        elif classification.measurement_type == 'area':
            # Group by thickness only (area will be summed)
            key_dimensions = {k: v for k, v in base_dimensions.items() 
                            if k in ['thickness', 'gauge']}
        
        elif classification.measurement_type == 'volume':
            # Group by material type only (volumes will be summed)
            key_dimensions = {}
        
        else:  # piece
            # Group by exact specifications
            key_dimensions = base_dimensions.copy()
        
        # Sort dimensions for consistent keys
        dim_parts = []
        for key in sorted(key_dimensions.keys()):
            value = key_dimensions[key]
            # Format numeric values with precision, strings as-is
            if isinstance(value, (int, float)):
                dim_parts.append(f"{key}:{value:.3f}")
            else:
                dim_parts.append(f"{key}:{value}")
        
        return f"{material_type}_{classification.measurement_type}_{'_'.join(dim_parts)}"
    
    def format_measurement_description(self, classification: DimensionClassification,
                                     measurement_value: float) -> str:
        """Format measurement for display"""
        
        if classification.measurement_type == 'linear':
            feet = measurement_value
            inches = measurement_value * 12
            return f"{feet:.2f} linear feet ({inches:.1f} inches)"
        
        elif classification.measurement_type == 'area':
            return f"{measurement_value:.2f} square feet"
        
        elif classification.measurement_type == 'volume':
            return f"{measurement_value:.2f} cubic feet"
        
        else:  # piece
            return f"{int(measurement_value)} pieces"