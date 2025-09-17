"""
Quick test script for material identification
"""
from src.parsers.material_database import MaterialDatabase
from src.parsers.specialized_parsers import SpecializedParsers

def test_material_identification():
    """Test material identification with real examples"""
    
    db = MaterialDatabase()
    parsers = SpecializedParsers()
    
    test_cases = [
        "PL .250 X 9.20 X 16.88 LG. - H.R.S.",
        "FB .25 X 2.00 X 62.89 - FLAT BAR", 
        "HSS 2.00 X 2.00 X 1 LGA (.120) X 84.75 -STL TUBING",
        ".50 DIA. x 2.50 LG. - ROUND BAR",
        "TUB .50 DIA. SCH 80 X 2.00 LG. - BLACK PIPE SEAMLESS",
        "PL .125 X 2.54 X 58.56 LG. - H.R.S."
    ]
    
    print("Testing Material Identification:")
    print("=" * 60)
    
    for text in test_cases:
        material_type = db.identify_material_type(text)
        print(f"Text: {text}")
        print(f"Type: {material_type}")
        
        if material_type:
            result = parsers.parse_material(text, material_type)
            if result:
                print(f"Dimensions: {result.dimensions}")
                print(f"Confidence: {result.confidence:.1%}")
            else:
                print("Parsing failed")
                # Test individual patterns for debugging
                if material_type == 'PLATE':
                    import re
                    test_patterns = [
                        r'pl\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)',
                        r'(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*.*?h\.?r\.?s\.?',
                        r'(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*lg\.?',
                    ]
                    for i, pattern in enumerate(test_patterns):
                        match = re.search(pattern, text.lower())
                        print(f"  Pattern {i+1}: {'Match' if match else 'No match'}")
                        if match:
                            print(f"    Groups: {match.groups()}")
        
        print("-" * 60)

if __name__ == "__main__":
    test_material_identification()