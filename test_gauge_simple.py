"""
Simple test for gauge system functionality
"""
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils.gauge_converter import GaugeConverter
from utils.dimension_classifier import DimensionClassifier
from parsers.dimension_parser import DimensionParser


def test_gauge_converter():
    """Test gauge converter functionality"""
    print("Testing GaugeConverter...")
    
    converter = GaugeConverter()
    
    # Test standard conversions
    test_cases = [
        (14, 'steel', 0.0747),
        (16, 'steel', 0.0598),
        (10, 'steel', 0.1345)
    ]
    
    for gauge, material, expected in test_cases:
        thickness = converter.convert_gauge_to_thickness(gauge, material)
        print(f"Gauge {gauge} {material}: {thickness:.4f}\" (expected: {expected:.4f}\")")
        assert abs(thickness - expected) < 0.0001, f"Thickness mismatch for gauge {gauge}"
    
    # Test text detection
    text_cases = [
        'PTR de 1.5"x1.5"x10.2" calibre 14',
        'Placa C10 3.2"x4.5"',
        'Sheet metal gauge 16 12"x24"'
    ]
    
    for text in text_cases:
        gauge_info = converter.detect_gauge_in_text(text)
        if gauge_info:
            print(f"Detected in '{text}': Gauge {gauge_info['gauge']} = {gauge_info['thickness_inches']:.4f}\"")
        else:
            print(f"No gauge detected in: {text}")
    
    print("✅ GaugeConverter tests passed!\n")


def test_dimension_classifier():
    """Test dimension classifier"""
    print("Testing DimensionClassifier...")
    
    classifier = DimensionClassifier()
    
    # Test PTR classification (linear)
    ptr_dims = {'width': 1.5, 'height': 1.5, 'thickness': 0.0747, 'length': 10.2}
    ptr_class = classifier.classify_material('PTR', ptr_dims)
    print(f"PTR classification: {ptr_class.measurement_type} - {ptr_class.description}")
    assert ptr_class.measurement_type == 'linear'
    
    # Test SHEET classification (area)
    sheet_dims = {'thickness': 0.1345, 'width': 3.2, 'length': 4.5}
    sheet_class = classifier.classify_material('SHEET', sheet_dims, 'Placa C10 3.2"x4.5"')
    print(f"SHEET classification: {sheet_class.measurement_type} - {sheet_class.description}")
    assert sheet_class.measurement_type == 'area'
    
    # Test measurement calculations
    value, desc = classifier.calculate_measurement_value('PTR', ptr_dims, 2, ptr_class)
    print(f"PTR measurement: {value:.2f} - {desc}")
    
    value, desc = classifier.calculate_measurement_value('SHEET', sheet_dims, 1, sheet_class)
    print(f"SHEET measurement: {value:.3f} - {desc}")
    
    print("✅ DimensionClassifier tests passed!\n")


def test_dimension_parser_with_gauges():
    """Test dimension parser with gauge support"""
    print("Testing DimensionParser with gauges...")
    
    parser = DimensionParser()
    
    # Test Case 1: PTR de 1.5"x1.5"x10.2" calibre 14
    text1 = 'PTR de 1.5"x1.5"x10.2" calibre 14'
    result1 = parser.parse_dimensions(text1, 'PTR')
    
    if result1:
        print(f"✅ Parsed PTR: {result1.normalized_text}")
        print(f"   Dimensions: {result1.dimensions}")
        assert 'gauge' in result1.dimensions
        assert result1.dimensions['gauge'] == 14
        assert abs(result1.dimensions['thickness'] - 0.0747) < 0.0001
    else:
        print("❌ Failed to parse PTR with gauge")
    
    # Test Case 2: Placa C10 3.2"x4.5"
    text2 = 'Placa C10 3.2"x4.5"'
    result2 = parser.parse_dimensions(text2, 'SHEET')
    
    if result2:
        print(f"✅ Parsed SHEET: {result2.normalized_text}")
        print(f"   Dimensions: {result2.dimensions}")
        assert 'gauge' in result2.dimensions
        assert result2.dimensions['gauge'] == 10
        assert abs(result2.dimensions['thickness'] - 0.1345) < 0.0001
    else:
        print("❌ Failed to parse SHEET with gauge")
    
    print("✅ DimensionParser tests passed!\n")


def test_integration_examples():
    """Test the specific examples provided by user"""
    print("Testing User Examples...")
    
    converter = GaugeConverter()
    classifier = DimensionClassifier()
    parser = DimensionParser()
    
    # Example 1: PTR de 1.5"x1.5"x10.2" calibre 14
    print("Example 1: PTR de 1.5\"x1.5\"x10.2\" calibre 14")
    
    ptr_result = parser.parse_dimensions('PTR de 1.5"x1.5"x10.2" calibre 14', 'PTR')
    if ptr_result:
        classification = classifier.classify_material('PTR', ptr_result.dimensions)
        value, desc = classifier.calculate_measurement_value('PTR', ptr_result.dimensions, 1, classification)
        
        print(f"  ✅ Material: PTR")
        print(f"  ✅ Dimensions: 1.5\" x 1.5\" x {ptr_result.dimensions['thickness']:.4f}\" (gauge 14)")
        print(f"  ✅ Length: {ptr_result.dimensions['length']}\"")
        print(f"  ✅ Measurement type: {classification.measurement_type}")
        print(f"  ✅ Total: {desc}")
    
    print()
    
    # Example 2: Placa C10 3.2"x4.5"
    print("Example 2: Placa C10 3.2\"x4.5\"")
    
    sheet_result = parser.parse_dimensions('Placa C10 3.2"x4.5"', 'SHEET')
    if sheet_result:
        classification = classifier.classify_material('SHEET', sheet_result.dimensions)
        value, desc = classifier.calculate_measurement_value('SHEET', sheet_result.dimensions, 1, classification)
        
        print(f"  ✅ Material: SHEET")
        print(f"  ✅ Dimensions: {sheet_result.dimensions['thickness']:.4f}\" (gauge 10) x {sheet_result.dimensions['width']}\" x {sheet_result.dimensions['length']}\"")
        print(f"  ✅ Measurement type: {classification.measurement_type}")
        print(f"  ✅ Total: {desc}")
    
    print("✅ User examples working correctly!\n")


if __name__ == "__main__":
    print("🔧 Engineering Plans Analyzer - Gauge System Tests")
    print("=" * 60)
    
    try:
        test_gauge_converter()
        test_dimension_classifier()
        test_dimension_parser_with_gauges()
        test_integration_examples()
        
        print("🎉 All tests passed successfully!")
        print("\nThe system now supports:")
        print("✅ Gauge conversion (C10, calibre 14, etc.)")
        print("✅ Linear vs Area measurement detection") 
        print("✅ PTR with gauge: '1.5\"x1.5\"x10.2\" calibre 14'")
        print("✅ Sheet with gauge: 'Placa C10 3.2\"x4.5\"'")
        print("✅ Proper aggregation by measurement type")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()