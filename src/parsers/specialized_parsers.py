"""
Specialized Material Parsers - Type-specific parsing logic
"""
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from .dimension_parser import ParsedDimensions
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MaterialDimensions:
    """Structured material dimensions with validation"""
    material_type: str
    dimensions: Dict[str, float]
    confidence: float
    original_text: str
    
    
class SpecializedParsers:
    """
    Collection of specialized parsers for specific material types
    Based on analysis of industrial drawing patterns
    """
    
    def __init__(self):
        self.parsers = {
            'PLATE': self._parse_plate,
            'HRS': self._parse_plate,  # Hot Rolled Steel plates
            'FLAT_BAR': self._parse_flat_bar,
            'FB': self._parse_flat_bar,  # Flat Bar
            'HSS': self._parse_hss,
            'ROUND_BAR': self._parse_round_bar,
            'RB': self._parse_round_bar,  # Round Bar
            'PIPE': self._parse_pipe,
            'TUBO': self._parse_pipe  # Spanish for pipe
        }
    
    def parse_material(self, text: str, material_type: str) -> Optional[MaterialDimensions]:
        """
        Parse material using specialized parser for the type
        
        Args:
            text: Material description text
            material_type: Identified material type
            
        Returns:
            MaterialDimensions or None if parsing failed
        """
        if material_type in self.parsers:
            return self.parsers[material_type](text)
        
        # Fallback to generic parsing
        return self._parse_generic(text, material_type)
    
    def _parse_plate(self, text: str) -> Optional[MaterialDimensions]:
        """
        Parse PLATE specifications
        Pattern: "PL .250 X 9.20 X 16.88 LG. - H.R.S."
        Format: PL thickness X width X length
        """
        patterns = [
            # PL thickness X width X length LG. - material
            r'pl\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*lg\.?\s*-\s*(.*)',
            # PL thickness X width X length
            r'pl\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)',
            # thickness X width X length - H.R.S (more flexible)
            r'(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*.*?h\.?r\.?s\.?',
            # Just numbers with X separators followed by LG or H.R.S
            r'(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*lg\.?',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                groups = match.groups()
                if len(groups) >= 3:
                    try:
                        thickness = self._parse_decimal(groups[0])
                        width = self._parse_decimal(groups[1])
                        length = self._parse_decimal(groups[2])
                        
                        # Validate dimensions (thickness should be small)
                        if thickness > 5.0:  # Unlikely thickness > 5"
                            continue
                            
                        confidence = 0.9 if 'pl' in text.lower() else 0.8
                        
                        return MaterialDimensions(
                            material_type='PLATE',
                            dimensions={
                                'thickness': thickness,
                                'width': width,
                                'length': length
                            },
                            confidence=confidence,
                            original_text=text
                        )
                    except ValueError:
                        continue
        
        return None
    
    def _parse_flat_bar(self, text: str) -> Optional[MaterialDimensions]:
        """
        Parse FLAT BAR specifications
        Pattern: "FB .25 X 2.00 X 62.89 - FLAT BAR"
        Format: FB thickness X width X length
        """
        patterns = [
            # FB thickness X width X length - FLAT BAR
            r'fb\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*.*?flat\s*bar',
            # FB thickness X width X length
            r'fb\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)',
            # thickness X width X length - FLAT BAR
            r'(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*.*?flat\s*bar',
            # Any pattern with FLAT BAR at the end
            r'(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*-\s*flat\s*bar',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                groups = match.groups()
                if len(groups) >= 3:
                    try:
                        thickness = self._parse_decimal(groups[0])
                        width = self._parse_decimal(groups[1])
                        length = self._parse_decimal(groups[2])
                        
                        # Validate dimensions
                        if thickness > 3.0:  # Unlikely thickness > 3"
                            continue
                            
                        confidence = 0.9 if 'fb' in text.lower() or 'flat bar' in text.lower() else 0.7
                        
                        return MaterialDimensions(
                            material_type='FLAT_BAR',
                            dimensions={
                                'thickness': thickness,
                                'width': width,
                                'length': length
                            },
                            confidence=confidence,
                            original_text=text
                        )
                    except ValueError:
                        continue
        
        return None
    
    def _parse_hss(self, text: str) -> Optional[MaterialDimensions]:
        """
        Parse HSS specifications
        Pattern: "HSS 2.00 X 2.00 X 1 LGA (.120) X 84.75 -STL TUBING"
        Format: HSS width X height X LGA (wall_thickness) X length
        """
        patterns = [
            # HSS width X height X #GA (wall_thickness) X length - like "HSS 2.00 X 2.00 X 11GA (.120) X 84.75"
            r'hss\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*\d+ga\s*\((\.?\d+\.?\d*)\)\s*x\s*(\.?\d+\.?\d*)',
            # HSS width X height X # LGA (wall_thickness) X length
            r'hss\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*\d+\s*lga\s*\((\.?\d+\.?\d*)\)\s*x\s*(\.?\d+\.?\d*)',
            # HSS width X height X wall_thickness X length
            r'hss\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                groups = match.groups()
                if len(groups) >= 4:
                    try:
                        width = self._parse_decimal(groups[0])
                        height = self._parse_decimal(groups[1])
                        wall_thickness = self._parse_decimal(groups[2])
                        length = self._parse_decimal(groups[3])
                        
                        # Validate dimensions (wall thickness should be small)
                        if wall_thickness > 1.0:  # Unlikely wall thickness > 1"
                            continue
                            
                        confidence = 0.95 if ('lga' in text.lower() or 'ga' in text.lower()) else 0.8
                        
                        return MaterialDimensions(
                            material_type='HSS',
                            dimensions={
                                'width': width,
                                'height': height,
                                'wall_thickness': wall_thickness,
                                'length': length
                            },
                            confidence=confidence,
                            original_text=text
                        )
                    except ValueError:
                        continue
        
        return None
    
    def _parse_round_bar(self, text: str) -> Optional[MaterialDimensions]:
        """
        Parse ROUND BAR specifications
        Pattern: ".50 DIA. x 2.50 LG. - ROUND BAR"
        Format: diameter DIA. x length LG.
        """
        patterns = [
            # diameter DIA. x length LG. - ROUND BAR
            r'(\.?\d+\.?\d*)\s*dia\.?\s*x\s*(\.?\d+\.?\d*)\s*lg\.?\s*.*?round\s*bar',
            # diameter DIA. x length
            r'(\.?\d+\.?\d*)\s*dia\.?\s*x\s*(\.?\d+\.?\d*)',
            # DIA. diameter x length
            r'dia\.?\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    try:
                        diameter = self._parse_decimal(groups[0])
                        length = self._parse_decimal(groups[1])
                        
                        # Validate dimensions
                        if diameter > 24.0:  # Unlikely diameter > 24"
                            continue
                            
                        confidence = 0.9 if 'dia' in text.lower() else 0.7
                        
                        return MaterialDimensions(
                            material_type='ROUND_BAR',
                            dimensions={
                                'diameter': diameter,
                                'thickness': diameter,  # Map diameter to thickness for calculations
                                'length': length
                            },
                            confidence=confidence,
                            original_text=text
                        )
                    except ValueError:
                        continue
        
        return None
    
    def _parse_pipe(self, text: str) -> Optional[MaterialDimensions]:
        """
        Parse PIPE specifications
        Pattern: "TUB .50 DIA. SCH 80 X 2.00 LG. - BLACK PIPE SEAMLESS"
        Format: TUB diameter DIA. SCH schedule X length
        """
        patterns = [
            # TUB diameter DIA. SCH schedule X length LG. - description
            r'tub\s*(\.?\d+\.?\d*)\s*dia\.?\s*sch\s*(\d+)\s*x\s*(\.?\d+\.?\d*)\s*lg\.?',
            # diameter DIA. SCH schedule X length - PIPE
            r'(\.?\d+\.?\d*)\s*dia\.?\s*sch\s*(\d+)\s*x\s*(\.?\d+\.?\d*)\s*.*?pipe',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                groups = match.groups()
                if len(groups) >= 3:
                    try:
                        diameter = self._parse_decimal(groups[0])
                        schedule = int(groups[1])
                        length = self._parse_decimal(groups[2])
                        
                        confidence = 0.9 if 'sch' in text.lower() else 0.7
                        
                        return MaterialDimensions(
                            material_type='PIPE',
                            dimensions={
                                'diameter': diameter,
                                'schedule': schedule,
                                'length': length
                            },
                            confidence=confidence,
                            original_text=text
                        )
                    except ValueError:
                        continue
        
        return None
    
    def _parse_generic(self, text: str, material_type: str) -> Optional[MaterialDimensions]:
        """
        Generic fallback parser for unrecognized patterns
        Maps dimensions to semantic fields based on material type
        """
        # Extract any numbers from the text (including decimals starting with .)
        numbers = re.findall(r'\.?\d+\.?\d*', text)
        
        if len(numbers) >= 2:
            try:
                values = [self._parse_decimal(num) for num in numbers]
                dimensions = {}
                
                # Map dimensions to semantic fields based on material type
                if material_type in ['PTR', 'HSS', 'ANGLE', 'ANGULO']:
                    # Linear structural materials: width x height x thickness x length
                    if len(values) >= 4:
                        dimensions = {
                            'width': values[0],
                            'height': values[1], 
                            'thickness': values[2],
                            'length': values[3]
                        }
                    elif len(values) >= 3:
                        dimensions = {
                            'width': values[0],
                            'height': values[1],
                            'thickness': values[2]
                        }
                    else:
                        dimensions = {
                            'width': values[0],
                            'height': values[1]
                        }
                        
                elif material_type in ['PLACA', 'PLATE', 'LAMINA', 'SHEET']:
                    # Plate materials: thickness x width x length
                    if len(values) >= 3:
                        dimensions = {
                            'thickness': values[0],
                            'width': values[1],
                            'length': values[2]
                        }
                    else:
                        dimensions = {
                            'thickness': values[0],
                            'width': values[1]
                        }
                        
                elif material_type in ['SOLERA', 'FB', 'FLAT_BAR']:
                    # Flat bar: thickness x width x length
                    if len(values) >= 3:
                        dimensions = {
                            'thickness': values[0],
                            'width': values[1],
                            'length': values[2]
                        }
                    else:
                        dimensions = {
                            'thickness': values[0],
                            'width': values[1]
                        }
                        
                elif material_type in ['RB', 'ROUND_BAR']:
                    # Round bar: diameter x length
                    if len(values) >= 2:
                        dimensions = {
                            'thickness': values[0],  # diameter mapped to thickness
                            'length': values[1]
                        }
                        
                elif material_type in ['PIPE', 'TUBO']:
                    # Pipe: diameter x length
                    if len(values) >= 2:
                        dimensions = {
                            'diameter': values[0],
                            'length': values[1]
                        }
                        
                else:
                    # For unknown materials, use generic fields but try to infer semantics
                    if len(values) >= 3:
                        # Assume: dimension1, dimension2 (larger), dimension3 (largest - likely length)
                        sorted_values = sorted(values)
                        dimensions = {
                            'thickness': sorted_values[0],  # Smallest likely thickness
                            'width': values[1] if values[1] != sorted_values[0] else sorted_values[1],
                            'length': max(values)  # Largest likely length
                        }
                    else:
                        dimensions = {
                            'width': values[0],
                            'length': values[1]
                        }
                
                return MaterialDimensions(
                    material_type=material_type,
                    dimensions=dimensions,
                    confidence=0.6,  # Slightly higher confidence with semantic mapping
                    original_text=text
                )
            except ValueError:
                pass
        
        return None
    
    def _parse_decimal(self, text: str) -> float:
        """Parse decimal values, handling cases like .250 -> 0.250"""
        text = str(text).strip()
        if text.startswith('.'):
            text = '0' + text
        return float(text)