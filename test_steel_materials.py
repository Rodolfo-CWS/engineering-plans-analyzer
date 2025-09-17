#!/usr/bin/env python3
"""
Test script to validate traditional steel material parsing
Tests materials that should extract dimensions properly
"""

from src.parsers.material_parser import MaterialParser

def test_traditional_steel_materials():
    """Test parsing of traditional steel materials"""
    
    parser = MaterialParser()
    
    # Test traditional steel materials that should work
    test_materials = [
        "PTR 2\" x 2\" x 1/4\" x 12'",
        "PLACA 1/4\" x 47 mm x 47 mm",
        "LAMINA CAL.10 x 220 mm x 338.7 mm",
        "SOLERA 3/16\" x 2.5\" x 1041 mm",
        "ANGULO 2\" x 2\" x 1/4\" x 8'",
        "CANAL FORMADO CAL.10",
        "TUBO CUADRADO 2\" x 2\" x .125\" x 10'",
        "HSS 4\" x 4\" x 1/4\" x 20'",
        "IPE 200 x 6000 mm",
        "VIGA I 8\" x 15 LB/FT x 20'"
    ]
    
    print("Testing traditional steel material parsing...")
    print("=" * 60)
    
    for i, material_text in enumerate(test_materials, 1):
        print(f"\n{i}. Testing: {material_text}")
        print("-" * 50)
        
        try:
            result = parser.parse_material_entry(material_text, quantity=1)
            
            if result:
                print(f"[OK] Material Type: {result.normalized_type}")
                if result.dimensions:
                    print(f"     Dimensions: {result.dimensions}")
                    # Check for key dimensional fields
                    if 'length' in result.dimensions:
                        print(f"     Length: {result.dimensions['length']:.3f}\"")
                    if 'width' in result.dimensions:
                        print(f"     Width: {result.dimensions['width']:.3f}\"")
                    if 'thickness' in result.dimensions:
                        print(f"     Thickness: {result.dimensions['thickness']:.3f}\"")
                else:
                    print("     [PROBLEM] No dimensions extracted!")
                print(f"     Measurement Type: {result.measurement_type}")
                print(f"     Confidence: {result.confidence:.2f}")
            else:
                print("[FAIL] Failed to parse material")
                
        except Exception as e:
            print(f"[ERROR] {str(e)}")
    
    print(f"\n{'=' * 60}")
    print("Test completed!")

if __name__ == "__main__":
    test_traditional_steel_materials()