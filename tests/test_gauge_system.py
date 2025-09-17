"""
Tests for gauge system and new cases of use
"""
import unittest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils.gauge_converter import GaugeConverter
from utils.dimension_classifier import DimensionClassifier
from parsers.material_parser import MaterialParser
from parsers.dimension_parser import DimensionParser


class TestGaugeConverter(unittest.TestCase):
    """Test gauge conversion functionality"""
    
    def setUp(self):
        self.converter = GaugeConverter()
    
    def test_standard_gauge_conversion(self):
        """Test standard gauge to thickness conversion"""
        test_cases = [
            (14, 'steel', 0.0747),
            (16, 'steel', 0.0598),
            (10, 'steel', 0.1345),
            (14, 'aluminum', 0.064),
            (16, 'stainless', 0.050)
        ]
        
        for gauge, material, expected_thickness in test_cases:
            with self.subTest(gauge=gauge, material=material):
                thickness = self.converter.convert_gauge_to_thickness(gauge, material)
                self.assertIsNotNone(thickness)
                self.assertAlmostEqual(thickness, expected_thickness, places=3)
    
    def test_gauge_detection_in_text(self):
        """Test gauge detection in material descriptions"""
        test_cases = [
            {
                'text': 'PTR de 1.5"x1.5"x10.2" calibre 14',
                'expected_gauge': 14
            },
            {
                'text': 'Placa C10 3.2"x4.5"',
                'expected_gauge': 10
            },
            {
                'text': 'Sheet metal gauge 16 12"x24"',
                'expected_gauge': 16
            },
            {
                'text': 'Lamina 14ga 4\'x8\'',
                'expected_gauge': 14
            }
        ]
        
        for case in test_cases:
            with self.subTest(text=case['text']):
                gauge_info = self.converter.detect_gauge_in_text(case['text'])
                self.assertIsNotNone(gauge_info)
                self.assertEqual(gauge_info['gauge'], case['expected_gauge'])
                self.assertIn('thickness_inches', gauge_info)
                self.assertGreater(gauge_info['thickness_inches'], 0)
    
    def test_gauge_info_structure(self):
        """Test complete gauge information structure"""
        gauge_info = self.converter.get_gauge_info(14, 'steel')
        
        required_keys = ['gauge', 'material', 'thickness_inches', 'thickness_mm', 'fraction_approx', 'decimal']
        for key in required_keys:
            self.assertIn(key, gauge_info)
        
        self.assertEqual(gauge_info['gauge'], 14)
        self.assertEqual(gauge_info['material'], 'steel')
        self.assertAlmostEqual(gauge_info['thickness_inches'], 0.0747, places=4)


class TestDimensionClassifier(unittest.TestCase):
    """Test dimension classification system"""
    
    def setUp(self):
        self.classifier = DimensionClassifier()
    
    def test_ptr_linear_classification(self):
        """Test PTR materials are classified as linear"""
        dimensions = {'width': 1.5, 'height': 1.5, 'thickness': 0.0747, 'length': 10.2}
        classification = self.classifier.classify_material('PTR', dimensions)
        
        self.assertEqual(classification.measurement_type, 'linear')
        self.assertEqual(classification.primary_dimension, 'length')
        self.assertEqual(classification.calculation_method, 'sum_lengths')
    
    def test_sheet_area_classification(self):
        """Test SHEET materials are classified as area"""
        dimensions = {'thickness': 0.1345, 'width': 3.2, 'length': 4.5}
        classification = self.classifier.classify_material('SHEET', dimensions, 'Placa C10 3.2"x4.5"')
        
        self.assertEqual(classification.measurement_type, 'area')
        self.assertEqual(classification.primary_dimension, 'area')
        self.assertEqual(classification.calculation_method, 'sum_areas')
    
    def test_measurement_value_calculation(self):
        """Test measurement value calculations"""
        # Linear material calculation
        ptr_dimensions = {'width': 1.5, 'height': 1.5, 'thickness': 0.0747, 'length': 10.2}
        ptr_classification = self.classifier.classify_material('PTR', ptr_dimensions)
        
        value, description = self.classifier.calculate_measurement_value(
            'PTR', ptr_dimensions, 2, ptr_classification  # 2 pieces
        )
        
        expected_length = 10.2 * 2  # 2 pieces × 10.2 inches each
        self.assertAlmostEqual(value, expected_length, places=2)
        self.assertIn("linear feet", description)
        
        # Area material calculation
        sheet_dimensions = {'thickness': 0.1345, 'width': 3.2, 'length': 4.5}
        sheet_classification = self.classifier.classify_material('SHEET', sheet_dimensions)
        
        value, description = self.classifier.calculate_measurement_value(
            'SHEET', sheet_dimensions, 1, sheet_classification
        )
        
        expected_area = (3.2 * 4.5) / 144  # Convert to square feet
        self.assertAlmostEqual(value, expected_area, places=3)
        self.assertIn("square feet", description)


