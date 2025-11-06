"""
Validacion Completa de Todas las Correcciones
Basado en materiales reales del PDF 22-4779
"""
import sys
import os

# Configurar encoding UTF-8 para Windows
if os.name == 'nt':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

sys.path.insert(0, r'C:\Users\SDS\engineering-plans-analyzer')

from src.extractors.dimension_extractor import DimensionExtractor
from src.classifiers.material_classifier import MaterialClassifier

# Inicializar componentes
extractor = DimensionExtractor()
classifier = MaterialClassifier()

# Casos de prueba del PDF real
test_cases = [
    # ERROR #1: PLACAS con 3 dimensiones
    {
        "name": "PLACA 3D - A16",
        "desc": "PL .18 X 59.31 X 8.50 - H.R.S.",
        "expected": {"L": 8.50, "A": 59.31, "E": 0.18},
        "type": "PLACA"
    },
    {
        "name": "PLACA 3D - A01",
        "desc": "PL .250 X 9.20 X 16.88 LG. - H.R.S.",
        "expected": {"L": 16.88, "A": 9.20, "E": 0.25},
        "type": "PLACA"
    },
    {
        "name": "PLACA 3D - A17",
        "desc": "PL .18 X 85.00 X 30.00 - H.R.S.",
        "expected": {"L": 30.0, "A": 85.0, "E": 0.18},
        "type": "PLACA"
    },

    # ERROR #2: HSS con longitud
    {
        "name": "HSS con gauge - A02",
        "desc": "HSS 2.00 X 2.00 X 11GA (.120) X 84.75 -STL. TUBING",
        "expected": {"L": 84.75, "A": 2.0, "E": 0.120},
        "type": "PTR"
    },
    {
        "name": "HSS con gauge - A09",
        "desc": "HSS 1.50 X 1.50 X 11GA (.120) X 3.00 -STL. TUBING",
        "expected": {"L": 3.0, "A": 1.5, "E": 0.120},
        "type": "PTR"
    },
    {
        "name": "HSS con gauge - A20",
        "desc": "HSS 2.00 X 2.00 X 9GA (.153) X 20.38 -STL. TUBING",
        "expected": {"L": 20.38, "A": 2.0, "E": 0.153},
        "type": "PTR"
    },

    # ERROR #3: Round Bar
    {
        "name": "Round Bar - B01",
        "desc": ".50 DIA. x 2.50 LG. - ROUND BAR",
        "expected": {"L": 2.5, "E": 0.5},
        "type": "SOLERA"
    },

    # ERROR #4: Flat Bar
    {
        "name": "Flat Bar - A30",
        "desc": "FB .50 X 1.00 X 6.00 LG. - FLAT BAR",
        "expected": {"L": 6.0, "A": 1.0, "E": 0.5},
        "type": "SOLERA"
    },
    {
        "name": "Flat Bar - A05",
        "desc": "FB .25 X 2.00 X 62.89 - FLAT BAR",
        "expected": {"L": 62.89, "A": 2.0, "E": 0.25},
        "type": "SOLERA"
    },
    {
        "name": "Flat Bar - A15",
        "desc": "FB .25 X 2.00 X 87.33 - FLAT BAR",
        "expected": {"L": 87.33, "A": 2.0, "E": 0.25},
        "type": "SOLERA"
    },

    # ERROR #5: Tubo con Schedule
    {
        "name": "Tubo Schedule - B05",
        "desc": "TUB .50 DIA. SCH 80 X 2.00 LG. - BLACK PIPE SEAMLESS",
        "expected": {"L": 2.0, "E": 0.179},
        "type": "TUBO"
    },

    # Casos adicionales del PDF
    {
        "name": "PLACA 3D - A14",
        "desc": "PL .19 X 2.38 X 2.38 LG. - H.R.S.",
        "expected": {"L": 2.38, "A": 2.38, "E": 0.19},
        "type": "PLACA"
    },
    {
        "name": "PLACA 3D - A21",
        "desc": "PL .25 X 9.81 X 2.13 - H.R.S.",
        "expected": {"L": 2.13, "A": 9.81, "E": 0.25},
        "type": "PLACA"
    },
]

print("=" * 80)
print("VALIDACIÓN COMPLETA DE CORRECCIONES")
print("Engineering Plans Analyzer - Dimension Extractor")
print("=" * 80)
print()

passed = 0
failed = 0
errors = []

for test in test_cases:
    name = test["name"]
    desc = test["desc"]
    expected = test["expected"]
    material_type = test["type"]

    print(f"✓ {name}")
    print(f"  Descripción: {desc[:70]}...")

    # Extraer dimensiones
    result = extractor.extract_dimensions(desc, material_type)

    # Validar resultados
    test_passed = True
    issues = []

    if "L" in expected:
        if result.largo is None:
            test_passed = False
            issues.append(f"Largo: esperado {expected['L']}, obtenido None")
        elif abs(result.largo - expected["L"]) > 0.01:
            test_passed = False
            issues.append(f"Largo: esperado {expected['L']}, obtenido {result.largo}")

    if "A" in expected:
        if result.ancho is None:
            test_passed = False
            issues.append(f"Ancho: esperado {expected['A']}, obtenido None")
        elif abs(result.ancho - expected["A"]) > 0.01:
            test_passed = False
            issues.append(f"Ancho: esperado {expected['A']}, obtenido {result.ancho}")

    if "E" in expected:
        if result.espesor is None:
            test_passed = False
            issues.append(f"Espesor: esperado {expected['E']}, obtenido None")
        elif abs(result.espesor - expected["E"]) > 0.01:
            test_passed = False
            issues.append(f"Espesor: esperado {expected['E']}, obtenido {result.espesor}")

    if test_passed:
        print(f"  ✅ PASS - L={result.largo}\", A={result.ancho}\", E={result.espesor}\"")
        passed += 1
    else:
        print(f"  ❌ FAIL")
        for issue in issues:
            print(f"     {issue}")
        failed += 1
        errors.append({
            "name": name,
            "desc": desc,
            "issues": issues,
            "got": {"L": result.largo, "A": result.ancho, "E": result.espesor}
        })

    print()

print("=" * 80)
print(f"RESUMEN: {passed} PASSED, {failed} FAILED de {len(test_cases)} tests")
print("=" * 80)

if errors:
    print("\n❌ ERRORES DETALLADOS:")
    for error in errors:
        print(f"\n{error['name']}: {error['desc'][:60]}...")
        for issue in error['issues']:
            print(f"  - {issue}")
        print(f"  Obtenido: L={error['got']['L']}, A={error['got']['A']}, E={error['got']['E']}")
else:
    print("\n✅ ¡TODAS LAS CORRECCIONES FUNCIONANDO CORRECTAMENTE!")
    print("\nCorrecciones validadas:")
    print("  ✓ ERROR #1: PLACAS con 3 dimensiones")
    print("  ✓ ERROR #2: HSS longitud perdida")
    print("  ✓ ERROR #3: Round Bar sin dimensiones")
    print("  ✓ ERROR #4: Flat Bar espesor perdido")
    print("  ✓ ERROR #5: Schedule convertido correctamente")
    print("  ✓ ERROR #6: Gauge HSS convertido")

print()
sys.exit(0 if failed == 0 else 1)
