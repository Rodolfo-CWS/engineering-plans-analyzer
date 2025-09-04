"""
Material Dimension Extractor - Advanced extraction for linear vs. area materials
"""
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import re

from .logger import get_logger

logger = get_logger(__name__)


@dataclass
class ExtractedDimensions:
    """Structured dimensions extracted from material description"""
    material_type: str
    measurement_category: str  # 'linear', 'area', 'piece'
    thickness: Optional[float] = None
    width: Optional[float] = None
    length: Optional[float] = None
    diameter: Optional[float] = None
    gauge: Optional[int] = None
    schedule: Optional[int] = None
    confidence: float = 0.0
    original_text: str = ""
    normalized_description: str = ""


class MaterialDimensionExtractor:
    """
    Advanced extractor for separating dimensions according to material categories:
    
    LINEAR MATERIALS (peso x metro lineal):
    - PTR, Soleras, Ángulos, Redondos, Tubos, Canales, Vigas
    - Extract: Tipo + Espesor + Largo
    
    AREA MATERIALS (peso x metro cuadrado):
    - Placas, Láminas, Mallas
    - Extract: Tipo + Espesor + Largo + Ancho
    """
    
    def __init__(self):
        # Linear materials (measured per linear meter)
        self.linear_materials = {
            'PTR': {'aliases': ['ptr', 'tubo cuadrado', 'tubo rectangular']},
            'SOLERA': {'aliases': ['solera', 'flat bar', 'barra plana']},
            'ANGULO': {'aliases': ['angulo', 'angle', 'angular', 'perfil l']},
            'REDONDO': {'aliases': ['redondo', 'round bar', 'barra redonda', 'rb']},
            'TUBO': {'aliases': ['tubo', 'pipe', 'tuberia']},
            'CANAL': {'aliases': ['canal', 'channel', 'perfil c']},
            'VIGA': {'aliases': ['viga', 'beam', 'ipr', 'ips']}
        }
        
        # Area materials (measured per square meter)
        self.area_materials = {
            'PLACA': {'aliases': ['placa', 'plate', 'plancha']},
            'LAMINA': {'aliases': ['lamina', 'lámina', 'sheet', 'chapa']},
            'MALLA': {'aliases': ['malla', 'mesh', 'metal desplegado']}
        }
        
        # Piece materials (counted as units)
        self.piece_materials = {
            'PERNO': {'aliases': ['perno', 'bolt', 'tornillo']},
            'FASTENER': {'aliases': ['fastener', 'sujetador']}
        }
    
    def extract_dimensions(self, text: str, material_type: str = None) -> ExtractedDimensions:
        """
        Main extraction method that routes to specific extractors based on material category
        
        Args:
            text: Material description text
            material_type: Pre-identified material type (optional)
        
        Returns:
            ExtractedDimensions with separated dimensions
        """
        try:
            # Identify material type if not provided
            if not material_type:
                material_type = self._identify_material_type(text)
            
            if not material_type:
                return ExtractedDimensions(
                    material_type='UNKNOWN',
                    measurement_category='piece',
                    original_text=text,
                    normalized_description=text
                )
            
            # Route to appropriate extractor based on material category
            category = self._get_material_category(material_type)
            
            if category == 'linear':
                return self._extract_linear_dimensions(text, material_type)
            elif category == 'area':
                return self._extract_area_dimensions(text, material_type)
            else:  # piece
                return self._extract_piece_dimensions(text, material_type)
        
        except Exception as e:
            logger.error(f"Error extracting dimensions from '{text}': {e}")
            return ExtractedDimensions(
                material_type=material_type or 'UNKNOWN',
                measurement_category='piece',
                original_text=text,
                normalized_description=text
            )
    
    def _identify_material_type(self, text: str) -> Optional[str]:
        """Identify material type from text"""
        text_lower = text.lower()
        
        # Check all material categories
        all_materials = {**self.linear_materials, **self.area_materials, **self.piece_materials}
        
        for material_type, info in all_materials.items():
            for alias in info['aliases']:
                if alias in text_lower:
                    return material_type
        
        return None
    
    def _get_material_category(self, material_type: str) -> str:
        """Get the measurement category for a material type"""
        if material_type in self.linear_materials:
            return 'linear'
        elif material_type in self.area_materials:
            return 'area'
        else:
            return 'piece'
    
    def _extract_linear_dimensions(self, text: str, material_type: str) -> ExtractedDimensions:
        """
        Extract dimensions for linear materials (PTR, Soleras, Ángulos, etc.)
        Focus: Tipo + Espesor + (implicitly measured per linear meter)
        """
        result = ExtractedDimensions(
            material_type=material_type,
            measurement_category='linear',
            original_text=text
        )
        
        try:
            if material_type == 'PTR':
                result = self._extract_ptr_dimensions(text, result)
            elif material_type == 'SOLERA':
                result = self._extract_solera_dimensions(text, result)
            elif material_type == 'ANGULO':
                result = self._extract_angulo_dimensions(text, result)
            elif material_type == 'REDONDO':
                result = self._extract_redondo_dimensions(text, result)
            elif material_type == 'TUBO':
                result = self._extract_tubo_dimensions(text, result)
            elif material_type == 'CANAL':
                result = self._extract_canal_dimensions(text, result)
            elif material_type == 'VIGA':
                result = self._extract_viga_dimensions(text, result)
            
            # For linear materials, the "length" is the quantity in meters
            # The actual dimensions are cross-sectional
            result.normalized_description = self._build_linear_description(result)
            
        except Exception as e:
            logger.error(f"Error extracting {material_type} dimensions: {e}")
            result.confidence = 0.1
        
        return result
    
    def _extract_area_dimensions(self, text: str, material_type: str) -> ExtractedDimensions:
        """
        Extract dimensions for area materials (Placas, Láminas, Mallas)
        Focus: Tipo + Espesor + Largo + Ancho (measured per square meter)
        """
        result = ExtractedDimensions(
            material_type=material_type,
            measurement_category='area',
            original_text=text
        )
        
        try:
            if material_type == 'PLACA':
                result = self._extract_placa_dimensions(text, result)
            elif material_type == 'LAMINA':
                result = self._extract_lamina_dimensions(text, result)
            elif material_type == 'MALLA':
                result = self._extract_malla_dimensions(text, result)
            
            result.normalized_description = self._build_area_description(result)
            
        except Exception as e:
            logger.error(f"Error extracting {material_type} dimensions: {e}")
            result.confidence = 0.1
        
        return result
    
    def _extract_piece_dimensions(self, text: str, material_type: str) -> ExtractedDimensions:
        """Extract dimensions for piece materials (counted as units)"""
        result = ExtractedDimensions(
            material_type=material_type,
            measurement_category='piece',
            original_text=text,
            normalized_description=text
        )
        
        # Simple extraction for piece materials
        result.confidence = 0.5
        return result
    
    def _extract_ptr_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract PTR dimensions - focus on cross-sectional dimensions"""
        patterns = [
            # PTR 1 1/4" x 1 1/4" CAL 14
            r'ptr\s*(\d+(?:\s+\d+/\d+)?)"?\s*x\s*(\d+(?:\s+\d+/\d+)?)"?\s*cal\s*(\d+)',
            # PTR 2" x 2" CAL 12
            r'ptr\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*cal\s*(\d+)',
            # Standard dimensions
            r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?'
        ]
        
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if i < 2:  # Gauge patterns
                    result.width = self._parse_fractional(match.group(1))
                    result.length = self._parse_fractional(match.group(2))  # Height for PTR
                    result.gauge = int(match.group(3))
                    result.thickness = self._gauge_to_thickness(result.gauge)
                else:  # Standard pattern
                    result.width = self._parse_fractional(match.group(1))
                    result.length = self._parse_fractional(match.group(2))
                    result.thickness = self._parse_fractional(match.group(3))
                
                result.confidence = 0.9
                break
        
        return result
    
    def _extract_solera_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Solera dimensions - width x thickness"""
        pattern = r'solera\s*(\d+)"?\s*(\d+/\d+|\d+\.?\d*)\s*esp'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            result.width = float(match.group(1))
            result.thickness = self._parse_fractional(match.group(2))
            result.confidence = 0.9
        
        return result
    
    def _extract_angulo_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Ángulo dimensions - leg x leg x thickness"""
        pattern = r'angulo\s*(\d+)"?\s*(\d+/\d+|\d+\.?\d*)\s*esp'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            result.width = float(match.group(1))  # Leg size
            result.thickness = self._parse_fractional(match.group(2))
            result.confidence = 0.9
        
        return result
    
    def _extract_redondo_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Redondo dimensions - diameter"""
        patterns = [
            r'(\d+\.?\d*)\s*dia',
            r'redondo\s*(\d+\.?\d*)',
            r'rb\s*(\d+\.?\d*)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result.diameter = self._parse_fractional(match.group(1))
                result.confidence = 0.9
                break
        
        return result
    
    def _extract_tubo_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Tubo dimensions - diameter x schedule"""
        pattern = r'tubo\s*(\d+(?:\s+\d+/\d+)?)"?\s*cédula\s*(\d+)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            result.diameter = self._parse_fractional(match.group(1))
            result.schedule = int(match.group(2))
            result.confidence = 0.9
        
        return result
    
    def _extract_canal_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Canal dimensions - height x thickness"""
        pattern = r'canal\s*(\d+)"?\s*\((\d+)mm\s*esp\)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            result.width = float(match.group(1))  # Height
            thickness_mm = float(match.group(2))
            result.thickness = thickness_mm * 0.0393701  # Convert to inches
            result.confidence = 0.9
        
        return result
    
    def _extract_viga_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Viga dimensions"""
        patterns = [
            r'viga\s*(ipr|ips)\s*(\d+)(?:x(\d+))?',
            r'(ipr|ips)\s*(\d+)(?:x(\d+))?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                beam_type = match.group(1).upper()
                result.width = float(match.group(2))  # Height
                if match.group(3):
                    result.length = float(match.group(3))  # Width for IPR
                result.confidence = 0.9
                break
        
        return result
    
    def _extract_placa_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Placa dimensions - thickness (area calculated from length x width)"""
        pattern = r'placa\s*(\d+/\d+|\d+\.?\d*)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            result.thickness = self._parse_fractional(match.group(1))
            result.confidence = 0.8
        
        return result
    
    def _extract_lamina_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Lámina dimensions - gauge"""
        pattern = r'lamina\s*cal\s*(\d+)'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            result.gauge = int(match.group(1))
            result.thickness = self._gauge_to_thickness(result.gauge)
            result.confidence = 0.9
        
        return result
    
    def _extract_malla_dimensions(self, text: str, result: ExtractedDimensions) -> ExtractedDimensions:
        """Extract Malla dimensions"""
        # Simple extraction for mesh materials
        result.confidence = 0.5
        return result
    
    def _parse_fractional(self, text: str) -> float:
        """Parse fractional dimensions like 1/4, 2-1/2, 1 1/4, etc."""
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
        
        # Handle decimals
        try:
            return float(text)
        except ValueError:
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
        return 0.0
    
    def _gauge_to_thickness(self, gauge: int) -> float:
        """Convert gauge to thickness in inches (steel gauge table)"""
        gauge_table = {
            8: 0.1644, 9: 0.1495, 10: 0.1345, 11: 0.1196, 12: 0.1046,
            13: 0.0897, 14: 0.0747, 16: 0.0598, 18: 0.0478, 20: 0.0359,
            22: 0.0299, 24: 0.0239
        }
        return gauge_table.get(gauge, 0.1)  # Default fallback
    
    def _build_linear_description(self, result: ExtractedDimensions) -> str:
        """Build normalized description for linear materials"""
        desc = result.material_type
        
        if result.diameter:
            desc += f" {result.diameter:.3f}\" DIA"
        elif result.width and result.thickness:
            desc += f" {result.width:.3f}\"x{result.thickness:.3f}\""
        elif result.width and result.length:
            desc += f" {result.width:.3f}\"x{result.length:.3f}\""
        
        if result.gauge:
            desc += f" CAL {result.gauge}"
        elif result.schedule:
            desc += f" Cédula {result.schedule}"
        
        return desc
    
    def _build_area_description(self, result: ExtractedDimensions) -> str:
        """Build normalized description for area materials"""
        desc = result.material_type
        
        if result.thickness:
            desc += f" {result.thickness:.3f}\""
        elif result.gauge:
            desc += f" CAL {result.gauge}"
        
        return desc