class TestMaterialParserWithGauges(unittest.TestCase):
    """Test material parser with gauge support"""
    
    def setUp(self):
        self.parser = MaterialParser()
        self.dim_parser = DimensionParser()
    
    def test_ptr_with_gauge_parsing(self):
        """Test Example 2: PTR de 1.5"x1.5"x10.2" calibre 14"""
        text = 'PTR de 1.5"x1.5"x10.2" calibre 14'
        
        material = self.parser.parse_material_entry(text)
        
        self.assertIsNotNone(material)
        self.assertEqual(material.normalized_type, 'PTR')
        self.assertEqual(material.measurement_type, 'linear')
        
        # Check dimensions
        self.assertAlmostEqual(material.dimensions['width'], 1.5, places=2)
        self.assertAlmostEqual(material.dimensions['height'], 1.5, places=2)
        self.assertAlmostEqual(material.dimensions['length'], 10.2, places=2)
        self.assertEqual(material.dimensions['gauge'], 14)
        self.assertAlmostEqual(material.dimensions['thickness'], 0.0747, places=4)  # Gauge 14 steel
        
        # Check measurement
        expected_length = 10.2  # inches
        self.assertAlmostEqual(material.measurement_value, expected_length, places=2)
        self.assertIn("linear", material.measurement_description)
    
    def test_sheet_with_gauge_parsing(self):
        """Test Example 2: Placa C10 3.2"x4.5" """
        text = 'Placa C10 3.2"x4.5"'
        
        material = self.parser.parse_material_entry(text)
        
        self.assertIsNotNone(material)
        # Should be detected as SHEET or PLATE
        self.assertIn(material.normalized_type, ['SHEET', 'PLATE'])
        self.assertEqual(material.measurement_type, 'area')
        
        # Check dimensions
        self.assertAlmostEqual(material.dimensions['width'], 3.2, places=2)
        self.assertAlmostEqual(material.dimensions['length'], 4.5, places=2)
        self.assertEqual(material.dimensions['gauge'], 10)
        self.assertAlmostEqual(material.dimensions['thickness'], 0.1345, places=4)  # Gauge 10 steel
        
        # Check measurement (should be area)
        expected_area = (3.2 * 4.5) / 144  # Square feet
        self.assertAlmostEqual(material.measurement_value, expected_area, places=3)
        self.assertIn("square", material.measurement_description)
    
    def test_dimension_parser_with_gauge(self):
        """Test dimension parser directly with gauge"""
        
        # Test PTR with gauge
        ptr_result = self.dim_parser.parse_dimensions('PTR 1.5x1.5x10.2" calibre 14', 'PTR')
        self.assertIsNotNone(ptr_result)
        self.assertEqual(ptr_result.material_type, 'PTR')
        self.assertIn('gauge', ptr_result.dimensions)
        self.assertEqual(ptr_result.dimensions['gauge'], 14)
        
        # Test SHEET with gauge
        sheet_result = self.dim_parser.parse_dimensions('Placa C10 3.2"x4.5"', 'SHEET')
        self.assertIsNotNone(sheet_result)
        self.assertEqual(sheet_result.material_type, 'SHEET')
        self.assertIn('gauge', sheet_result.dimensions)
        self.assertEqual(sheet_result.dimensions['gauge'], 10)


class TestIntegrationWithGauges(unittest.TestCase):
    """Integration tests with gauge system"""
    
    def test_complete_workflow_with_gauges(self):
        """Test complete workflow with gauge materials"""
        parser = MaterialParser()
        
        # Test materials with gauges
        test_materials = [
            'PTR de 1.5"x1.5"x10.2" calibre 14',  # Linear measurement
            'Placa C10 3.2"x4.5"',                # Area measurement
            'Sheet 16ga 12"x24"',                  # Area measurement
            'Tubo cuadrado 2"x2"x0.25"x20"'       # Linear measurement (traditional)
        ]
        
        parsed_materials = []
        for text in test_materials:
            material = parser.parse_material_entry(text)
            if material:
                parsed_materials.append(material)
        
        self.assertEqual(len(parsed_materials), 4)
        
        # Check measurement types
        linear_materials = [m for m in parsed_materials if m.measurement_type == 'linear']
        area_materials = [m for m in parsed_materials if m.measurement_type == 'area']
        
        self.assertEqual(len(linear_materials), 2)  # PTR with gauge + traditional PTR
        self.assertEqual(len(area_materials), 2)    # Placa + Sheet
        
        # Verify gauge conversion worked
        gauge_materials = [m for m in parsed_materials if 'gauge' in m.dimensions]
        self.assertEqual(len(gauge_materials), 3)  # PTR, Placa, Sheet with gauges
        
        # Verify measurement calculations
        for material in parsed_materials:
            self.assertGreater(material.measurement_value, 0)
            self.assertTrue(material.measurement_description)


if __name__ == '__main__':
    unittest.main()