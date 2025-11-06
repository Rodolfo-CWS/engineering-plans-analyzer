"""
Spanish Engineering Terms Dictionary
Manejo sistemático de terminología de ingeniería en español
"""
from typing import Dict, List, Set
import re


class SpanishTermsDictionary:
    """Diccionario de términos de ingeniería en español para procesamiento robusto"""

    def __init__(self):
        # Términos de procesos manufactureros (español)
        self.process_terms = {
            'MAQUINADO': 'MACHINED',
            'DOBLEZ': 'BENT',
            'SOLDADO': 'WELDED',
            'CORTE': 'CUT',
            'TALADRADO': 'DRILLED',
            'FRESADO': 'MILLED',
            'TORNEADO': 'TURNED',
            'ESPECIAL': 'SPECIAL',
            'CTE ESPECIAL': 'SPECIAL CUT',
            'PINTURA': 'PAINTED',
            'GALVANIZADO': 'GALVANIZED'
        }

        # Términos de materiales (español)
        self.material_terms = {
            'ACERO': 'STEEL',
            'HIERRO': 'IRON',
            'ALUMINIO': 'ALUMINUM',
            'INOXIDABLE': 'STAINLESS',
            'CARBONO': 'CARBON',
            'ESTRUCTURAL': 'STRUCTURAL'
        }

        # Términos de especificaciones técnicas
        self.specification_terms = {
            'CALIBRE': 'GAUGE',
            'CÉDULA': 'SCHEDULE',
            'ESPESOR': 'THICKNESS',
            'DIÁMETRO': 'DIAMETER',
            'LONGITUD': 'LENGTH',
            'ANCHO': 'WIDTH',
            'LARGO': 'LENGTH'
        }

        # Términos de colores (comunes en ingeniería)
        self.color_terms = {
            'NEGRO': 'BLACK',
            'BLANCO': 'WHITE',
            'ROJO': 'RED',
            'AZUL': 'BLUE',
            'VERDE': 'GREEN',
            'AMARILLO': 'YELLOW',
            'GRIS': 'GRAY'
        }

        # Patrones regex para detección automática
        self.spanish_process_pattern = r'\b(?:MAQUINADO|DOBLEZ|SOLDADO|CORTE|CTE\s+ESPECIAL|ESPECIAL|TALADRADO|FRESADO|TORNEADO|PINTURA|GALVANIZADO)\b'
        self.spanish_material_pattern = r'\b(?:ACERO|HIERRO|ALUMINIO|INOXIDABLE|CARBONO|ESTRUCTURAL)\b'

    def detect_spanish_terms(self, description: str) -> Dict[str, List[str]]:
        """
        Detecta términos en español en una descripción

        Returns:
            Dict con categorías de términos encontrados
        """
        found_terms = {
            'processes': [],
            'materials': [],
            'specifications': [],
            'colors': []
        }

        description_upper = description.upper()

        # Buscar procesos
        for spanish_term, english_term in self.process_terms.items():
            if spanish_term in description_upper:
                found_terms['processes'].append(spanish_term)

        # Buscar materiales
        for spanish_term, english_term in self.material_terms.items():
            if spanish_term in description_upper:
                found_terms['materials'].append(spanish_term)

        # Buscar especificaciones
        for spanish_term, english_term in self.specification_terms.items():
            if spanish_term in description_upper:
                found_terms['specifications'].append(spanish_term)

        # Buscar colores
        for spanish_term, english_term in self.color_terms.items():
            if spanish_term in description_upper:
                found_terms['colors'].append(spanish_term)

        return found_terms

    def is_spanish_dominant(self, description: str) -> bool:
        """
        Determina si una descripción es predominantemente en español
        """
        spanish_indicators = 0

        # Contar términos en español
        found_terms = self.detect_spanish_terms(description)
        spanish_indicators = sum(len(terms) for terms in found_terms.values())

        # Buscar indicadores adicionales
        description_upper = description.upper()

        # Patrones de español
        spanish_patterns = [
            r'\bCAL\.\d+\b',  # CAL.16
            r'\bCÉDULA\s+\d+\b',  # CÉDULA 30
            r'\bESPESOR\b',
            r'\bDIÁMETRO\b',
            r'\bLONGITUD\b'
        ]

        for pattern in spanish_patterns:
            if re.search(pattern, description_upper):
                spanish_indicators += 1

        return spanish_indicators >= 2

    def normalize_spanish_description(self, description: str) -> str:
        """
        Normaliza términos en español para mejor procesamiento
        """
        normalized = description

        # Normalizar términos de proceso comunes
        replacements = {
            # Variaciones de calibre
            r'\bCALIBRE\s+(\d+)\b': r'CAL.\1',
            r'\bCAL\s+(\d+)\b': r'CAL.\1',

            # Variaciones de cédula
            r'\bCEDULA\s+(\d+)\b': r'CED.\1',
            r'\bSCH\.\s*(\d+)\b': r'CED.\1',
            r'\bSCHEDULE\s+(\d+)\b': r'CED.\1',

            # Normalizar espacios en procesos especiales
            r'\bCTE\s+ESPECIAL\b': r'CTE ESPECIAL',
            r'\bCORTE\s+ESPECIAL\b': r'CTE ESPECIAL',

            # Normalizar medidas
            r'\bX\s+': r' X ',  # Espacios alrededor de X
            r'\s+X\s+': r' X ',  # Múltiples espacios
        }

        for pattern, replacement in replacements.items():
            normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)

        return normalized.strip()

    def get_trailing_number_context(self, description: str) -> Dict[str, any]:
        """
        Analiza el contexto de números trailing para mejor interpretación
        """
        context = {
            'has_spanish_process': False,
            'process_terms': [],
            'likely_length_number': None,
            'confidence': 0.0,
            'unit_hint': None,  # 'mm' o 'inches'
            'number_position': None  # 'leading' o 'trailing'
        }

        # Detectar procesos en español
        found_terms = self.detect_spanish_terms(description)
        if found_terms['processes']:
            context['has_spanish_process'] = True
            context['process_terms'] = found_terms['processes']

        # PATRÓN 1: Números grandes al INICIO (más común en este proyecto)
        # Ejemplos: "1298 PTR 4" x 2"", "1400 PTR 2" x 2"", "140 Angulo"
        leading_pattern = r'^(\d{2,})\s+(?:PTR|ANGULO|TUBO|LAMINA|PLACA|SOLERA|CANAL|REDONDO|CUADRADO)'
        match = re.search(leading_pattern, description, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            context['likely_length_number'] = number
            context['number_position'] = 'leading'
            # Heurística para unidades: números grandes (>500) probablemente en mm
            context['unit_hint'] = 'mm' if number > 500 else 'inches'
            context['confidence'] = 0.95
            return context

        # PATRÓN 1.5: Números al inicio con números adicionales (caso especial)
        # Ejemplo: "140 58 Placa" → 140 es longitud, 58 es posición/ID
        # Ejemplo: "700 70 Placa" → 700 es longitud, 70 es código/posición
        multi_number_pattern = r'^(\d{2,})\s+\d+\s+(?:PLACA|LAMINA|ANGULO|PTR)'
        match = re.search(multi_number_pattern, description, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            context['likely_length_number'] = number
            context['number_position'] = 'leading'
            context['unit_hint'] = 'mm' if number > 500 else 'inches'
            context['confidence'] = 0.9
            return context

        # PATRÓN ESPECIAL: Materiales con código de posición
        # Ejemplo: "200 Solera 1/4 x 1-1/2"" → 200 es longitud
        code_material_pattern = r'^(\d{2,})\s+(?:SOLERA|SOLR)\s+[\d/]+\s*["\']?\s*x'
        match = re.search(code_material_pattern, description, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            context['likely_length_number'] = number
            context['number_position'] = 'leading'
            # Para números pequeños como 200, más probable que sea mm
            context['unit_hint'] = 'mm' if number <= 1000 else 'inches'
            context['confidence'] = 0.85
            return context

        # PATRÓN 2: Números grandes al final con procesos específicos
        # Ejemplos: "PTR 2" x 2" ASTM A-500 1298 MAQUINADO"
        spanish_trailing_pattern = r'(\d{2,})\s+(?:MAQUINADO|DOBLEZ|CTE\s+ESPECIAL|ESPECIAL|CORTE|SOLDADO)\s*$'
        match = re.search(spanish_trailing_pattern, description, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            context['likely_length_number'] = number
            context['number_position'] = 'trailing'
            context['unit_hint'] = 'mm' if number > 500 else 'inches'
            context['confidence'] = 0.9
            return context

        # PATRÓN 3: Números grandes después de especificaciones ASTM
        # Ejemplos: "PTR ASTM A-500 1496", "ANGULO ASTM A-36 140"
        astm_pattern = r'(?:ASTM\s+)?A-\d+\s+(\d{2,})\s*(?:MAQUINADO|DOBLEZ|ESPECIAL|$)'
        match = re.search(astm_pattern, description, re.IGNORECASE)
        if match:
            number = float(match.group(1))
            context['likely_length_number'] = number
            context['number_position'] = 'trailing'
            context['unit_hint'] = 'mm' if number > 500 else 'inches'
            context['confidence'] = 0.8
            return context

        # PATRÓN 4: Cualquier número grande (3+ dígitos) al final
        # Fallback para casos no cubiertos
        general_large_number = r'(\d{3,})\s*$'
        match = re.search(general_large_number, description)
        if match:
            number = float(match.group(1))
            # Solo si es probable longitud (>= 100mm)
            if number >= 100:
                context['likely_length_number'] = number
                context['number_position'] = 'trailing'
                context['unit_hint'] = 'mm' if number > 500 else 'inches'
                context['confidence'] = 0.7

        return context


# Instancia global para uso fácil
spanish_terms = SpanishTermsDictionary()