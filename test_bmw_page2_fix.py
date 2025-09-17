#!/usr/bin/env python3
"""
Test específico para la página 2 del BMW FRONT SPLITTER
Verifica que la extracción de IA sea consistente
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.ai_extractors.deepseek_extractor import DeepSeekExtractor
import fitz

def test_bmw_page2_extraction():
    """Test específico para página 2 del BMW FRONT SPLITTER"""

    pdf_path = r"C:\Users\SDS\Downloads\BMW - FRONT SPLINTTER - (REV.2).pdf"

    if not os.path.exists(pdf_path):
        print(f"ERROR: No se encontró el archivo {pdf_path}")
        return False

    print("* Probando extraccion de pagina 2 del BMW FRONT SPLITTER...")

    # Extraer texto de página 2
    doc = fitz.open(pdf_path)
    if len(doc) < 2:
        print("ERROR: El PDF debe tener al menos 2 páginas")
        return False

    page2 = doc[1]  # Página 2 (0-indexed)
    page2_text = page2.get_text()
    doc.close()

    print(f"* Pagina 2 tiene {len(page2_text)} caracteres")
    print(f"* Contenido detectado: {'PTR Cuad.' in page2_text and 'ITEM#' in page2_text}")

    # Probar extracción 3 veces para verificar consistencia
    extractor = DeepSeekExtractor()

    results = []
    for i in range(3):
        print(f"\n* Prueba {i+1}/3...")

        try:
            materials, cost = extractor._extract_materials_from_page(page2_text, 2)
            material_count = len(materials)
            results.append(material_count)

            print(f"   * Extraidos: {material_count} materiales (costo: ${cost:.4f})")

            if material_count > 0:
                print(f"   * Primeros 3 materiales:")
                for j, mat in enumerate(materials[:3]):
                    print(f"      {j+1}. ID: {mat.id}, Desc: {mat.description}, Cant: {mat.quantity}")
            else:
                print("   * No se extrajeron materiales")

        except Exception as e:
            print(f"   * Error: {str(e)}")
            results.append(0)

    # Evaluar consistencia
    print(f"\n* Resultados: {results}")

    if all(r > 0 for r in results):
        print("* EXITO: Todas las pruebas extrajeron materiales")
        consistency = len(set(results)) == 1
        print(f"* Consistencia: {'Perfecta' if consistency else 'Variable'}")
        return True
    elif any(r > 0 for r in results):
        print("* PARCIAL: Algunas pruebas extrajeron materiales, otras no")
        print("* La inconsistencia persiste - necesita mas ajustes")
        return False
    else:
        print("* FALLO: Ninguna prueba extrajo materiales")
        print("* El prompt o la logica necesita revision")
        return False

if __name__ == "__main__":
    success = test_bmw_page2_extraction()
    exit(0 if success else 1)