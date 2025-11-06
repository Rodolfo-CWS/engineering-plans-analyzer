"""
Dimension Extractor - Extracción inteligente de dimensiones con análisis semántico
"""
import re
import logging
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from enum import Enum

from ..utils.logger import get_logger
from ..utils.spanish_terms import spanish_terms

logger = get_logger(__name__)


class DimensionType(Enum):
    """Tipos de dimensiones detectadas"""
    LINEAR = "lineal"  # Para tubos, soleras, ángulos (largo)
    AREA = "area"     # Para láminas, placas (largo × ancho)
    PIECE = "pieza"   # Para pernos, elementos contados por unidad


@dataclass
class ExtractedDimensions:
    """Dimensiones extraídas de una descripción"""
    largo: Optional[float] = None      # Longitud/Length
    ancho: Optional[float] = None      # Ancho/Width
    espesor: Optional[float] = None    # Espesor/Thickness/Calibre
    diameter: Optional[float] = None    # Diámetro (para tubos redondos)

    # Multi-unit storage for enhanced display
    largo_mm: Optional[float] = None
    ancho_mm: Optional[float] = None
    espesor_mm: Optional[float] = None

    # Thickness specification metadata
    gauge_number: Optional[int] = None          # Calibre number (e.g., 14, 16)
    schedule_number: Optional[int] = None       # Cédula number (e.g., 30, 40, 80)
    thickness_specification: Optional[str] = None  # Original spec ("Cal.14", "Cédula 30")

    # Metadatos
    dimension_type: DimensionType = DimensionType.PIECE
    thickness_unit: str = "pulgadas"   # pulgadas, mm, calibre
    confidence: float = 0.0
    original_text: str = ""

    # Unit detection metadata
    length_unit_detected: Optional[str] = None  # "mm", "inches", "auto"
    unit_detection_confidence: float = 0.0
    conversion_applied: bool = False


