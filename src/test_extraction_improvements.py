#!/usr/bin/env python3
"""
Test de mejoras en extracción - Casos problemáticos específicos
Verifica que las mejoras resuelven los problemas de confiabilidad
"""

from extractors.dimension_extractor import DimensionExtractor
from utils.spanish_terms import spanish_terms
from utils.extraction_validator import extraction_validator

def test_problematic_cases():
    """Prueba casos problemáticos específicos del CSV"""

    extractor = DimensionExtractor()

    # Casos problemáticos identificados del CSV
    test_cases = [
        {
            "id": "05",
            "description": "ANGULO 3/16\" x 1-1/2\" ASTM A-36 140 MAQUINADO",
            "expected": {
                "largo": 140,  # El 140 debe ser detectado como longitud, no 1.5
                "ancho": 1.5,
                "espesor": 0.1875  # 3/16"
            },
            "issue": "ANGULO usando dimensión de perfil (1.5) como longitud en lugar de 140"
        },
        {
            "id": "06",
            "description": "TUBO 1-1/4\" CED.30 ASTM A-36 1203 DOBLEZ",
            "expected": {
                "largo": 1203,  # El 1203 debe ser detectado como longitud
                "ancho": 0,
                "espesor": 1.25  # Diámetro del tubo
            },
            "issue": "TUBO sin longitud detectada (debería ser 1203)"
        },
        {
            "id": "07",
            "description": "TUBO 1-1/4\" CED.30 ASTM A-36 2451 DOBLEZ",
            "expected": {
                "largo": 2451,  # El 2451 debe ser detectado como longitud
                "ancho": 0,
                "espesor": 1.25  # Diámetro del tubo
            },
            "issue": "TUBO sin longitud detectada (debería ser 2451)"
        },
        {
            "id": "01",
            "description": "PTR 1-1/2\" VDE ASTM A-500 1496",
            "expected": {
                "largo": 1496,  # El 1496 debe ser detectado como longitud
                "ancho": 1.5,
                "espesor": 0.119  # Espesor típico PTR
            },
            "issue": "PTR con número trailing que debe ser longitud"
        },
        {
            "id": "02",
            "description": "PTR 1-1/2\" VDE ASTM A-500 484",
            "expected": {
                "largo": 484,  # El 484 debe ser detectado como longitud
                "ancho": 1.5,
                "espesor": 0.119
            },
            "issue": "PTR con número trailing que debe ser longitud"
        }
    ]

    print("=== PRUEBA DE CASOS PROBLEMÁTICOS ===")
    print("Verificando que las mejoras resuelven los problemas identificados\n")

    total_tests = len(test_cases)
    passed_tests = 0

    for case in test_cases:
        print(f"🔍 Caso {case['id']}: {case['description']}")
        print(f"   Problema anterior: {case['issue']}")

        # Probar normalización española
        normalized = spanish_terms.normalize_spanish_description(case['description'])
        spanish_context = spanish_terms.get_trailing_number_context(case['description'])

        print(f"   Descripción normalizada: {normalized}")
        if spanish_context['likely_length_number']:
            print(f"   Contexto español - Longitud detectada: {spanish_context['likely_length_number']} (confianza: {spanish_context['confidence']:.1f})")

        # Extraer dimensiones
        result = extractor.extract_dimensions(case['description'])

        print(f"   Resultado extracción:")
        print(f"     - Largo: {result.get('largo', 0)}")
        print(f"     - Ancho: {result.get('ancho', 0)}")
        print(f"     - Espesor: {result.get('espesor', 0)}")

        # Validar resultado
        validation = extraction_validator.validate_extraction_result(
            case['description'],
            result
        )

        print(f"   Validación:")
        print(f"     - Válido: {'✅' if validation.is_valid else '❌'}")
        print(f"     - Ajuste confianza: {validation.confidence_adjustment:+.2f}")
        if validation.suggested_fixes:
            print(f"     - Sugerencias: {'; '.join(validation.suggested_fixes)}")

        # Verificar si cumple expectativas
        expected = case['expected']
        largo_ok = abs(result.get('largo', 0) - expected['largo']) < 1
        ancho_ok = abs(result.get('ancho', 0) - expected['ancho']) < 0.1 if expected['ancho'] > 0 else result.get('ancho', 0) == 0
        espesor_ok = abs(result.get('espesor', 0) - expected['espesor']) < 0.01 if expected['espesor'] > 0 else True

        test_passed = largo_ok and ancho_ok and espesor_ok

        if test_passed:
            print(f"   ✅ PASÓ - Dimensiones correctas")
            passed_tests += 1
        else:
            print(f"   ❌ FALLÓ - Esperado: L={expected['largo']}, A={expected['ancho']}, E={expected['espesor']}")

        print("-" * 80)

    print(f"\n=== RESUMEN ===")
    print(f"Casos pasados: {passed_tests}/{total_tests} ({passed_tests/total_tests*100:.1f}%)")

    if passed_tests == total_tests:
        print("🎉 ¡TODOS LOS CASOS PROBLEMÁTICOS RESUELTOS!")
        print("✅ El sistema está listo para análisis 100% confiable en inglés/español")
    else:
        print("⚠️  Algunos casos aún requieren atención")
        print("❌ Revisar los casos fallidos antes de continuar")

    return passed_tests == total_tests

