"""
Extraction Validator - Validación y corrección de resultados de extracción
Detecta y corrige errores comunes en la extracción de materiales
"""
import re
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from .spanish_terms import spanish_terms
from .logger import get_logger

logger = get_logger(__name__)


@dataclass
class ValidationResult:
    """Resultado de validación con correcciones aplicadas"""
    is_valid: bool
    corrections_applied: List[str]
    confidence_adjustment: float
    suggested_fixes: List[str]


class ExtractionValidator:
    """Validador para resultados de extracción de materiales"""

    def __init__(self):
        # Patrones de errores comunes
        self.common_errors = {
            # ANGULO: confundir dimensiones de perfil con longitud
            'angulo_profile_length': {
                'pattern': r'ANGULO.*?(\d+(?:\.\d+)?)["\s]*\s*$',
                'description': 'ANGULO usando dimensión de perfil como longitud'
            },

            # TUBO: longitud faltante o cero
            'tubo_missing_length': {
                'pattern': r'TUBO.*CED\.\d+.*(?:ASTM.*)?(?:DOBLEZ|MAQUINADO)?\s*$',
                'description': 'TUBO sin longitud específica'
            },

            # Números muy pequeños como longitud (probable error)
            'small_length_error': {
                'pattern': r'(\d+(?:\.\d+)?)\s*$',
                'description': 'Número muy pequeño como longitud'
            }
        }

        # Rangos esperados para validación (en pulgadas para consistencia)
        self.expected_ranges = {
            'length': (2.0, 400.0),    # 2" a 400" (50mm a 10m)
            'width': (0.04, 80.0),     # 0.04" a 80" (1mm a 2m)
            'thickness': (0.004, 4.0), # 0.004" a 4" (0.1mm a 100mm)
            'diameter': (0.25, 20.0)   # 0.25" a 20" (6mm a 500mm)
        }

    def validate_extraction_result(self, description: str, extracted_dimensions: Dict) -> ValidationResult:
        """
        Valida un resultado de extracción individual

        Args:
            description: Descripción original del material
            extracted_dimensions: Dimensiones extraídas (largo, ancho, espesor)

        Returns:
            ValidationResult con validación y correcciones
        """
        corrections = []
        suggestions = []
        confidence_adjustment = 0.0

        # Detectar tipo de material
        material_type = self._detect_material_type(description)

        # Validaciones específicas por tipo de material
        if 'ANGULO' in description.upper():
            result = self._validate_angulo(description, extracted_dimensions)
            corrections.extend(result['corrections'])
            suggestions.extend(result['suggestions'])
            confidence_adjustment += result['confidence_adjustment']

        elif 'TUBO' in description.upper():
            result = self._validate_tubo(description, extracted_dimensions)
            corrections.extend(result['corrections'])
            suggestions.extend(result['suggestions'])
            confidence_adjustment += result['confidence_adjustment']

        # Validaciones generales
        general_result = self._validate_dimensions_ranges(extracted_dimensions)
        corrections.extend(general_result['corrections'])
        suggestions.extend(general_result['suggestions'])
        confidence_adjustment += general_result['confidence_adjustment']

        # Validación de coherencia
        coherence_result = self._validate_dimension_coherence(description, extracted_dimensions)
        corrections.extend(coherence_result['corrections'])
        suggestions.extend(coherence_result['suggestions'])
        confidence_adjustment += coherence_result['confidence_adjustment']

        # NUEVA: Validación de conversión de unidades usando contexto español
        unit_result = self._validate_unit_conversion(description, extracted_dimensions)
        corrections.extend(unit_result['corrections'])
        suggestions.extend(unit_result['suggestions'])
        confidence_adjustment += unit_result['confidence_adjustment']

        is_valid = len(suggestions) == 0

        return ValidationResult(
            is_valid=is_valid,
            corrections_applied=corrections,
            confidence_adjustment=confidence_adjustment,
            suggested_fixes=suggestions
        )

    def _validate_angulo(self, description: str, dimensions: Dict) -> Dict:
        """Validación específica para ANGULO"""
        corrections = []
        suggestions = []
        confidence_adjustment = 0.0

        largo = dimensions.get('largo', 0)
        ancho = dimensions.get('ancho', 0)
        espesor = dimensions.get('espesor', 0)

        # Error común: usar 1.5 (ancho perfil) como longitud en lugar de 140 (longitud material)
        if largo and largo < 10:  # Muy pequeño para ser longitud de material
            # Buscar número grande en descripción que podría ser la longitud real
            large_numbers = re.findall(r'\b(\d{2,})\b', description)
            potential_lengths = [float(n) for n in large_numbers if float(n) >= 50]

            if potential_lengths:
                suggested_length = max(potential_lengths)  # Usar el número más grande
                suggestions.append(f"ANGULO largo sospechoso ({largo}), considerar {suggested_length} de la descripción")
                confidence_adjustment -= 0.3
            else:
                suggestions.append(f"ANGULO largo muy pequeño ({largo}), verificar extracción")
                confidence_adjustment -= 0.2

        # Verificar que espesor y ancho sean razonables para perfil
        if espesor and (espesor < 0.1 or espesor > 2):
            suggestions.append(f"ANGULO espesor inusual ({espesor})")
            confidence_adjustment -= 0.1

        if ancho and (ancho < 0.5 or ancho > 10):
            suggestions.append(f"ANGULO ancho inusual ({ancho})")
            confidence_adjustment -= 0.1

        return {
            'corrections': corrections,
            'suggestions': suggestions,
            'confidence_adjustment': confidence_adjustment
        }

    def _validate_tubo(self, description: str, dimensions: Dict) -> Dict:
        """Validación específica para TUBO"""
        corrections = []
        suggestions = []
        confidence_adjustment = 0.0

        largo = dimensions.get('largo', 0)
        espesor = dimensions.get('espesor', 0)  # Para TUBO, espesor = diámetro

        # Error común: longitud faltante o cero
        if not largo or largo == 0:
            # Buscar números grandes que podrían ser longitud
            large_numbers = re.findall(r'\b(\d{3,})\b', description)
            if large_numbers:
                suggested_length = max(float(n) for n in large_numbers)
                suggestions.append(f"TUBO sin longitud, considerar {suggested_length} de la descripción")
                confidence_adjustment -= 0.4
            else:
                suggestions.append("TUBO sin longitud detectada")
                confidence_adjustment -= 0.3

        # Verificar diámetro razonable
        if espesor and (espesor < 0.5 or espesor > 20):
            suggestions.append(f"TUBO diámetro inusual ({espesor})")
            confidence_adjustment -= 0.1

        return {
            'corrections': corrections,
            'suggestions': suggestions,
            'confidence_adjustment': confidence_adjustment
        }

    def _validate_dimensions_ranges(self, dimensions: Dict) -> Dict:
        """Validación de rangos de dimensiones"""
        corrections = []
        suggestions = []
        confidence_adjustment = 0.0

        for dim_name, value in dimensions.items():
            if value and value > 0:
                # Determinar rango esperado
                if dim_name == 'largo':
                    expected_range = self.expected_ranges['length']
                elif dim_name == 'ancho':
                    expected_range = self.expected_ranges['width']
                elif dim_name == 'espesor':
                    expected_range = self.expected_ranges['thickness']
                else:
                    continue

                # Verificar si está en rango
                min_val, max_val = expected_range
                if value < min_val:
                    suggestions.append(f"{dim_name} muy pequeño ({value}), rango esperado: {min_val}-{max_val}")
                    confidence_adjustment -= 0.2
                elif value > max_val:
                    suggestions.append(f"{dim_name} muy grande ({value}), rango esperado: {min_val}-{max_val}")
                    confidence_adjustment -= 0.2

        return {
            'corrections': corrections,
            'suggestions': suggestions,
            'confidence_adjustment': confidence_adjustment
        }

    def _validate_dimension_coherence(self, description: str, dimensions: Dict) -> Dict:
        """Validación de coherencia entre dimensiones"""
        corrections = []
        suggestions = []
        confidence_adjustment = 0.0

        largo = dimensions.get('largo', 0)
        ancho = dimensions.get('ancho', 0)
        espesor = dimensions.get('espesor', 0)

        # Para materiales lineales, largo debería ser mayor que ancho
        if largo and ancho and largo < ancho:
            suggestions.append(f"Dimensiones posiblemente intercambiadas: largo({largo}) < ancho({ancho})")
            confidence_adjustment -= 0.2

        # Para materiales de área, verificar proporciones razonables
        if largo and ancho:
            ratio = max(largo, ancho) / min(largo, ancho)
            if ratio > 100:  # Proporción muy extrema
                suggestions.append(f"Proporción inusual: {largo} x {ancho} (ratio: {ratio:.1f})")
                confidence_adjustment -= 0.1

        return {
            'corrections': corrections,
            'suggestions': suggestions,
            'confidence_adjustment': confidence_adjustment
        }

    def _validate_unit_conversion(self, description: str, dimensions: Dict) -> Dict:
        """Validación de conversión de unidades usando contexto español"""
        corrections = []
        suggestions = []
        confidence_adjustment = 0.0

        largo = dimensions.get('largo', 0)

        # Usar el contexto español para obtener información de la probable unidad original
        spanish_context = spanish_terms.get_trailing_number_context(description)

        if spanish_context.get('likely_length_number') and largo:
            original_number = spanish_context['likely_length_number']
            unit_hint = spanish_context.get('unit_hint', 'unknown')

            # Calcular ratio de conversión aplicada
            conversion_ratio = largo / original_number

            # Detectar conversiones problemáticas
            if unit_hint == 'mm':
                # Si era mm, debería haberse dividido por 25.4
                expected_ratio = 1 / 25.4  # ~0.0394
                if abs(conversion_ratio - expected_ratio) > 0.01:
                    # Conversión incorrecta detectada
                    expected_length = original_number / 25.4
                    suggestions.append(f"Conversión mm->in sospechosa: {original_number}mm -> {largo:.3f}\" (esperado: {expected_length:.3f}\")")
                    confidence_adjustment -= 0.3

            elif unit_hint == 'inches':
                # Si era pulgadas, no debería haberse convertido
                expected_ratio = 1.0
                if abs(conversion_ratio - expected_ratio) > 0.1:
                    suggestions.append(f"Conversión innecesaria detectada: {original_number}\" -> {largo:.3f}\" (debería ser ~{original_number}\")")
                    confidence_adjustment -= 0.2

            # Detectar números que fueron mal interpretados como mm cuando eran pulgadas
            if largo > 40 and original_number > 1000:  # Longitud muy grande en pulgadas, número muy grande original
                suggestions.append(f"Posible error: {original_number} interpretado como mm pero podría ser número de posición/código")
                confidence_adjustment -= 0.2

        # Validación adicional: detectar longitudes que parecen no convertidas de mm
        if largo > 100:  # Más de 100 pulgadas es sospechoso para materiales comunes
            suggestions.append(f"Longitud muy grande ({largo:.1f}\"): posiblemente mm sin convertir")
            confidence_adjustment -= 0.4

        return {
            'corrections': corrections,
            'suggestions': suggestions,
            'confidence_adjustment': confidence_adjustment
        }

    def _detect_material_type(self, description: str) -> str:
        """Detecta el tipo de material de la descripción"""
        desc_upper = description.upper()

        material_patterns = {
            'PTR': r'\bPTR\b',
            'ANGULO': r'\bANGULO\b',
            'TUBO': r'\bTUBO\b',
            'LAMINA': r'\bLAMINA\b',
            'PLACA': r'\bPLACA\b',
            'SOLERA': r'\bSOLERA\b'
        }

        for material_type, pattern in material_patterns.items():
            if re.search(pattern, desc_upper):
                return material_type

        return 'UNKNOWN'

    def validate_extraction_batch(self, extraction_results: List[Dict]) -> Dict:
        """
        Valida un lote completo de resultados de extracción

        Args:
            extraction_results: Lista de diccionarios con id, description, y dimensiones

        Returns:
            Resumen de validación del lote
        """
        total_items = len(extraction_results)
        valid_items = 0
        total_corrections = []
        critical_issues = []

        for item in extraction_results:
            description = item.get('description', '')
            dimensions = {
                'largo': item.get('largo', 0),
                'ancho': item.get('ancho', 0),
                'espesor': item.get('espesor', 0)
            }

            validation = self.validate_extraction_result(description, dimensions)

            if validation.is_valid:
                valid_items += 1
            else:
                total_corrections.extend(validation.corrections_applied)

                # Identificar problemas críticos
                for suggestion in validation.suggested_fixes:
                    if 'largo muy pequeño' in suggestion or 'sin longitud' in suggestion:
                        critical_issues.append({
                            'id': item.get('id', 'unknown'),
                            'description': description,
                            'issue': suggestion
                        })

        return {
            'total_items': total_items,
            'valid_items': valid_items,
            'validation_rate': valid_items / total_items if total_items > 0 else 0,
            'total_corrections': len(total_corrections),
            'critical_issues': critical_issues,
            'corrections_applied': total_corrections
        }


# Instancia global
extraction_validator = ExtractionValidator()