"""
Multi-Unit Formatter - Formateador de dimensiones en múltiples unidades
Permite mostrar dimensiones en pulgadas, milímetros y calibre/cédula simultáneamente
"""
from typing import Optional, Tuple
import re


class MultiUnitFormatter:
    """Formateador para mostrar dimensiones en múltiples unidades"""

    def __init__(self):
        # Conversion factor: 1 inch = 25.4 mm
        self.INCH_TO_MM = 25.4

        # Common gauge to inches mapping (steel sheet)
        self.gauge_to_inches = {
            8: 0.1285, 9: 0.1143, 10: 0.1345, 11: 0.1196, 12: 0.1046,
            13: 0.0897, 14: 0.0747, 16: 0.0598, 18: 0.0478, 20: 0.0359,
            22: 0.0299, 24: 0.0239, 26: 0.0179, 28: 0.0149, 30: 0.0120
        }

        # Reverse mapping for finding gauge from thickness
        self.inches_to_gauge = {v: k for k, v in self.gauge_to_inches.items()}

        # Schedule to inches mapping (pipe wall thickness)
        self.schedule_to_inches = {
            10: 0.109, 20: 0.109, 30: 0.133, 40: 0.140,
            60: 0.154, 80: 0.179, 120: 0.218, 160: 0.250
        }

        # Reverse mapping for finding schedule from thickness
        self.inches_to_schedule = {v: k for k, v in self.schedule_to_inches.items()}

    def inches_to_mm(self, inches: float) -> float:
        """Convert inches to millimeters"""
        return inches * self.INCH_TO_MM

    def mm_to_inches(self, mm: float) -> float:
        """Convert millimeters to inches"""
        return mm / self.INCH_TO_MM

    def find_closest_gauge(self, thickness_inches: float, tolerance: float = 0.005) -> Optional[int]:
        """Find the closest gauge number for a given thickness in inches"""
        for thickness, gauge in self.inches_to_gauge.items():
            if abs(thickness_inches - thickness) <= tolerance:
                return gauge
        return None

    def find_closest_schedule(self, thickness_inches: float, tolerance: float = 0.005) -> Optional[int]:
        """Find the closest schedule number for a given thickness in inches"""
        for thickness, schedule in self.inches_to_schedule.items():
            if abs(thickness_inches - thickness) <= tolerance:
                return schedule
        return None

    def format_dimension_multi_unit(self, value_inches: Optional[float],
                                  dimension_type: str = "length",
                                  material_type: str = None,
                                  gauge_number: Optional[int] = None,
                                  schedule_number: Optional[int] = None) -> str:
        """
        Format a dimension showing multiple units

        Args:
            value_inches: Dimension in inches
            dimension_type: "length", "width", "thickness"
            material_type: Material type for context (e.g., "LAMINA", "TUBO")
            gauge_number: Known gauge number
            schedule_number: Known schedule number

        Returns:
            Formatted string like "4.7mm (0.187", Cal.16)" or "38.1mm (1.5")"
        """
        if value_inches is None or value_inches == 0:
            return "N/A"

        # Base values
        inches_str = f"{value_inches:.3f}".rstrip('0').rstrip('.')
        mm_value = self.inches_to_mm(value_inches)
        mm_str = f"{mm_value:.1f}mm"

        # For thickness, try to add gauge or schedule info
        if dimension_type == "thickness":
            spec_info = ""

            # If gauge number is known, use it
            if gauge_number is not None:
                spec_info = f", Cal.{gauge_number}"
            # If schedule number is known, use it
            elif schedule_number is not None:
                spec_info = f", Céd.{schedule_number}"
            # Otherwise, try to detect from thickness
            else:
                # Try to find gauge for sheet materials
                if material_type and any(sheet_type in material_type.upper()
                                       for sheet_type in ["LAMINA", "PLACA", "SHEET"]):
                    detected_gauge = self.find_closest_gauge(value_inches)
                    if detected_gauge:
                        spec_info = f", Cal.{detected_gauge}"

                # Try to find schedule for tube materials
                elif material_type and any(tube_type in material_type.upper()
                                         for tube_type in ["TUBO", "TUBE", "PIPE"]):
                    detected_schedule = self.find_closest_schedule(value_inches)
                    if detected_schedule:
                        spec_info = f", Céd.{detected_schedule}"

            return f'{mm_str} ({inches_str}"{spec_info})'

        # For length and width, show mm first then inches
        return f'{mm_str} ({inches_str}")'

    def format_dimension_simple(self, value_inches: Optional[float]) -> str:
        """Simple formatting - just inches with mm in parentheses"""
        if value_inches is None or value_inches == 0:
            return "N/A"

        inches_str = f"{value_inches:.3f}".rstrip('0').rstrip('.')
        mm_value = self.inches_to_mm(value_inches)
        mm_str = f"{mm_value:.1f}mm"

        return f'{mm_str} ({inches_str}")'

    def format_shopping_list_spec(self, largo: Optional[float], ancho: Optional[float],
                                 espesor: Optional[float], material_description: str) -> str:
        """
        Format a complete material specification for shopping lists

        Returns formatted string like: "PTR 38.1mm (1.5") x 38.1mm (1.5") x 3.0mm (0.119", Cal.14)"
        """
        specs = []

        # Determine material type for context
        material_upper = material_description.upper()

        # Format each dimension that exists
        if largo and largo > 0:
            specs.append(self.format_dimension_simple(largo))
        if ancho and ancho > 0:
            specs.append(self.format_dimension_simple(ancho))
        if espesor and espesor > 0:
            specs.append(self.format_dimension_multi_unit(espesor, "thickness", material_description))

        if not specs:
            return "Dimensiones no disponibles"

        return " x ".join(specs)

    def detect_and_extract_specs(self, description: str) -> Tuple[Optional[int], Optional[int], Optional[str]]:
        """
        Extract gauge, schedule, and specification text from description

        Returns:
            (gauge_number, schedule_number, specification_text)
        """
        gauge_number = None
        schedule_number = None
        specification_text = None

        # Look for gauge patterns
        gauge_patterns = [
            r'cal\.?\s*(\d+)',
            r'calibre\s+(\d+)',
            r'gauge\s+(\d+)',
            r'ga\.?\s*(\d+)'
        ]

        for pattern in gauge_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                gauge_number = int(match.group(1))
                specification_text = match.group(0)
                break

        # Look for schedule patterns
        schedule_patterns = [
            r'c[eé]dula\s+(\d+)',
            r'schedule\s+(\d+)',
            r'sch\.?\s*(\d+)',
            r'ced\.?\s*(\d+)'
        ]

        for pattern in schedule_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                schedule_number = int(match.group(1))
                specification_text = match.group(0)
                break

        return gauge_number, schedule_number, specification_text