class DimensionExtractor:
    """
    Extractor de dimensiones con análisis semántico mejorado
    Maneja múltiples nomenclaturas y unidades
    """

    def __init__(self, default_length_unit: str = "mm", enable_auto_detection: bool = True):
        # Tabla de conversión de calibres a espesor (pulgadas)
        self.gauge_table = {
            8: 0.1285, 9: 0.1143, 10: 0.1345, 11: 0.1196, 12: 0.1046,
            13: 0.0897, 14: 0.0747, 16: 0.0598, 18: 0.0478, 20: 0.0359,
            22: 0.0299, 24: 0.0239, 26: 0.0179, 28: 0.0149, 30: 0.0120
        }

        # Tabla de conversión de cédulas (schedule) a espesor de pared (pulgadas)
        # Para tubos nominales de 1" a 8" - valores estándar ANSI B36.10
        self.schedule_table = {
            10: 0.109,   # Schedule 10
            20: 0.109,   # Schedule 20
            30: 0.133,   # Schedule 30
            40: 0.140,   # Schedule 40 (estándar)
            60: 0.154,   # Schedule 60
            80: 0.179,   # Schedule 80 (extra fuerte)
            120: 0.218,  # Schedule 120
            160: 0.250   # Schedule 160 (XXS)
        }

        # Mapeo de fracciones comunes a decimales para calibres
        self.fraction_to_decimal = {
            "1/8": 0.125, "3/16": 0.1875, "1/4": 0.25, "5/16": 0.3125,
            "3/8": 0.375, "7/16": 0.4375, "1/2": 0.5, "9/16": 0.5625,
            "5/8": 0.625, "11/16": 0.6875, "3/4": 0.75, "13/16": 0.8125,
            "7/8": 0.875, "15/16": 0.9375, "1": 1.0
        }

        # Unit detection settings
        self.default_length_unit = default_length_unit  # "mm" or "inches"
        self.enable_auto_detection = enable_auto_detection

        # Color to gauge mapping (based on common industry practice)
        self.color_gauge_mapping = {
            'verde': 11,    # Verde = CAL 11
            'vde': 11,      # VDE = Verde = CAL 11
            'azul': 14,     # Azul = CAL 14
            'rojo': 10,     # Rojo = CAL 10
            'amarillo': 12, # Amarillo = CAL 12
            'blue': 14,
            'red': 10,
            'green': 11,
            'yellow': 12
        }

        # Patrones de espesor/calibre
        self.thickness_patterns = [
            # Color-based caliber (VDE, Verde, Azul, etc.)
            r'(verde|vde|azul|rojo|amarillo|blue|red|green|yellow)(?:\s|$)',

            # Gauge con valor entre paréntesis (HSS format): 11GA (.120)
            r'(\d+)GA\s*\(([^\)]+)\)',
            r'gauge\s+(\d+)\s*\(([^\)]+)\)',

            # Calibre variations
            r'cal\.?\s*(\d+)',
            r'calibre\s+(\d+)',
            r'c(\d+)(?:\s|$)',
            r'gauge\s+(\d+)',
            r'ga\.?\s*(\d+)',

            # Thickness variations with fractions
            r'espesor\s+([\d\.\/\-]+)\s*["\']?',
            r'thickness\s+([\d\.\/\-]+)\s*["\']?',
            r'esp\.?\s+([\d\.\/\-]+)\s*["\']?',
            r'thick\.?\s+([\d\.\/\-]+)\s*["\']?',

            # Direct fraction patterns (like "3/16" at start)
            r'^(\d+\/\d+)\s*["\']?',  # Fraction at beginning
            r'\s+(\d+\/\d+)\s*["\']?',  # Fraction with spaces
            r'(\d+\/\d+)["\']?x',  # Fraction before 'x'

            # CAL + fraction patterns
            r'cal\.?\s*(\d+\/\d+)',
            r'calibre\s+(\d+\/\d+)',

            # Cédula (schedule)
            r'c[eé]dula\s+(\d+)',
            r'schedule\s+(\d+)',
            r'sch\.?\s*(\d+)',
        ]

        # Patrones de dimensiones (largo x ancho x espesor)
        self.dimension_patterns = [
            # NUEVO: HSS con gauge y 4 dimensiones: HSS 2.00 X 2.00 X 11GA (.120) X 84.75
            r'hss\s+([\d\.]+)\s*[xX]\s*([\d\.]+)\s*[xX]\s*\d+GA\s*\([^\)]+\)\s*[xX]\s*([\d\.]+)',

            # Formato específico: 48"X120" (para láminas)
            r'(\d+)"X(\d+)"',

            # Formato completo: X x Y x Z (minúscula)
            r'([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?',

            # Formato completo: X X Y X Z (mayúscula)
            r'([\d\.\/\-]+)\s*["\']?\s*X\s*([\d\.\/\-]+)\s*["\']?\s*X\s*([\d\.\/\-]+)\s*["\']?',

            # ENHANCED: Formato con "de" mejorado para PTR (PTR de 1.5" x 1.5" x 10.2")
            r'de\s+([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?\s*(?:x\s*([\d\.\/\-]+)\s*["\']?)?',

            # ENHANCED: Formato PTR mejorado (PTR 2" x 2" x 0.125")
            r'ptr\s+([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?\s*(?:x\s*([\d\.\/\-]+)\s*["\']?)?',

            # ENHANCED: Formato SOLERA mejorado (SOLERA 1/4" X 2")
            r'solera\s+([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?',

            # ENHANCED: Formato ANGULO mejorado (ANGULO 3/16" x 1-1/2")
            r'[aá]ngulo\s+([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?',

            # Formato doble: X x Y (minúscula)
            r'([\d\.\/\-]+)\s*["\']?\s*x\s*([\d\.\/\-]+)\s*["\']?',

            # Formato doble: X X Y (mayúscula)
            r'([\d\.\/\-]+)\s*["\']?\s*X\s*([\d\.\/\-]+)\s*["\']?',

            # Diámetro: DIA. x longitud (soporta .50 DIA. x 2.50) - ORDEN IMPORTA
            r'(\.?\d+(?:\.\d+)?(?:/\d+)?)\s*dia\.?\s*x\s*(\.?\d+(?:\.\d+)?(?:/\d+)?)\s*lg\.?',  # .50 DIA. x 2.50 LG.
            r'(\.?\d+(?:\.\d+)?(?:/\d+)?)\s*dia\.?\s*x\s*(\.?\d+(?:\.\d+)?(?:/\d+)?)',          # .50 DIA. x 2.50
            r'[øØ]\s*(\.?\d+(?:\.\d+)?(?:/\d+)?)\s*x\s*(\.?\d+(?:\.\d+)?(?:/\d+)?)',            # Ø.50 x 2.50

            # ENHANCED: PTR con dimensión única (PTR 1-1/2" → cuadrado 1.5" x 1.5")
            r'ptr\s+([\d\-\/\.]+)\s*["\']?(?:\s+(?!x|X|de))',

            # ENHANCED: TUBO con dimensión única (TUBO 1-1/4" → diámetro 1.25")
            r'tubo\s+([\d\-\/\.]+)\s*["\']?(?:\s+(?!x|X|c[eé]dula|schedule))',

            # ENHANCED: REDONDO con dimensión (Redondo 2" → diámetro 2.0")
            r'redondo\s+([\d\-\/\.]+)\s*["\']?',

            # ENHANCED: CUADRADO con dimensión (Cuadrado 1/2" → 0.5" x 0.5")
            r'cuadrado\s+([\d\-\/\.]+)\s*["\']?',

            # Mixed fractions en patrones existentes (incluye fracciones con guión)
            r'([\d\-\/\.]+)\s*["\']?\s*[xX]\s*([\d\-\/\.]+)\s*["\']?',
        ]

    def extract_dimensions(self, description: str, material_type: str = None) -> ExtractedDimensions:
        """
        Extrae dimensiones de una descripción de material

        Args:
            description: Descripción del material
            material_type: Tipo de material (PTR, LAMINA, etc.) para contexto

        Returns:
            ExtractedDimensions con dimensiones extraídas
        """
        desc_clean = description.strip()

        # Normalizar términos en español para mejor procesamiento
        desc_normalized = spanish_terms.normalize_spanish_description(desc_clean)
        desc_lower = desc_normalized.lower()

        logger.debug(f"Extrayendo dimensiones de: '{description}' (normalizado: '{desc_normalized}', tipo: {material_type})")

        result = ExtractedDimensions(original_text=desc_clean)

        # Determinar tipo de dimensión basado en material
        result.dimension_type = self._determine_dimension_type(material_type, desc_lower)

        # Extraer espesor/calibre primero
        result.espesor, result.thickness_unit = self._extract_thickness(desc_lower)

        # Extraer dimensiones principales (usar descripción normalizada)
        dimensions = self._extract_main_dimensions(desc_normalized)

        # Detectar y procesar longitud con palabra LENGTH (antes de asignar dimensiones)
        result = self._process_length_keyword(result, desc_normalized)

        # Detectar números al final como longitud total (antes de asignar dimensiones)
        result = self._process_trailing_length(result, desc_normalized)

        # Asignar dimensiones según tipo de material (después de procesar longitudes)
        result = self._assign_dimensions(result, dimensions, material_type)

        # Calcular confianza
        result.confidence = self._calculate_confidence(result, desc_lower)

        # Procesar especificaciones multi-unidad
        result = self._process_multi_unit_specs(result, desc_clean, material_type)

        logger.debug(f"Dimensiones extraídas: L={result.largo}, A={result.ancho}, E={result.espesor} (conf: {result.confidence:.2f})")

        return result

    def _determine_dimension_type(self, material_type: str, description: str) -> DimensionType:
        """Determina el tipo de dimensión basado en el material"""
        if not material_type:
            return DimensionType.PIECE

        material_upper = material_type.upper()

        # Materiales lineales (medidos por longitud)
        linear_materials = ['PTR', 'TUBO', 'SOLERA', 'ANGULO', 'CANAL', 'VIGA']
        if any(mat in material_upper for mat in linear_materials):
            return DimensionType.LINEAR

        # Materiales de área (medidos por área)
        area_materials = ['LAMINA', 'PLACA', 'SHEET', 'METAL_DESPLEGADO']
        if any(mat in material_upper for mat in area_materials):
            return DimensionType.AREA

        return DimensionType.PIECE

    def _extract_thickness(self, description: str) -> Tuple[Optional[float], str]:
        """Extrae espesor o calibre de la descripción"""

        # PRIMERO: Buscar cédulas/schedules de tubos (tiene prioridad sobre espesores directos)
        schedule_patterns = [
            r'sch\.?\s*(\d+)',
            r'schedule\s+(\d+)',
            r'c[eé]dula\s+(\d+)',
            r'ced\.?\s*(\d+)'
        ]

        for pattern in schedule_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                schedule_num = int(match.group(1))
                if schedule_num in self.schedule_table:
                    # Convertir schedule a espesor usando la tabla
                    thickness = self.schedule_table[schedule_num]
                    logger.debug(f"Schedule {schedule_num} convertido a espesor: {thickness}\" (prioridad alta)")
                    return thickness, "schedule"

        # SEGUNDO: Buscar calibres y espesores
        for pattern in self.thickness_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                # Patrón especial para HSS gauge con valor: 11GA (.120)
                if 'GA' in pattern.upper() and '(' in pattern:
                    try:
                        # El segundo grupo tiene el valor entre paréntesis
                        thickness_value = self._parse_measurement(match.group(2))
                        if thickness_value:
                            logger.debug(f"Gauge HSS: {match.group(1)}GA = {thickness_value}\" (extraído de paréntesis)")
                            return thickness_value, "gauge"
                    except (IndexError, ValueError):
                        pass
                    continue

                value_str = match.group(1)

                # Si es color (VDE, Verde, Azul, etc.)
                if value_str.lower() in self.color_gauge_mapping:
                    color_gauge = self.color_gauge_mapping[value_str.lower()]
                    if color_gauge in self.gauge_table:
                        logger.debug(f"Color {value_str} → Calibre {color_gauge} → {self.gauge_table[color_gauge]}\"")
                        return self.gauge_table[color_gauge], "calibre"

                # Si es calibre (número entero típico)
                elif pattern.startswith(r'cal') or 'gauge' in pattern or pattern.startswith(r'c(\d+)'):
                    try:
                        gauge_num = int(value_str)
                        if gauge_num in self.gauge_table:
                            logger.debug(f"Calibre {gauge_num} convertido a {self.gauge_table[gauge_num]}\"")
                            return self.gauge_table[gauge_num], "calibre"
                    except ValueError:
                        pass

                # Si es medida directa
                else:
                    thickness = self._parse_measurement(value_str)
                    if thickness:
                        logger.debug(f"Espesor directo: {thickness}\"")
                        return thickness, "pulgadas"

        return None, "pulgadas"

    def _extract_main_dimensions(self, description: str) -> List[float]:
        """Extrae las dimensiones principales (largo, ancho, etc.)"""
        dimensions = []

        # No convertir a minúsculas para preservar X mayúscula
        for pattern in self.dimension_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                for group in match.groups():
                    if group:
                        dim = self._parse_measurement(group)
                        if dim and dim > 0:
                            dimensions.append(dim)

                if dimensions:
                    logger.debug(f"Dimensiones encontradas: {dimensions}")
                    break

        return dimensions

    def _assign_dimensions(self, result: ExtractedDimensions, dimensions: List[float], material_type: str) -> ExtractedDimensions:
        """Asigna dimensiones según el tipo de material y contexto"""

        if not dimensions:
            return result

        material_upper = (material_type or "").upper()

        # Para tubos redondos (diámetro)
        if 'dia' in result.original_text.lower() or 'ø' in result.original_text:
            if len(dimensions) >= 2:
                result.diameter = dimensions[0]  # Primer valor = diámetro
                result.espesor = result.diameter  # Mapear diámetro a espesor para consistencia
                result.largo = dimensions[1]     # Segundo valor = longitud
            return result

        # TUBO con dimensión única (diámetro) + trailing length
        if 'TUBO' in material_upper and len(dimensions) == 1:
            result.diameter = dimensions[0]
            result.espesor = dimensions[0]  # Mapear diámetro a espesor para consistencia
            # Si hay trailing length, no sobreescribir el largo
            if not result.largo:
                logger.debug(f"TUBO dimensión única: diámetro = {dimensions[0]}\", largo no detectado")
            else:
                logger.debug(f"TUBO dimensión única: diámetro = {dimensions[0]}\", largo = {result.largo}\" (trailing)")
            return result

        # PTR con dimensión única (cuadrado)
        if 'PTR' in material_upper and len(dimensions) == 1:
            result.ancho = dimensions[0]
            # NO sobreescribir largo si ya fue detectado por trailing length (contexto español)
            if not result.largo:
                result.largo = dimensions[0]  # PTR cuadrado solo si no hay trailing length
                logger.debug(f"PTR dimensión única: {dimensions[0]}\" x {dimensions[0]}\" (cuadrado)")
            else:
                logger.debug(f"PTR dimensión única: ancho={dimensions[0]}\", largo={result.largo}\" (trailing length)")
            return result

        # PTR/HSS con gauge y longitud (3 dimensiones capturadas del nuevo patrón)
        if ('PTR' in material_upper or 'HSS' in material_upper) and len(dimensions) == 3:
            # Formato: ancho x alto x longitud (gauge ya extraído por separado)
            result.ancho = dimensions[0]   # Primera dimensión = ancho
            result.largo = dimensions[2]   # Tercera dimensión = longitud
            logger.debug(f"HSS/PTR con longitud: {dimensions[0]}\" x {dimensions[1]}\" x {dimensions[2]}\" (longitud)")
            return result

        # PTR cuadrado (espesor ya extraído, dimensiones iguales)
        if ('PTR' in material_upper or 'HSS' in material_upper) and len(dimensions) >= 2:
            if abs(dimensions[0] - dimensions[1]) < 0.1:  # Cuadrado
                result.ancho = dimensions[0]
                # NO sobreescribir largo si ya fue detectado por trailing length (contexto español)
                if not result.largo:
                    result.largo = dimensions[0]  # Cuadrado solo si no hay trailing length
                    logger.debug(f"PTR cuadrado: {dimensions[0]}\" x {dimensions[0]}\"")
                else:
                    logger.debug(f"PTR cuadrado: ancho={dimensions[0]}\", largo={result.largo}\" (trailing length preservado)")
            else:  # Rectangular
                result.ancho = min(dimensions[0], dimensions[1])  # Lado menor
                # NO sobreescribir largo si ya fue detectado por trailing length (contexto español)
                if not result.largo:
                    result.largo = max(dimensions[0], dimensions[1])  # Lado mayor solo si no hay trailing length
                    logger.debug(f"PTR rectangular: {result.ancho}\" x {result.largo}\"")
                else:
                    logger.debug(f"PTR rectangular: ancho={result.ancho}\", largo={result.largo}\" (trailing length preservado)")
            return result

        # SOLERA/FLAT BAR: espesor X ancho X largo
        if 'SOLERA' in material_upper or 'FB' in material_upper or 'FLAT BAR' in material_upper:
            if len(dimensions) >= 3:
                result.espesor = dimensions[0]  # Primera dimensión = espesor
                result.ancho = dimensions[1]    # Segunda dimensión = ancho
                result.largo = dimensions[2]    # Tercera dimensión = largo
                logger.debug(f"SOLERA 3D: E={dimensions[0]}\", A={dimensions[1]}\", L={dimensions[2]}\"")
            elif len(dimensions) == 2:
                result.espesor = dimensions[0]  # Primera dimensión = espesor
                result.ancho = dimensions[1]    # Segunda dimensión = ancho
                logger.debug(f"SOLERA 2D: E={dimensions[0]}\", A={dimensions[1]}\"")
            return result

        # REDONDO: una dimensión = diámetro
        # Check both material_type and original text for "redondo"
        if (('REDONDO' in material_upper) or ('redondo' in result.original_text.lower())) and len(dimensions) == 1:
            result.diameter = dimensions[0]
            result.espesor = dimensions[0]  # Mapear diámetro a espesor para cálculos
            logger.debug(f"REDONDO: diámetro={dimensions[0]}\"")
            return result

        # CUADRADO: una dimensión = lado (cuadrado)
        # Check both material_type and original text for "cuadrado"
        if (('CUADRADO' in material_upper) or ('cuadrado' in result.original_text.lower())) and len(dimensions) == 1:
            result.ancho = dimensions[0]   # Lado del cuadrado
            result.espesor = dimensions[0] # Para barras cuadradas, lado también va a espesor
            logger.debug(f"CUADRADO: lado={dimensions[0]}\"")
            return result

        # Materiales lineales (ángulo, canal, etc.)
        if result.dimension_type == DimensionType.LINEAR:

            # CASO ESPECIAL ANGULO: 2 dimensiones (perfil) + trailing length
            if 'ANGULO' in material_upper and len(dimensions) == 2 and result.largo:
                # Para ANGULO: primera dimensión = espesor, segunda = ancho, trailing = largo
                result.espesor = dimensions[0]  # 3/16" = espesor del perfil
                result.ancho = dimensions[1]    # 1-1/2" = ancho del perfil
                # El largo ya fue asignado por trailing length (140)
                logger.debug(f"ANGULO perfil: espesor={dimensions[0]}\", ancho={dimensions[1]}\", largo={result.largo}\"")
                return result

            if len(dimensions) == 1:
                # Solo asignar si no hay largo ya detectado por trailing length
                if not result.largo:
                    result.largo = dimensions[0]
            elif len(dimensions) == 2:
                result.ancho = dimensions[0]   # Primera = ancho/altura
                # Solo asignar largo si no fue detectado por trailing length
                if not result.largo:
                    result.largo = dimensions[1]   # Segunda = longitud
                else:
                    # Si ya hay largo detectado, la segunda dimensión es parte del perfil
                    result.ancho = dimensions[1]  # Para materiales lineales: segunda dimensión va a ancho
            elif len(dimensions) >= 3:
                result.ancho = dimensions[1]   # Segunda = ancho
                # Solo asignar largo si no fue detectado por trailing length
                if not result.largo:
                    result.largo = dimensions[2]   # Tercera = longitud
                # El espesor ya fue extraído por separado

        # Materiales de área (lámina, placa)
        elif result.dimension_type == DimensionType.AREA:
            if len(dimensions) >= 3:
                # Formato PL: espesor X ancho X largo
                # Para PLACAS con 3 dimensiones: PL .18 X 59.31 X 8.50
                result.espesor = dimensions[0]  # Primera dimensión = espesor
                result.ancho = dimensions[1]    # Segunda dimensión = ancho
                result.largo = dimensions[2]    # Tercera dimensión = largo
                logger.debug(f"PLACA 3D: E={dimensions[0]}\", A={dimensions[1]}\", L={dimensions[2]}\"")

            elif len(dimensions) >= 2:
                # Formato con solo ancho x largo (espesor ya extraído por calibre)
                result.ancho = min(dimensions[0], dimensions[1])  # Lado menor
                # CRITICAL FIX: NO sobreescribir largo si ya fue detectado por trailing length
                if not result.largo:
                    result.largo = max(dimensions[0], dimensions[1])  # Lado mayor solo si no hay trailing length
                    logger.debug(f"AREA 2D: largo={result.largo}\" (asignado desde perfil)")
                else:
                    logger.debug(f"AREA 2D: largo={result.largo}\" (preservado de trailing length), ancho={result.ancho}\" (desde perfil)")

        # Fallback: asignar en orden
        else:
            if len(dimensions) >= 1:
                result.largo = dimensions[0]
            if len(dimensions) >= 2:
                result.ancho = dimensions[1]
            if len(dimensions) >= 3 and not result.espesor:
                result.espesor = dimensions[2]

        return result

    def _process_length_keyword(self, result: ExtractedDimensions, description: str) -> ExtractedDimensions:
        """Procesa longitudes con palabra LENGTH y aplica detección de unidades"""

        # Buscar patrón LENGTH seguido de un número
        length_pattern = r'LENGTH\s+([\d\.]+)'
        match = re.search(length_pattern, description, re.IGNORECASE)

        if match:
            length_value = float(match.group(1))

            # Detectar unidad más probable
            detected_unit, detection_confidence, conversion_needed = self._detect_length_unit(description, length_value)

            # Aplicar conversión si es necesario
            if conversion_needed:
                converted_length = self._apply_unit_conversion(length_value, detected_unit)
                result.conversion_applied = True
            else:
                converted_length = length_value
                result.conversion_applied = False

            # Para materiales lineales, agregar la longitud total
            if result.dimension_type == DimensionType.LINEAR:
                # No sobrescribir el largo de la sección, crear nuevo campo o ajustar lógica
                # Por ahora, mantenemos la sección en ancho/largo y agregamos metadata
                pass

            # Guardar metadata de detección
            result.length_unit_detected = detected_unit
            result.unit_detection_confidence = detection_confidence

            logger.info(f"LENGTH procesado: {length_value} {detected_unit} -> {converted_length:.2f}\" (conf: {detection_confidence:.2f})")

        return result

    def _process_trailing_length(self, result: ExtractedDimensions, description: str) -> ExtractedDimensions:
        """Detecta números al final de la descripción como longitud total"""

        # PRIMERA PRIORIDAD: Usar el sistema de contexto español si encuentra una longitud confiable
        spanish_context = spanish_terms.get_trailing_number_context(description)
        if spanish_context['likely_length_number'] and spanish_context['confidence'] >= 0.8:
            trailing_number = spanish_context['likely_length_number']
            logger.info(f"Longitud detectada por contexto español: {trailing_number} (confianza: {spanish_context['confidence']:.1f})")

            # Solo aplicar si es número grande (probable longitud) y no hay LENGTH ya detectado
            # Umbral más bajo para materiales de área (placas pueden tener dimensiones menores)
            min_threshold = 25 if result.dimension_type == DimensionType.AREA else 50
            if trailing_number >= min_threshold and not result.length_unit_detected:
                # CRITICAL FIX: Para materiales lineales Y de área, este número es la longitud total
                if result.dimension_type in [DimensionType.LINEAR, DimensionType.AREA]:
                    # Detectar unidades y aplicar conversión
                    detected_unit, detection_confidence, conversion_needed = self._detect_length_unit(description, trailing_number)

                    if conversion_needed:
                        converted_length = self._apply_unit_conversion(trailing_number, detected_unit)
                        result.conversion_applied = True
                    else:
                        converted_length = trailing_number
                        result.conversion_applied = False

                    # Asignar la longitud detectada
                    result.largo = converted_length
                    result.length_unit_detected = detected_unit
                    result.unit_detection_confidence = detection_confidence

                    logger.info(f"Longitud asignada por contexto español: {trailing_number} {detected_unit} -> {converted_length:.2f}\" (conf: {detection_confidence:.2f})")
                    return result

        # SEGUNDA PRIORIDAD: Patrones tradicionales si el contexto español no encuentra nada confiable
        # Patrón mejorado para números grandes al final (después de material, dimensiones y códigos)
        # Ejemplo: "SOLERA 1/4" X 2" ASTM A-36 575" → 575 es la longitud
        # Ejemplo: "PTR 1-1/2" VDE ASTM A-500 307" → 307 es la longitud
        # Ejemplo: "TUBO 1-1/4" CED.30 ASTM A-36 1203 DOBLEZ" → 1203 es la longitud
        # Ejemplo: "ANGULO 3/16" x 1-1/2" ASTM A-36 140 MAQUINADO" → 140 es la longitud

        # Patrón principal: captura número después de material estándar y antes de proceso
        trailing_pattern = r'(?:ASTM|A-\d+|VDE|VERDE|AZUL|ROJO|AMARILLO|CED\.\d+)(?:\s+ASTM\s+A-\d+)?\s+(\d{2,})(?:\s+(?:MAQUINADO|DOBLEZ|CTE\s+ESPECIAL|ESPECIAL|MACHINED|BENT|WELDED|CORTE|CUT))?\s*$'

        # Patrones de respaldo para inglés/español sin ASTM
        backup_patterns = [
            # Después de especificación de cédula: "CED.30 1203 DOBLEZ"
            r'CED\.\d+\s+(\d{2,})(?:\s+(?:MAQUINADO|DOBLEZ|CTE\s+ESPECIAL|ESPECIAL|MACHINED|BENT))?\s*$',
            # Después de especificación VDE: "VDE 307"
            r'VDE\s+(\d{2,})(?:\s+(?:MAQUINADO|DOBLEZ|CTE\s+ESPECIAL|ESPECIAL))?\s*$',
            # Número grande al final con procesos españoles: "140 MAQUINADO"
            r'(\d{2,})\s+(?:MAQUINADO|DOBLEZ|CTE\s+ESPECIAL|ESPECIAL|MACHINED|BENT|WELDED|CORTE|CUT)\s*$',
            # Número grande al final sin proceso (solo si >100): "1496"
            r'[A-Z]\s+(\d{3,})\s*$'
        ]

        # Intentar patrón principal primero
        match = re.search(trailing_pattern, description, re.IGNORECASE)

        # Si no funciona el patrón principal, probar patrones de respaldo
        if not match:
            for backup_pattern in backup_patterns:
                match = re.search(backup_pattern, description, re.IGNORECASE)
                if match:
                    logger.debug(f"Trailing length encontrada con patrón de respaldo: {backup_pattern}")
                    break

        if match:
            trailing_number = float(match.group(1))

            # Solo aplicar si es número grande (probable longitud) y no hay LENGTH ya detectado
            if trailing_number >= 50 and not result.length_unit_detected:
                # Para materiales lineales, este número es la longitud total
                if result.dimension_type == DimensionType.LINEAR:
                    # Aplicar detección de unidades al número
                    detected_unit, detection_confidence, conversion_needed = self._detect_length_unit(description, trailing_number)

                    if conversion_needed:
                        converted_length = self._apply_unit_conversion(trailing_number, detected_unit)
                        result.conversion_applied = True
                    else:
                        converted_length = trailing_number
                        result.conversion_applied = False

                    # CORREGIDO: Asignar la longitud detectada al campo largo
                    result.largo = converted_length

                    # Actualizar metadata
                    result.length_unit_detected = detected_unit
                    result.unit_detection_confidence = detection_confidence

                    logger.debug(f"Longitud trailing detectada: {trailing_number} {detected_unit} -> {converted_length:.2f}\" asignada a largo (conf: {detection_confidence:.2f})")

        return result

    def _parse_measurement(self, measurement_str: str) -> Optional[float]:
        """Convierte string de medida a float (maneja fracciones)"""
        try:
            clean_str = measurement_str.strip().replace('"', '').replace("'", '')

            # Fracciones mixtas: 1-1/2
            if '-' in clean_str and '/' in clean_str:
                parts = clean_str.split('-')
                whole = float(parts[0])
                frac_parts = parts[1].split('/')
                fraction = float(frac_parts[0]) / float(frac_parts[1])
                return whole + fraction

            # Fracciones simples: 1/2
            elif '/' in clean_str:
                parts = clean_str.split('/')
                return float(parts[0]) / float(parts[1])

            # Decimales con punto inicial: .250
            elif clean_str.startswith('.'):
                return float('0' + clean_str)

            # Número normal
            else:
                return float(clean_str)

        except (ValueError, ZeroDivisionError, IndexError):
            logger.debug(f"No se pudo parsear medida: '{measurement_str}'")
            return None

    def _calculate_confidence(self, result: ExtractedDimensions, description: str) -> float:
        """Calcula confianza en la extracción"""
        confidence = 0.0

        # Base: si se encontró al menos una dimensión
        if result.largo or result.ancho or result.espesor:
            confidence = 0.5

        # Bonus por espesor/calibre encontrado
        if result.espesor:
            confidence += 0.3

        # Bonus por múltiples dimensiones
        dims_found = sum(1 for dim in [result.largo, result.ancho, result.espesor] if dim)
        confidence += dims_found * 0.1

        # Bonus por patrones específicos reconocidos
        if re.search(r'\d+\s*["\']?\s*x\s*\d+', description):
            confidence += 0.2

        # Penalización por valores muy grandes (probablemente errores)
        if any(dim and dim > 50 for dim in [result.largo, result.ancho, result.espesor]):
            confidence *= 0.7

        return min(confidence, 1.0)

    def _detect_length_unit(self, description: str, length_value: float) -> tuple[str, float, bool]:
        """
        Detecta la unidad más probable para una longitud ambigua

        Args:
            description: Descripción completa del material
            length_value: Valor numérico de la longitud

        Returns:
            tuple: (unit_detected, confidence, conversion_needed)
        """
        if not self.enable_auto_detection:
            return self.default_length_unit, 0.5, False

        desc_lower = description.lower()
        confidence = 0.0
        detected_unit = self.default_length_unit

        # NUEVA HEURÍSTICA PRIMARIA: Usar el contexto español mejorado
        spanish_context = spanish_terms.get_trailing_number_context(description)
        if spanish_context.get('unit_hint') and spanish_context.get('confidence', 0) >= 0.7:
            detected_unit = spanish_context['unit_hint']
            confidence = min(spanish_context['confidence'], 0.95)  # Cap confidence
            logger.debug(f"Unit detected by Spanish context: {detected_unit} (conf: {confidence:.2f})")

        # Heurística 1: Buscar indicadores explícitos de unidades
        elif 'mm' in desc_lower or 'milímetros' in desc_lower or 'milimetros' in desc_lower:
            detected_unit = "mm"
            confidence = 0.9
        elif 'inches' in desc_lower or 'pulgadas' in desc_lower or '"' in description:
            detected_unit = "inches"
            confidence = 0.9

        # Heurística 2: Análisis de rangos típicos mejorado
        else:
            # Si hay dimensiones imperiales en el resto del material
            imperial_indicators = bool(re.search(r'\d+["\']', description))

            if imperial_indicators:
                # Material parece imperial
                if length_value < 200:  # Valores bajos probablemente pulgadas
                    detected_unit = "inches"
                    confidence = 0.7
                elif length_value > 500:  # Valores altos probablemente mm
                    detected_unit = "mm"
                    confidence = 0.8
                else:  # Rango ambiguo
                    detected_unit = self.default_length_unit
                    confidence = 0.5
            else:
                # ENHANCED: Mejor detección para números sin indicadores
                if length_value >= 1000:  # Números muy grandes probablemente mm
                    detected_unit = "mm"
                    confidence = 0.85
                elif length_value >= 500:  # Números grandes probablemente mm
                    detected_unit = "mm"
                    confidence = 0.75
                elif length_value <= 100:  # Números pequeños probablemente pulgadas
                    detected_unit = "inches"
                    confidence = 0.65
                else:
                    # Sin indicadores claros, usar configuración por defecto
                    detected_unit = self.default_length_unit
                    confidence = 0.4

        # Heurística 3: Calibres sugieren sistema imperial
        if re.search(r'cal\.?\s*\d+|gauge\s*\d+', desc_lower):
            if detected_unit == "mm" and length_value > 200:
                # Calibre + valor alto = probablemente mm (correcto)
                confidence = min(confidence + 0.2, 0.9)
            elif detected_unit == "inches" and length_value > 100:
                # Calibre + valor muy alto = probablemente era mm
                detected_unit = "mm"
                confidence = 0.8

        # Heurística 4: ENHANCED - Detección más sofisticada para valores grandes
        if detected_unit == "inches" and length_value > 500:
            detected_unit = "mm"
            confidence = 0.8
            logger.debug(f"Large value correction: {length_value} > 500 → assumed mm")
        elif detected_unit == "mm" and length_value < 50 and not re.search(r'cal\.?\s*\d+', desc_lower):
            # Números pequeños sin calibre probablemente pulgadas
            detected_unit = "inches"
            confidence = 0.7
            logger.debug(f"Small value correction: {length_value} < 50 → assumed inches")

        conversion_needed = detected_unit != "inches"  # Sistema base es pulgadas

        logger.debug(f"Unit detection: value={length_value}, detected={detected_unit}, confidence={confidence:.2f}")

        return detected_unit, confidence, conversion_needed

    def _apply_unit_conversion(self, value: float, from_unit: str) -> float:
        """Convierte valor de la unidad detectada a pulgadas (sistema base)"""
        if from_unit == "mm":
            return value / 25.4  # mm to inches
        elif from_unit == "cm":
            return value / 2.54  # cm to inches
        elif from_unit == "m":
            return value / 0.0254  # m to inches
        else:  # "inches" or unknown
            return value

    def get_dimension_summary(self, result: ExtractedDimensions) -> str:
        """Genera resumen legible de las dimensiones"""
        parts = []

        if result.espesor:
            if result.thickness_unit == "calibre":
                # Buscar calibre original en gauge_table
                for gauge, thickness in self.gauge_table.items():
                    if abs(thickness - result.espesor) < 0.001:
                        parts.append(f"Cal. {gauge}")
                        break
                else:
                    parts.append(f"Esp. {result.espesor:.3f}\"")
            else:
                parts.append(f"Esp. {result.espesor:.3f}\"")

        if result.ancho:
            parts.append(f"Ancho {result.ancho:.3f}\"")

        if result.largo:
            parts.append(f"Largo {result.largo:.3f}\"")

        if result.diameter:
            parts.append(f"Ø {result.diameter:.3f}\"")

        return " × ".join(parts) if parts else "Sin dimensiones"

    def _process_multi_unit_specs(self, result: ExtractedDimensions, description: str, material_type: str) -> ExtractedDimensions:
        """
        Procesa especificaciones multi-unidad y detecta calibre/cédula
        Convierte dimensiones principales a mm y detecta especificaciones
        """
        # Conversion factor
        INCH_TO_MM = 25.4

        # Convert main dimensions to mm if they exist
        if result.largo:
            result.largo_mm = result.largo * INCH_TO_MM
        if result.ancho:
            result.ancho_mm = result.ancho * INCH_TO_MM
        if result.espesor:
            result.espesor_mm = result.espesor * INCH_TO_MM

        # Detect gauge specifications
        gauge_patterns = [
            r'cal\.?\s*(\d+)',
            r'calibre\s+(\d+)',
            r'gauge\s+(\d+)',
            r'ga\.?\s*(\d+)'
        ]

        for pattern in gauge_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                result.gauge_number = int(match.group(1))
                result.thickness_specification = match.group(0)
                break

        # Detect schedule specifications
        schedule_patterns = [
            r'c[eé]dula\s+(\d+)',
            r'schedule\s+(\d+)',
            r'sch\.?\s*(\d+)',
            r'ced\.?\s*(\d+)'
        ]

        for pattern in schedule_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                result.schedule_number = int(match.group(1))
                result.thickness_specification = match.group(0)
                break

        # If no explicit gauge/schedule found but we have thickness, try to detect
        if not result.gauge_number and not result.schedule_number and result.espesor:
            # Try to find matching gauge for sheet materials
            if material_type and any(sheet_type in material_type.upper()
                                   for sheet_type in ["LAMINA", "PLACA", "SHEET"]):
                for gauge, thickness in self.gauge_table.items():
                    if abs(thickness - result.espesor) <= 0.005:  # 5 thousandths tolerance
                        result.gauge_number = gauge
                        result.thickness_specification = f"Cal.{gauge}"
                        break

            # Try to find matching schedule for tube materials
            elif material_type and any(tube_type in material_type.upper()
                                     for tube_type in ["TUBO", "TUBE", "PIPE"]):
                for schedule, thickness in self.schedule_table.items():
                    if abs(thickness - result.espesor) <= 0.005:  # 5 thousandths tolerance
                        result.schedule_number = schedule
                        result.thickness_specification = f"Cédula {schedule}"
                        break

        logger.debug(f"Multi-unit specs: gauge={result.gauge_number}, schedule={result.schedule_number}, spec='{result.thickness_specification}'")

        return result