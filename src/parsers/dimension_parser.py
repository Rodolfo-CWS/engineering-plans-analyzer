"""
Dimension Parser - Advanced parsing of material dimensions
"""
import re
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
import logging

from ..utils.logger import get_logger
from ..utils.gauge_converter import GaugeConverter

logger = get_logger(__name__)


@dataclass
class ParsedDimensions:
    """Structured representation of parsed dimensions"""
    material_type: str
    dimensions: Dict[str, float]
    units: str
    confidence: float
    original_text: str
    normalized_text: str


class DimensionParser:
    """
    Advanced dimension parsing with unit conversion and normalization
    """
    
    def __init__(self):
        self.unit_conversions = {
            'mm_to_inch': 0.0393701,
            'cm_to_inch': 0.393701,
            'm_to_inch': 39.3701,
            'inch_to_mm': 25.4
        }
        self.gauge_converter = GaugeConverter()
    
    def parse_dimensions(self, text: str, material_type: str) -> Optional[ParsedDimensions]:
        """
        Parse dimensions from material description text
        
        Args:
            text: Raw material description
            material_type: Identified material type (PTR, IPE, etc.)
        
        Returns:
            ParsedDimensions object or None if parsing failed
        """
        try:
            if material_type == 'PTR':
                return self._parse_ptr_dimensions(text)
            elif material_type == 'HSS':
                return self._parse_ptr_dimensions(text)  # Same parsing logic as PTR
            elif material_type == 'IPE':
                return self._parse_ipe_dimensions(text)
            elif material_type == 'ANGLE' or material_type == 'ANGULO':
                return self._parse_angle_dimensions(text)
            elif material_type == 'HRS':
                return self._parse_plate_dimensions(text)
            elif material_type == 'FB':
                return self._parse_flat_bar_dimensions(text)
            elif material_type == 'RB':
                return self._parse_round_bar_dimensions(text)
            elif material_type == 'LAMINA':
                return self._parse_lamina_dimensions(text)
            elif material_type == 'PLACA':
                return self._parse_placa_dimensions(text)
            elif material_type == 'CANAL':
                return self._parse_canal_dimensions(text)
            elif material_type == 'TUBO':
                return self._parse_tubo_dimensions(text)
            elif material_type == 'SOLERA':
                return self._parse_solera_dimensions(text)
            elif material_type == 'VIGA':
                return self._parse_viga_dimensions(text)
            elif material_type == 'SHEET':
                return self._parse_sheet_dimensions(text)
            elif material_type == 'PIPE':
                return self._parse_pipe_dimensions(text)
            elif material_type == 'CHANNEL':
                return self._parse_channel_dimensions(text)
            elif material_type == 'REBAR':
                return self._parse_rebar_dimensions(text)
            elif material_type == 'BOLT':
                return self._parse_bolt_dimensions(text)
            elif material_type == 'EVA_FOAM':
                return self._parse_eva_foam_dimensions(text)
            elif material_type == 'LONA_INDUSTRIAL':
                return self._parse_lona_dimensions(text)
            elif material_type == 'VELCRO':
                return self._parse_velcro_dimensions(text)
            elif material_type == 'STACKING_CAP':
                return self._parse_stacking_cap_dimensions(text)
            elif material_type == 'TEXTIL':
                return self._parse_textil_dimensions(text)
            elif material_type == 'PLASTICO_EPDM':
                return self._parse_plastico_epdm_dimensions(text)
            elif material_type == 'REFUERZO':
                return self._parse_refuerzo_dimensions(text)
            elif material_type == 'AGARRADERA':
                return self._parse_agarradera_dimensions(text)
            elif material_type == 'PUNTABROCA':
                return self._parse_puntabroca_dimensions(text)
            elif material_type == 'CANAL_FORMADO':
                return self._parse_canal_formado_dimensions(text)
            else:
                logger.warning(f"Unknown material type for dimension parsing: {material_type}")
                return None
                
        except Exception as e:
            logger.error(f"Error parsing dimensions for {material_type}: {e}")
            return None
    
    def _parse_ptr_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse PTR/HSS dimensions: width x height x thickness x length
        Enhanced for carpet rack format: HSS 2.00 X 2.00 X 11GA (.120) X 84.75
        Now supports gauge notation: PTR 1.5x1.5x10.2" calibre 14"""
        
        # First, check for gauge notation
        gauge_info = self.gauge_converter.detect_gauge_in_text(text)
        
        # Multiple patterns to handle different formats including PDF reference formats
        patterns = [
            # PDF format with fractional dimensions: PTR 1 1/4" x 1 1/4" CAL 14
            r'ptr\s*(\d+(?:\s+\d+/\d+)?)"?\s*x\s*(\d+(?:\s+\d+/\d+)?)"?\s*cal\s*(\d+)',
            # Carpet rack format: HSS 1.50 X 1.50 X 11GA (.120) X 3.00
            r'hss\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+)ga\s*\(\s*(\.?\d+\.?\d*)\s*\)\s*x\s*(\d+\.?\d*)',
            # With gauge: 1.5"x1.5"x10.2" calibre 14
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})',
            # Gauge first: calibre 14 1.5x1.5x10.2
            r'(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
            # Standard: 2"x2.5"x0.25"x15"
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
            # With fractions: 2x2-1/2x1/4x15
            r'(\d+\.?\d*)\s*x\s*(\d+(?:-\d+/\d+)?\.?\d*)\s*x\s*(\d+/\d+|\d+\.?\d*)\s*x\s*(\d+\.?\d*)',
            # Metric: 50x75x6.35x380mm
            r'(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*mm',
            # Without length: 2"x2.5"x0.25"
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?(?:\s*x\s*(\d+\.?\d*))?'
        ]
        
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                
                # Handle PDF format with fractional dimensions (first pattern)
                if i == 0:  # Pattern: PTR 1 1/4" x 1 1/4" CAL 14
                    width = self._parse_fractional(groups[0])
                    height = self._parse_fractional(groups[1])
                    gauge_num = int(groups[2])
                    
                    # Convert gauge to thickness
                    thickness = self.gauge_converter.convert_gauge_to_thickness(gauge_num)
                    if thickness is None:
                        thickness = 0.1  # Default fallback
                    
                    dimensions = {
                        'width': width,
                        'height': height,
                        'thickness': thickness,
                        'gauge': gauge_num
                    }
                    
                    normalized = f"PTR {width:.3f}\" x {height:.3f}\" CAL {gauge_num}"
                    
                    return ParsedDimensions(
                        material_type='PTR',
                        dimensions=dimensions,
                        units="inches",
                        confidence=0.95,
                        original_text=text,
                        normalized_text=normalized
                    )
                
                # Handle carpet rack format (second pattern)
                elif i == 1:  # Pattern: HSS 2.00 X 2.00 X 11GA (.120) X 84.75
                    width = self._parse_fractional(groups[0])
                    height = self._parse_fractional(groups[1])
                    gauge_num = int(groups[2])
                    thickness = self._parse_fractional(groups[3])  # Given thickness
                    length = self._parse_fractional(groups[4])
                    
                    dimensions = {
                        'width': width,
                        'height': height,
                        'thickness': thickness,
                        'gauge': gauge_num,
                        'length': length
                    }
                    
                    normalized = f"HSS {width:.3f}\" x {height:.3f}\" x {thickness:.3f}\" ({gauge_num}GA) x {length:.3f}\""
                    
                    return ParsedDimensions(
                        material_type='HSS',
                        dimensions=dimensions,
                        units="inches",
                        confidence=0.95,
                        original_text=text,
                        normalized_text=normalized
                    )
                
                # Handle gauge patterns (patterns 1 and 2)
                elif i <= 2 and gauge_info:
                    if i == 1:  # Pattern: 1.5x1.5x10.2" calibre 14
                        width = self._parse_fractional(groups[0])
                        height = self._parse_fractional(groups[1])
                        length = self._parse_fractional(groups[2])
                        gauge_num = int(groups[3])
                    else:  # Pattern: calibre 14 1.5x1.5x10.2
                        gauge_num = int(groups[0])
                        width = self._parse_fractional(groups[1])
                        height = self._parse_fractional(groups[2])
                        length = self._parse_fractional(groups[3])
                    
                    # Convert gauge to thickness
                    thickness = self.gauge_converter.convert_gauge_to_thickness(gauge_num)
                    if thickness is None:
                        continue
                        
                    # Store gauge info
                    dimensions = {
                        'width': width,
                        'height': height,
                        'thickness': thickness,
                        'gauge': gauge_num,
                        'length': length
                    }
                    
                    normalized = f"PTR {width:.3f}\" x {height:.3f}\" x {thickness:.3f}\" (gauge {gauge_num}) x {length:.3f}\""
                    
                    return ParsedDimensions(
                        material_type='PTR',
                        dimensions=dimensions,
                        units="inches",
                        confidence=0.95,
                        original_text=text,
                        normalized_text=normalized
                    )
                
                else:
                    # Standard parsing logic
                    width = self._parse_fractional(groups[0])
                    height = self._parse_fractional(groups[1])
                    thickness = self._parse_fractional(groups[2])
                    length = self._parse_fractional(groups[3]) if len(groups) > 3 and groups[3] else None
                
                # Detect units
                units = "inches"
                if "mm" in text.lower():
                    units = "mm"
                    # Convert to inches for standardization
                    width *= self.unit_conversions['mm_to_inch']
                    height *= self.unit_conversions['mm_to_inch']
                    thickness *= self.unit_conversions['mm_to_inch']
                    if length:
                        length *= self.unit_conversions['mm_to_inch']
                
                dimensions = {
                    'width': width,
                    'height': height,
                    'thickness': thickness
                }
                
                if length:
                    dimensions['length'] = length
                
                normalized = f"PTR {width:.3f}\" x {height:.3f}\" x {thickness:.3f}\""
                if length:
                    normalized += f" x {length:.3f}\""
                
                return ParsedDimensions(
                    material_type='PTR',
                    dimensions=dimensions,
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=normalized
                )
        
        logger.warning(f"Could not parse PTR dimensions from: {text}")
        return None
    
    def _parse_ipe_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse IPE beam dimensions: IPE200, IPE160, etc."""
        
        pattern = r'ipe\s*(\d+)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            height = float(match.group(1))
            
            return ParsedDimensions(
                material_type='IPE',
                dimensions={'height': height},
                units="mm",
                confidence=0.95,
                original_text=text,
                normalized_text=f"IPE {int(height)}"
            )
        
        return None
    
    def _parse_angle_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse angle dimensions: 3x3x1/4, L75x75x6, etc."""
        
        patterns = [
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
            r'L\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)',
            r'(\d+/\d+|\d+\.?\d*)\s*x\s*(\d+/\d+|\d+\.?\d*)\s*x\s*(\d+/\d+|\d+\.?\d*)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                leg1 = self._parse_fractional(match.group(1))
                leg2 = self._parse_fractional(match.group(2))
                thickness = self._parse_fractional(match.group(3))
                
                units = "inches"
                if "L" in text and not '"' in text:  # Metric format L75x75x6
                    units = "mm"
                    leg1 *= self.unit_conversions['mm_to_inch']
                    leg2 *= self.unit_conversions['mm_to_inch']
                    thickness *= self.unit_conversions['mm_to_inch']
                
                return ParsedDimensions(
                    material_type='ANGLE',
                    dimensions={
                        'leg1': leg1,
                        'leg2': leg2,
                        'thickness': thickness
                    },
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"ANGLE {leg1:.3f}\" x {leg2:.3f}\" x {thickness:.3f}\""
                )
        
        return None
    
    def _parse_plate_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse plate (HRS) dimensions: thickness x width x length
        Enhanced for carpet rack format: PL .250 X 9.20 X 16.88 LG - H R S"""
        
        patterns = [
            # Carpet rack format: PL .250 X 9.20 X 16.88 LG
            r'pl\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*lg\.?',
            # Standard with decimal point: .250 X 9.20 X 16.88
            r'(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)',
            # With quotes: .250" x 9.20" x 16.88"
            r'(\.?\d+\.?\d*)"?\s*x\s*(\.?\d+\.?\d*)"?\s*x\s*(\.?\d+\.?\d*)"?',
            # With thickness indicator: .250 thick x 9.20 x 16.88
            r'(\d+/\d+|\.?\d+\.?\d*)\s*["\']?\s*(?:thick|espesor|grueso).*?(\.?\d+\.?\d*)\s*["\']?\s*x\s*(\.?\d+\.?\d*)\s*["\']?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                
                if len(groups) == 3:
                    thickness = self._parse_fractional(groups[0])
                    width = self._parse_fractional(groups[1])
                    length = self._parse_fractional(groups[2])
                    
                    return ParsedDimensions(
                        material_type='HRS',
                        dimensions={
                            'thickness': thickness,
                            'width': width,
                            'length': length
                        },
                        units="inches",
                        confidence=0.9,
                        original_text=text,
                        normalized_text=f"HRS {thickness:.3f}\" x {width:.3f}\" x {length:.3f}\""
                    )
        
        return None
    
    def _parse_flat_bar_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse flat bar (FB) dimensions: thickness x width x length
        Enhanced for carpet rack format: FB .25 X 2.00 X 62.89"""
        
        patterns = [
            # Carpet rack format: FB .50 X 1.00 X 6.00 LG
            r'fb\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*lg\.?',
            # Standard with decimal point: .50 X 1.00 X 6.00
            r'(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)\s*x\s*(\.?\d+\.?\d*)',
            # With quotes: .50" x 1.00" x 6.00"
            r'(\.?\d+\.?\d*)"?\s*x\s*(\.?\d+\.?\d*)"?\s*x\s*(\.?\d+\.?\d*)"?',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                
                if len(groups) == 3:
                    thickness = self._parse_fractional(groups[0])
                    width = self._parse_fractional(groups[1])
                    length = self._parse_fractional(groups[2])
                    
                    return ParsedDimensions(
                        material_type='FB',
                        dimensions={
                            'thickness': thickness,
                            'width': width,
                            'length': length
                        },
                        units="inches",
                        confidence=0.9,
                        original_text=text,
                        normalized_text=f"FB {thickness:.3f}\" x {width:.3f}\" x {length:.3f}\""
                    )
        
        return None
    
    def _parse_round_bar_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse round bar (RB) dimensions: diameter x length
        Enhanced for carpet rack format: RB .50 DIA X 2.5"""
        
        patterns = [
            # Carpet rack format: RB .50 DIA X 2.5 or similar
            r'rb\s*(\.?\d+\.?\d*)\s*(?:dia\.?|diameter)\s*x\s*(\.?\d+\.?\d*)',
            # Standard: .50 dia x 2.5 or .50" dia x 2.5"
            r'(\.?\d+\.?\d*)"?\s*(?:dia\.?|diameter)\s*x\s*(\.?\d+\.?\d*)"?',
            # Alternative: dia .50 x 2.5
            r'(?:dia\.?|diameter)\s*(\.?\d+\.?\d*)"?\s*x\s*(\.?\d+\.?\d*)"?',
            # Simple format: .50 DIA X 2.5
            r'(\.?\d+\.?\d*)\s*(?:dia\.?|diameter)\s*x\s*(\.?\d+\.?\d*)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                
                if len(groups) == 2:
                    diameter = self._parse_fractional(groups[0])
                    length = self._parse_fractional(groups[1])
                    
                    return ParsedDimensions(
                        material_type='RB',
                        dimensions={
                            'diameter': diameter,
                            'length': length
                        },
                        units="inches",
                        confidence=0.9,
                        original_text=text,
                        normalized_text=f"RB {diameter:.3f}\" DIA x {length:.3f}\""
                    )
        
        return None
    
    def _parse_sheet_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse sheet metal dimensions with gauge support: Placa C10 3.2"x4.5" """
        
        # Check for gauge information
        gauge_info = self.gauge_converter.detect_gauge_in_text(text)
        
        patterns = [
            # Gauge with dimensions: C10 3.2"x4.5", gauge 14 12"x24"
            r'(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
            # Dimensions with gauge: 3.2"x4.5" C10, 12"x24" gauge 14  
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})',
            # Standard dimensions: 0.25"x12"x24"
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
            # Two dimensions (assume first is thickness): 1/4"x48"
            r'(\d+/\d+|\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?'
        ]
        
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                
                # Handle gauge patterns
                if i < 2 and gauge_info:
                    if i == 0:  # Pattern: C10 3.2"x4.5"
                        gauge_num = int(groups[0])
                        width = self._parse_fractional(groups[1])
                        length = self._parse_fractional(groups[2])
                    else:  # Pattern: 3.2"x4.5" C10
                        width = self._parse_fractional(groups[0])
                        length = self._parse_fractional(groups[1])
                        gauge_num = int(groups[2])
                    
                    # Convert gauge to thickness
                    thickness = self.gauge_converter.convert_gauge_to_thickness(gauge_num)
                    if thickness is None:
                        continue
                    
                    dimensions = {
                        'thickness': thickness,
                        'width': width,
                        'length': length,
                        'gauge': gauge_num
                    }
                    
                    normalized = f"SHEET {thickness:.3f}\" (gauge {gauge_num}) x {width:.3f}\" x {length:.3f}\""
                    
                    return ParsedDimensions(
                        material_type='SHEET',
                        dimensions=dimensions,
                        units="inches",
                        confidence=0.95,
                        original_text=text,
                        normalized_text=normalized
                    )
                
                # Standard parsing
                elif i == 2 and len(groups) == 3:  # thickness x width x length
                    thickness = self._parse_fractional(groups[0])
                    width = self._parse_fractional(groups[1])
                    length = self._parse_fractional(groups[2])
                    
                    return ParsedDimensions(
                        material_type='SHEET',
                        dimensions={
                            'thickness': thickness,
                            'width': width,
                            'length': length
                        },
                        units="inches",
                        confidence=0.8,
                        original_text=text,
                        normalized_text=f"SHEET {thickness:.3f}\" x {width:.3f}\" x {length:.3f}\""
                    )
                
                elif i == 3 and len(groups) == 2:  # thickness x width (length unknown)
                    thickness = self._parse_fractional(groups[0])
                    width = self._parse_fractional(groups[1])
                    
                    return ParsedDimensions(
                        material_type='SHEET',
                        dimensions={
                            'thickness': thickness,
                            'width': width
                        },
                        units="inches",
                        confidence=0.6,
                        original_text=text,
                        normalized_text=f"SHEET {thickness:.3f}\" x {width:.3f}\""
                    )
        
        return None
    
    def _parse_pipe_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse pipe dimensions: diameter, schedule, length"""
        
        patterns = [
            r'(\d+\.?\d*)"?\s*(?:pipe|tubo).*?(?:sch|schedule)\s*(\d+).*?x\s*(\d+\.?\d*)"?',
            r'(\d+\.?\d*)"?\s*dia.*?x\s*(\d+\.?\d*)"?',
            r'pipe\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if len(match.groups()) == 3:
                    diameter = float(match.group(1))
                    schedule = float(match.group(2))
                    length = float(match.group(3))
                    
                    return ParsedDimensions(
                        material_type='PIPE',
                        dimensions={
                            'diameter': diameter,
                            'schedule': schedule,
                            'length': length
                        },
                        units="inches",
                        confidence=0.85,
                        original_text=text,
                        normalized_text=f"PIPE {diameter}\" SCH {int(schedule)} x {length}\""
                    )
        
        return None
    
    def _parse_channel_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse channel dimensions: height x width x thickness"""
        return self._parse_angle_dimensions(text)  # Similar pattern
    
    def _parse_rebar_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse rebar dimensions: #4 @ 12", #5 @ 6", etc."""
        
        pattern = r'#(\d+)\s*(?:@|a)\s*(\d+\.?\d*)"?'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            bar_size = int(match.group(1))
            spacing = float(match.group(2))
            
            return ParsedDimensions(
                material_type='REBAR',
                dimensions={
                    'bar_size': bar_size,
                    'spacing': spacing
                },
                units="inches",
                confidence=0.9,
                original_text=text,
                normalized_text=f"#{bar_size} @ {spacing}\""
            )
        
        return None
    
    def _parse_bolt_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse bolt dimensions: diameter x length"""
        
        patterns = [
            r'(\d+/\d+|\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
            r'M(\d+)\s*x\s*(\d+)'  # Metric bolts
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                diameter = self._parse_fractional(match.group(1))
                length = float(match.group(2))
                
                units = "inches"
                if pattern.startswith('M'):  # Metric
                    units = "mm"
                    diameter *= self.unit_conversions['mm_to_inch']
                    length *= self.unit_conversions['mm_to_inch']
                
                return ParsedDimensions(
                    material_type='BOLT',
                    dimensions={
                        'diameter': diameter,
                        'length': length
                    },
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"BOLT {diameter:.3f}\" x {length:.3f}\""
                )
        
        return None
    
    def _parse_fractional(self, text: str) -> float:
        """Parse fractional dimensions like 1/4, 2-1/2, 1 1/4, .250, etc."""
        text = str(text).strip()
        
        # Handle mixed numbers with spaces like "1 1/4"
        if ' ' in text and '/' in text:
            parts = text.split(' ')
            if len(parts) == 2:
                try:
                    whole = float(parts[0])
                    fraction = self._parse_simple_fraction(parts[1])
                    return whole + fraction
                except:
                    pass
        
        # Handle mixed numbers like 2-1/2
        if '-' in text:
            parts = text.split('-')
            if len(parts) == 2:
                whole = float(parts[0])
                fraction = self._parse_simple_fraction(parts[1])
                return whole + fraction
        
        # Handle simple fractions like 1/4
        if '/' in text:
            return self._parse_simple_fraction(text)
        
        # Handle decimals (including those starting with dot like .250)
        try:
            # Handle cases like ".250" by ensuring proper decimal parsing
            if text.startswith('.'):
                text = '0' + text  # Convert .250 to 0.250 for proper parsing
            return float(text)
        except ValueError:
            logger.warning(f"Could not parse dimension: {text}")
            return 0.0
    
    def _parse_simple_fraction(self, fraction_str: str) -> float:
        """Parse simple fractions like 1/4, 3/8, etc."""
        try:
            parts = fraction_str.split('/')
            if len(parts) == 2:
                numerator = float(parts[0])
                denominator = float(parts[1])
                return numerator / denominator
        except ValueError:
            pass
        
        logger.warning(f"Could not parse fraction: {fraction_str}")
        return 0.0
    
    def normalize_units(self, dimensions: Dict[str, float], from_units: str, to_units: str) -> Dict[str, float]:
        """Convert dimensions from one unit system to another"""
        if from_units == to_units:
            return dimensions
        
        conversion_key = f"{from_units}_to_{to_units}"
        if conversion_key not in self.unit_conversions:
            logger.warning(f"No conversion available from {from_units} to {to_units}")
            return dimensions
        
        factor = self.unit_conversions[conversion_key]
        return {key: value * factor for key, value in dimensions.items()}
    
    def _parse_lamina_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse LAMINA dimensions: LAMINA CAL 14"""
        
        patterns = [
            r'lamina\s*cal\s*(\d+)',
            r'cal\s*(\d+)',
            r'lamina\s*antiderrapante\s*cal\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                gauge = int(match.group(1))
                
                return ParsedDimensions(
                    material_type='LAMINA',
                    dimensions={'gauge': gauge},
                    units="gauge",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"LAMINA CAL {gauge}"
                )
        
        return None
    
    def _parse_placa_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse PLACA dimensions: Placa 1/4, Placa 0.25"""
        
        patterns = [
            r'placa\s*(\d+/\d+|\d+\.?\d*)',
            r'(\d+/\d+|\d+\.?\d*)\s*placa'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                thickness = self._parse_fractional(match.group(1))
                
                return ParsedDimensions(
                    material_type='PLACA',
                    dimensions={'thickness': thickness},
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"PLACA {thickness:.3f}\""
                )
        
        return None
    
    def _parse_canal_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse CANAL dimensions: Canal 3" (4mm esp)"""
        
        pattern = r'canal\s*(\d+)"\s*\((\d+)mm\s*esp\)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            height = float(match.group(1))
            thickness_mm = float(match.group(2))
            thickness = thickness_mm * self.unit_conversions['mm_to_inch']
            
            return ParsedDimensions(
                material_type='CANAL',
                dimensions={
                    'height': height,
                    'thickness': thickness
                },
                units="inches",
                confidence=0.9,
                original_text=text,
                normalized_text=f"CANAL {height}\" ({thickness_mm}mm esp)"
            )
        
        return None
    
    def _parse_tubo_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse TUBO dimensions: Tubo 1/2" Cédula 30"""
        
        pattern = r'tubo\s*(\d+(?:\s+\d+/\d+)?)"?\s*cédula\s*(\d+)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            diameter = self._parse_fractional(match.group(1))
            schedule = int(match.group(2))
            
            return ParsedDimensions(
                material_type='TUBO',
                dimensions={
                    'diameter': diameter,
                    'schedule': schedule
                },
                units="inches",
                confidence=0.9,
                original_text=text,
                normalized_text=f"TUBO {diameter:.3f}\" Cédula {schedule}"
            )
        
        return None
    
    def _parse_solera_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse SOLERA dimensions: Solera 1" 1/8 Esp"""
        
        pattern = r'solera\s*(\d+)"\s*(\d+/\d+|\d+\.?\d*)\s*esp'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            width = float(match.group(1))
            thickness = self._parse_fractional(match.group(2))
            
            return ParsedDimensions(
                material_type='SOLERA',
                dimensions={
                    'width': width,
                    'thickness': thickness
                },
                units="inches",
                confidence=0.9,
                original_text=text,
                normalized_text=f"SOLERA {width}\" {thickness:.3f}\" Esp"
            )
        
        return None
    
    def _parse_viga_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse VIGA dimensions: Viga IPR 6x4" or Viga IPS 3" """
        
        patterns = [
            r'viga\s*(ipr|ips)\s*(\d+)(?:x(\d+))?',
            r'(ipr|ips)\s*(\d+)(?:x(\d+))?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                beam_type = match.group(1).upper()
                height = float(match.group(2))
                width = float(match.group(3)) if match.group(3) else None
                
                dimensions = {
                    'type': beam_type,
                    'height': height
                }
                
                if width:
                    dimensions['width'] = width
                    normalized = f"VIGA {beam_type} {height:.0f}x{width:.0f}\""
                else:
                    normalized = f"VIGA {beam_type} {height:.0f}\""
                
                return ParsedDimensions(
                    material_type='VIGA',
                    dimensions=dimensions,
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=normalized
                )
        
        return None
    
    def _parse_eva_foam_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse EVA FOAM dimensions: EVA FOAM COLOR NEGRO DE 184 mm x 73 mm x 923 mm"""
        
        patterns = [
            r'eva\s+foam.*?(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm',
            r'(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm.*eva\s+foam'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                # Convert mm to inches
                thickness = float(match.group(1)) * self.unit_conversions['mm_to_inch']
                width = float(match.group(2)) * self.unit_conversions['mm_to_inch'] 
                length = float(match.group(3)) * self.unit_conversions['mm_to_inch']
                
                return ParsedDimensions(
                    material_type='EVA_FOAM',
                    dimensions={
                        'thickness': thickness,
                        'width': width,
                        'length': length
                    },
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"EVA FOAM {thickness:.3f}\" x {width:.3f}\" x {length:.3f}\""
                )
        
        return None
    
    def _parse_lona_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse LONA dimensions: LONA INDUSTRIAL COLOR BLANCO PARA REFUERZO x 880 mm"""
        
        patterns = [
            r'lona.*?(\d+\.?\d*)\s*mm',
            r'(\d+\.?\d*)\s*mm.*lona'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                length = float(match.group(1)) * self.unit_conversions['mm_to_inch']
                
                return ParsedDimensions(
                    material_type='LONA_INDUSTRIAL',
                    dimensions={
                        'length': length
                    },
                    units="inches", 
                    confidence=0.8,
                    original_text=text,
                    normalized_text=f"LONA INDUSTRIAL {length:.2f}\""
                )
        
        return None
    
    def _parse_velcro_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse VELCRO dimensions: VELCRO WITH ADHESIVE LOOP 2"x 1117 mm"""
        
        patterns = [
            r'velcro.*?(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)\s*mm',
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)\s*mm.*velcro'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                width = float(match.group(1))  # Already in inches
                length = float(match.group(2)) * self.unit_conversions['mm_to_inch']
                
                return ParsedDimensions(
                    material_type='VELCRO',
                    dimensions={
                        'width': width,
                        'length': length
                    },
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"VELCRO {width:.0f}\" x {length:.2f}\""
                )
        
        return None
    
    def _parse_stacking_cap_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse STACKING CAP: STACKING CAP 1738-B_NH LIVONIA"""
        
        pattern = r'stacking\s+cap.*?(\w+[-_]\w+(?:[-_]\w+)*)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            model = match.group(1)
            
            return ParsedDimensions(
                material_type='STACKING_CAP',
                dimensions={
                    'model': model
                },
                units="units",
                confidence=0.9,
                original_text=text,
                normalized_text=f"STACKING CAP {model}"
            )
        
        return None
    
    def _parse_textil_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse TEXTIL: Textil para componentes clase A"""
        
        pattern = r'textil.*clase\s*(\w+)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            class_type = match.group(1).upper()
            
            return ParsedDimensions(
                material_type='TEXTIL',
                dimensions={
                    'class': class_type
                },
                units="units",
                confidence=0.8,
                original_text=text,
                normalized_text=f"TEXTIL CLASE {class_type}"
            )
        
        return None
    
    def _parse_plastico_epdm_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse PLASTICO EPDM: PLASTICO DE EPDM DE 1/8" x 4" x 1089 mm"""
        
        patterns = [
            r'plastico.*?(\d+/\d+|\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)\s*mm',
            r'(\d+/\d+|\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)\s*mm.*plastico'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                thickness = self._parse_fractional(match.group(1))
                width = float(match.group(2))
                length = float(match.group(3)) * self.unit_conversions['mm_to_inch']
                
                return ParsedDimensions(
                    material_type='PLASTICO_EPDM',
                    dimensions={
                        'thickness': thickness,
                        'width': width,
                        'length': length
                    },
                    units="inches",
                    confidence=0.9,
                    original_text=text,
                    normalized_text=f"PLASTICO EPDM {thickness:.3f}\" x {width:.1f}\" x {length:.2f}\""
                )
        
        return None
    
    def _parse_refuerzo_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse REFUERZO: REFUERZO CON COSTURA"""
        
        if re.search(r'refuerzo.*costura', text, re.IGNORECASE):
            return ParsedDimensions(
                material_type='REFUERZO',
                dimensions={
                    'type': 'CON_COSTURA'
                },
                units="units",
                confidence=0.8,
                original_text=text,
                normalized_text="REFUERZO CON COSTURA"
            )
        
        return None
    
    def _parse_agarradera_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse AGARRADERA: AGARRADERA"""
        
        if re.search(r'agarradera', text, re.IGNORECASE):
            return ParsedDimensions(
                material_type='AGARRADERA',
                dimensions={
                    'type': 'STANDARD'
                },
                units="units",
                confidence=0.8,
                original_text=text,
                normalized_text="AGARRADERA"
            )
        
        return None
    
    def _parse_puntabroca_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse PUNTABROCA: PUNTABROCA 1/4\""""
        
        pattern = r'puntabroca\s*(\d+/\d+|\d+\.?\d*)"?'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            diameter = self._parse_fractional(match.group(1))
            
            return ParsedDimensions(
                material_type='PUNTABROCA',
                dimensions={
                    'diameter': diameter
                },
                units="inches",
                confidence=0.9,
                original_text=text,
                normalized_text=f"PUNTABROCA {diameter:.3f}\""
            )
        
        return None
    
    def _parse_canal_formado_dimensions(self, text: str) -> Optional[ParsedDimensions]:
        """Parse CANAL FORMADO: CANAL FORMADO CAL.10"""
        
        pattern = r'canal\s+formado.*cal\.\s*(\d+)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            gauge = int(match.group(1))
            thickness = self.gauge_converter.convert_gauge_to_thickness(gauge, 'steel')
            
            return ParsedDimensions(
                material_type='CANAL_FORMADO',
                dimensions={
                    'gauge': gauge,
                    'thickness': thickness if thickness else 0.0
                },
                units="inches",
                confidence=0.9,
                original_text=text,
                normalized_text=f"CANAL FORMADO CAL.{gauge}"
            )
        
        return None