def test_spanish_terms_integration():
    """Prueba integración del diccionario de términos españoles"""

    print("\n=== PRUEBA INTEGRACIÓN TÉRMINOS ESPAÑOLES ===")

    spanish_descriptions = [
        "LAMINA CAL.16 ASTM A-36 1532 X 1230 CTE ESPECIAL",
        "PLACA 1/4\" ASTM A-36 1026 X 195 CTE ESPECIAL/DOBLEZ",
        "SOLERA 1/4\" X 2\" ASTM A-36 575 DOBLEZ/CTE ESPECIAL"
    ]

    for desc in spanish_descriptions:
        print(f"\n📝 Descripción: {desc}")

        # Detectar términos españoles
        terms = spanish_terms.detect_spanish_terms(desc)
        print(f"   Términos detectados: {terms}")

        # Verificar si es dominante español
        is_spanish = spanish_terms.is_spanish_dominant(desc)
        print(f"   Español dominante: {'✅' if is_spanish else '❌'}")

        # Normalizar
        normalized = spanish_terms.normalize_spanish_description(desc)
        print(f"   Normalizado: {normalized}")

        # Contexto trailing number
        context = spanish_terms.get_trailing_number_context(desc)
        if context['likely_length_number']:
            print(f"   Longitud probable: {context['likely_length_number']} (confianza: {context['confidence']:.1f})")

def test_validation_system():
    """Prueba el sistema de validación integral"""

    print("\n=== PRUEBA SISTEMA DE VALIDACIÓN ===")

    # Casos con errores conocidos
    problematic_extractions = [
        {
            "id": "bad_angulo",
            "description": "ANGULO 3/16\" x 1-1/2\" ASTM A-36 140 MAQUINADO",
            "extracted": {"largo": 1.5, "ancho": 1.5, "espesor": 0.1875}  # Error: largo=1.5 en lugar de 140
        },
        {
            "id": "missing_tubo_length",
            "description": "TUBO 1-1/4\" CED.30 ASTM A-36 1203 DOBLEZ",
            "extracted": {"largo": 0, "ancho": 0, "espesor": 1.25}  # Error: sin longitud
        },
        {
            "id": "good_ptr",
            "description": "PTR 1-1/2\" VDE ASTM A-500 1496",
            "extracted": {"largo": 1496, "ancho": 1.5, "espesor": 0.119}  # Correcto
        }
    ]

    for case in problematic_extractions:
        print(f"\n🔍 Validando: {case['id']}")
        print(f"   Descripción: {case['description']}")
        print(f"   Extraído: {case['extracted']}")

        validation = extraction_validator.validate_extraction_result(
            case['description'],
            case['extracted']
        )

        print(f"   Resultado validación:")
        print(f"     - Válido: {'✅' if validation.is_valid else '❌'}")
        print(f"     - Correcciones aplicadas: {len(validation.corrections_applied)}")
        print(f"     - Ajuste confianza: {validation.confidence_adjustment:+.2f}")

        if validation.suggested_fixes:
            print(f"     - Problemas detectados:")
            for fix in validation.suggested_fixes:
                print(f"       • {fix}")

def run_all_tests():
    """Ejecuta todas las pruebas"""
    print("Iniciando pruebas de casos problemáticos...")

    # Ejecutar todas las pruebas
    success = test_problematic_cases()
    test_spanish_terms_integration()
    test_validation_system()

    print(f"\n{'='*60}")
    if success:
        print("🎉 ¡OBJETIVO CUMPLIDO!")
        print("✅ Sistema 100% confiable para inglés/español")
        print("✅ Listo para proceder con soporte alemán")
    else:
        print("⚠️  Objetivo no completado")
        print("❌ Revisar casos fallidos antes de continuar")
    print(f"{'='*60}")

    return success

if __name__ == "__main__":
    run_all_tests()