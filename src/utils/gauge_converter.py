"""
Gauge Converter - Convert sheet metal gauges to actual thickness
"""
from typing import Dict, Optional
import logging

from .logger import get_logger

logger = get_logger(__name__)


class GaugeConverter:
    """
    Convert between sheet metal gauge numbers and actual thickness
    Supports multiple gauge standards
    """
    
    def __init__(self):
        # Standard gauge tables - thickness in inches
        self.gauge_tables = {
            'steel': {  # US Standard Gauge for steel
                3: 0.2391,
                4: 0.2242,
                5: 0.2092,
                6: 0.1943,
                7: 0.1793,
                8: 0.1644,
                9: 0.1495,
                10: 0.1345,
                11: 0.1196,
                12: 0.1046,
                13: 0.0897,
                14: 0.0747,
                15: 0.0673,
                16: 0.0598,
                17: 0.0538,
                18: 0.0478,
                19: 0.0418,
                20: 0.0359,
                21: 0.0329,
                22: 0.0299,
                23: 0.0269,
                24: 0.0239,
                25: 0.0209,
                26: 0.0179,
                27: 0.0164,
                28: 0.0149
            },
            'aluminum': {  # Aluminum Association gauge
                3: 0.229,
                4: 0.204,
                5: 0.182,
                6: 0.162,
                7: 0.144,
                8: 0.129,
                9: 0.114,
                10: 0.102,
                11: 0.091,
                12: 0.081,
                13: 0.072,
                14: 0.064,
                15: 0.057,
                16: 0.051,
                17: 0.045,
                18: 0.040,
                19: 0.036,
                20: 0.032,
                21: 0.028,
                22: 0.025,
                23: 0.023,
                24: 0.020,
                25: 0.018,
                26: 0.017,
                27: 0.014,
                28: 0.013
            },
            'stainless': {  # Stainless Steel gauge
                3: 0.25,
                4: 0.224,
                5: 0.20,
                6: 0.18,
                7: 0.16,
                8: 0.14,
                9: 0.125,
                10: 0.109,
                11: 0.094,
                12: 0.081,
                13: 0.070,
                14: 0.063,
                15: 0.056,
                16: 0.050,
                17: 0.044,
                18: 0.040,
                19: 0.036,
                20: 0.032,
                21: 0.028,
                22: 0.025,
                23: 0.022,
                24: 0.020,
                25: 0.018,
                26: 0.017,
                27: 0.016,
                28: 0.015
            }
        }
        
        # Common material keywords to gauge type mapping
        self.material_gauge_map = {
            'steel': ['steel', 'acero', 'mild steel', 'carbon steel'],
            'stainless': ['stainless', 'inoxidable', 'stainless steel', 'ss', 'inox'],
            'aluminum': ['aluminum', 'aluminium', 'aluminio', 'al']
        }
    
    def convert_gauge_to_thickness(self, gauge: int, 
                                 material: str = 'steel') -> Optional[float]:
        """
        Convert gauge number to thickness in inches
        
        Args:
            gauge: Gauge number (e.g., 14, 16, 18)
            material: Material type ('steel', 'aluminum', 'stainless')
        
        Returns:
            Thickness in inches, or None if not found
        """
        material = material.lower()
        
        # Map material variations to standard types
        for standard_material, keywords in self.material_gauge_map.items():
            if any(keyword in material for keyword in keywords):
                material = standard_material
                break
        
        if material not in self.gauge_tables:
            logger.warning(f"Unknown material for gauge conversion: {material}")
            material = 'steel'  # Default to steel
        
        thickness = self.gauge_tables[material].get(gauge)
        
        if thickness is None:
            logger.warning(f"Gauge {gauge} not found for {material}")
        
        return thickness
    
    def find_closest_gauge(self, thickness: float, 
                          material: str = 'steel') -> Optional[int]:
        """
        Find the closest gauge for a given thickness
        
        Args:
            thickness: Thickness in inches
            material: Material type
        
        Returns:
            Closest gauge number, or None if not found
        """
        material = material.lower()
        
        # Map material variations
        for standard_material, keywords in self.material_gauge_map.items():
            if any(keyword in material for keyword in keywords):
                material = standard_material
                break
        
        if material not in self.gauge_tables:
            material = 'steel'
        
        gauge_table = self.gauge_tables[material]
        
        # Find closest thickness
        closest_gauge = None
        min_difference = float('inf')
        
        for gauge, gauge_thickness in gauge_table.items():
            difference = abs(thickness - gauge_thickness)
            if difference < min_difference:
                min_difference = difference
                closest_gauge = gauge
        
        return closest_gauge
    
    def is_valid_gauge(self, gauge: int, material: str = 'steel') -> bool:
        """Check if a gauge number is valid for the material"""
        material = material.lower()
        
        for standard_material, keywords in self.material_gauge_map.items():
            if any(keyword in material for keyword in keywords):
                material = standard_material
                break
        
        if material not in self.gauge_tables:
            material = 'steel'
        
        return gauge in self.gauge_tables[material]
    
    def get_gauge_info(self, gauge: int, material: str = 'steel') -> Dict:
        """
        Get complete information about a gauge
        
        Returns:
            Dictionary with thickness, decimal equivalent, and fraction
        """
        thickness = self.convert_gauge_to_thickness(gauge, material)
        
        if thickness is None:
            return {}
        
        # Convert to common fractions
        fraction = self._decimal_to_fraction(thickness)
        
        return {
            'gauge': gauge,
            'material': material,
            'thickness_inches': thickness,
            'thickness_mm': round(thickness * 25.4, 3),
            'fraction_approx': fraction,
            'decimal': f"{thickness:.4f}\""
        }
    
    def _decimal_to_fraction(self, decimal: float) -> str:
        """Convert decimal to approximate fraction"""
        # Common fractions for sheet metal
        common_fractions = {
            0.0625: "1/16",
            0.0938: "3/32", 
            0.1250: "1/8",
            0.1563: "5/32",
            0.1875: "3/16",
            0.2188: "7/32",
            0.2500: "1/4",
            0.3125: "5/16",
            0.3750: "3/8",
            0.4375: "7/16",
            0.5000: "1/2"
        }
        
        # Find closest fraction
        closest_fraction = None
        min_difference = float('inf')
        
        for frac_decimal, frac_str in common_fractions.items():
            difference = abs(decimal - frac_decimal)
            if difference < min_difference:
                min_difference = difference
                closest_fraction = frac_str
        
        # If very close to a standard fraction, use it
        if min_difference < 0.005:
            return closest_fraction
        else:
            return f"{decimal:.4f}\""
    
    def detect_gauge_in_text(self, text: str) -> Optional[Dict]:
        """
        Detect gauge information in text description
        
        Returns:
            Dictionary with gauge info if found, None otherwise
        """
        import re
        
        # Patterns for gauge detection
        gauge_patterns = [
            r'(?:gauge|ga|calibre|cal)\s*(\d{1,2})',  # "gauge 14", "cal 16"
            r'(\d{1,2})\s*(?:gauge|ga|calibre|cal)',  # "14 gauge", "16 ga"
            r'(?:g|ga)\s*(\d{1,2})',                  # "g14", "ga 16"  
            r'(\d{1,2})\s*(?:g|ga)(?!\w)',           # "14g", "16 ga"
            r'C(\d{1,2})',                           # "C10", "C14" (as in your example)
        ]
        
        text_lower = text.lower()
        
        for pattern in gauge_patterns:
            match = re.search(pattern, text_lower)
            if match:
                gauge_num = int(match.group(1))
                
                # Detect material from context
                material = 'steel'  # default
                if any(word in text_lower for word in ['stainless', 'inoxidable', 'ss']):
                    material = 'stainless'
                elif any(word in text_lower for word in ['aluminum', 'aluminium', 'aluminio']):
                    material = 'aluminum'
                
                # Validate gauge
                if self.is_valid_gauge(gauge_num, material):
                    gauge_info = self.get_gauge_info(gauge_num, material)
                    gauge_info['detected_pattern'] = match.group(0)
                    gauge_info['original_text'] = text
                    return gauge_info
        
        return None
    
    def get_supported_gauges(self, material: str = 'steel') -> list:
        """Get list of supported gauge numbers for a material"""
        material = material.lower()
        
        for standard_material, keywords in self.material_gauge_map.items():
            if any(keyword in material for keyword in keywords):
                material = standard_material
                break
        
        if material not in self.gauge_tables:
            material = 'steel'
        
        return sorted(self.gauge_tables[material].keys())