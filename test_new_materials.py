#!/usr/bin/env python3
"""
Test script to validate new industrial material parsing
Tests the materials found in the problematic PDF
"""

from src.parsers.material_parser import MaterialParser

def test_new_materials():
    """Test parsing of industrial materials from the PDF"""
    
    parser = MaterialParser()
    
    # Test materials from the problematic PDF
    test_materials = [
        "EVA FOAM COLOR NEGRO DE 184 mm x 73 mm x 923 mm",
        "LONA INDUSTRIAL COLOR BLANCO PARA REFUERZO x 880 mm",
        "VELCRO WITH ADHESIVE LOOP 2\"x 1117 mm", 
        "STACKING CAP 1738-B_NH LIVONIA",
        "Textil para componentes clase A",
        "PLASTICO DE EPDM DE 1/8\" x 4\" x 1089 mm",
        "REFUERZO CON COSTURA",
        "AGARRADERA",
        "PUNTABROCA 1/4\"",
        "CANAL FORMADO CAL.10",
        "LAMINA CAL.10 x 220 mm x 338.7 mm",
        "TUBO 1/2\" CED.30 x 1112 mm",
        "SOLERA 3/16\" x 2.5\" x 1041 mm"
    ]
    
    print("Testing new industrial material parsing...")
    print("=" * 60)
    
    for i, material_text in enumerate(test_materials, 1):
        print(f"\n{i}. Testing: {material_text}")
        print("-" * 50)
        
        try:
            result = parser.parse_material_entry(material_text, quantity=1)
            
            if result:
                print(f"[OK] Material Type: {result.normalized_type}")
                print(f"     Dimensions: {result.dimensions}")
                print(f"     Measurement Type: {result.measurement_type}")
                print(f"     Confidence: {result.confidence:.2f}")
                print(f"     Material Key: {result.material_key}")
            else:
                print("[FAIL] Failed to parse material")
                
        except Exception as e:
            print(f"[ERROR] {str(e)}")
    
    print(f"\n{'=' * 60}")
    print("Test completed!")

if __name__ == "__main__":
    test_new_materials()