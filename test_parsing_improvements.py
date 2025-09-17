"""
Test script to verify parsing improvements for specific material types
"""
from src.parsers.material_parser import MaterialParser
from src.parsers.material_database import MaterialDatabase
from src.parsers.specialized_parsers import SpecializedParsers

def test_parsing_improvements():
    """Test the improved parsing on realistic material descriptions"""
    
    parser = MaterialParser()
    
    # Test cases from the user's manual analysis
    test_cases = [
        {
            'text': 'PL .250 X 9.20 X 16.88 LG. - H.R.S.',
            'expected_type': 'PLATE',
            'expected_dims': ['thickness', 'width', 'length'],
            'expected_thickness': 0.250
        },
        {
            'text': 'FB .25 X 2.00 X 62.89 - FLAT BAR',
            'expected_type': 'FLAT_BAR', 
            'expected_dims': ['thickness', 'width', 'length'],
            'expected_thickness': 0.25
        },
        {
            'text': 'HSS 2.00 X 2.00 X 1 LGA (.120) X 84.75 -STL TUBING',
            'expected_type': 'HSS',
            'expected_dims': ['width', 'height', 'wall_thickness', 'length'],
            'expected_thickness': 0.120  # wall thickness
        },
        {
            'text': '.50 DIA. x 2.50 LG. - ROUND BAR',
            'expected_type': 'ROUND_BAR',
            'expected_dims': ['diameter', 'length'],
            'expected_thickness': None  # No thickness for round bar
        },
        {
            'text': 'TUB .50 DIA. SCH 80 X 2.00 LG. - BLACK PIPE SEAMLESS',
            'expected_type': 'PIPE',
            'expected_dims': ['diameter', 'schedule', 'length'],
            'expected_thickness': None  # Pipes use schedule instead
        }
    ]
    
    print("Testing Parsing Improvements")
    print("=" * 60)
    
    all_passed = True
    
    for i, case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {case['text']}")
        print("-" * 50)
        
        # Parse the material
        result = parser.parse_material_entry(case['text'])
        
        if not result:
            print(f"FAILED: Could not parse material")
            all_passed = False
            continue
            
        # Check material type
        if result.normalized_type != case['expected_type']:
            print(f"FAILED: Expected type {case['expected_type']}, got {result.normalized_type}")
            all_passed = False
            continue
        else:
            print(f"PASS: Material type: {result.normalized_type}")
        
        # Check dimensions
        missing_dims = []
        for dim in case['expected_dims']:
            if dim not in result.dimensions:
                missing_dims.append(dim)
        
        if missing_dims:
            print(f"FAILED: Missing dimensions: {missing_dims}")
            all_passed = False
            continue
        else:
            print(f"PASS: All expected dimensions found: {list(result.dimensions.keys())}")
            for dim, value in result.dimensions.items():
                print(f"   {dim}: {value}")
        
        # Check thickness extraction (for table display)
        if case['expected_thickness'] is not None:
            thickness_key = 'thickness' if 'thickness' in result.dimensions else 'wall_thickness'
            if thickness_key in result.dimensions:
                actual_thickness = result.dimensions[thickness_key]
                if abs(actual_thickness - case['expected_thickness']) < 0.001:
                    print(f"PASS: Thickness correctly extracted: {actual_thickness}")
                else:
                    print(f"FAILED: Expected thickness {case['expected_thickness']}, got {actual_thickness}")
                    all_passed = False
            else:
                print(f"FAILED: No thickness dimension found")
                all_passed = False
        else:
            print("PASS: No thickness expected for this material type")
        
        # Check confidence
        if result.confidence < 0.8:
            print(f"WARNING: Low confidence: {result.confidence:.1%}")
        else:
            print(f"PASS: Good confidence: {result.confidence:.1%}")
    
    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED! Parsing improvements are working correctly.")
    else:
        print("Some tests failed. Check the output above for details.")
    
    return all_passed

if __name__ == "__main__":
    test_parsing_improvements()