"""
Unit tests for Material Parser
"""
import unittest
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from parsers.material_parser import MaterialParser
from parsers.material_database import MaterialDatabase
from parsers.dimension_parser import DimensionParser


class TestMaterialDatabase(unittest.TestCase):
    """Test Material Database functionality"""
    
    def setUp(self):
        self.db = MaterialDatabase()
    
    def test_identify_ptr_material(self):
        """Test PTR material identification"""
        test_cases = [
            "Tubo cuadrado de 2\"x2.5\"x.25\"x15\"",
            "PTR 2x2.5x0.25x15",
            "HSS 2\"×2½\"×¼\"×15\"",
            "Structural tube 2x2.5x1/4x15"
        ]
        
        for case in test_cases:
            with self.subTest(case=case):
                result = self.db.identify_material_type(case)
                self.assertEqual(result, 'PTR', f"Failed to identify PTR in: {case}")
    
    def test_identify_ipe_material(self):
        """Test IPE material identification"""
        test_cases = [
            "IPE 200",
            "viga i IPE200",
            "perfil I IPE-160"
        ]
        
        for case in test_cases:
            with self.subTest(case=case):
                result = self.db.identify_material_type(case)
                self.assertEqual(result, 'IPE', f"Failed to identify IPE in: {case}")
    
    def test_normalize_material_name(self):
        """Test material name normalization"""
        test_cases = [
            ("tubo cuadrado", "PTR"),
            ("HSS", "PTR"),
            ("viga i", "IPE"),
            ("angular", "ANGLE"),
            ("placa", "PLATE")
        ]
        
        for input_text, expected in test_cases:
            with self.subTest(input=input_text):
                result = self.db.normalize_material_name(input_text)
                self.assertEqual(result, expected)


class TestDimensionParser(unittest.TestCase):
    """Test Dimension Parser functionality"""
    
    def setUp(self):
        self.parser = DimensionParser()
    
    def test_parse_ptr_dimensions(self):
        """Test PTR dimension parsing"""
        test_cases = [
            {
                'input': 'Tubo cuadrado de 2"x2.5"x.25"x15"',
                'expected_dims': {'width': 2.0, 'height': 2.5, 'thickness': 0.25, 'length': 15.0}
            },
            {
                'input': 'PTR 2x2-1/2x1/4x20',
                'expected_dims': {'width': 2.0, 'height': 2.5, 'thickness': 0.25, 'length': 20.0}
            }
        ]
        
        for case in test_cases:
            with self.subTest(input=case['input']):
                result = self.parser.parse_dimensions(case['input'], 'PTR')
                self.assertIsNotNone(result)
                
                for dim_name, expected_value in case['expected_dims'].items():
                    self.assertAlmostEqual(
                        result.dimensions[dim_name], 
                        expected_value, 
                        places=3,
                        msg=f"Dimension {dim_name} mismatch"
                    )
    
    def test_parse_fractional_dimensions(self):
        """Test fractional dimension parsing"""
        test_cases = [
            ("1/4", 0.25),
            ("1/2", 0.5),
            ("3/8", 0.375),
            ("2-1/2", 2.5),
            ("1-3/4", 1.75)
        ]
        
        for input_text, expected in test_cases:
            with self.subTest(input=input_text):
                result = self.parser._parse_fractional(input_text)
                self.assertAlmostEqual(result, expected, places=3)


class TestMaterialParser(unittest.TestCase):
    """Test complete Material Parser functionality"""
    
    def setUp(self):
        self.parser = MaterialParser()
    
    def test_parse_complete_material_entry(self):
        """Test parsing complete material entries"""
        test_cases = [
            {
                'input': 'Tubo cuadrado de 2"x2.5"x.25"x15"',
                'expected_type': 'PTR',
                'expected_dims': ['width', 'height', 'thickness', 'length']
            },
            {
                'input': 'IPE 200',
                'expected_type': 'IPE',
                'expected_dims': ['height']
            },
            {
                'input': 'Angular 3"x3"x1/4"',
                'expected_type': 'ANGLE',
                'expected_dims': ['leg1', 'leg2', 'thickness']
            }
        ]
        
        for case in test_cases:
            with self.subTest(input=case['input']):
                result = self.parser.parse_material_entry(case['input'])
                
                self.assertIsNotNone(result)
                self.assertEqual(result.normalized_type, case['expected_type'])
                
                for dim in case['expected_dims']:
                    self.assertIn(dim, result.dimensions)
                    self.assertGreater(result.dimensions[dim], 0)
    
    def test_parse_table_row(self):
        """Test parsing table rows"""
        test_cases = [
            {
                'input': ['2', 'Tubo cuadrado 2x2.5x0.25x15', 'Steel', '30 lbs'],
                'expected_qty': 2,
                'expected_type': 'PTR'
            },
            {
                'input': ['1', 'IPE 200', 'Beam', 'Standard'],
                'expected_qty': 1,
                'expected_type': 'IPE'
            }
        ]
        
        for case in test_cases:
            with self.subTest(input=case['input']):
                result = self.parser.parse_table_row(case['input'])
                
                self.assertIsNotNone(result)
                self.assertEqual(result.quantity, case['expected_qty'])
                self.assertEqual(result.normalized_type, case['expected_type'])
    
    def test_material_key_generation(self):
        """Test material key generation for grouping"""
        # Materials with same base dimensions should have same key
        material1 = self.parser.parse_material_entry('PTR 2x2.5x0.25x15')
        material2 = self.parser.parse_material_entry('Tubo cuadrado 2"×2.5"×0.25"×20')  # Different length
        
        self.assertIsNotNone(material1)
        self.assertIsNotNone(material2)
        
        # Should have same material key (grouped together)
        self.assertEqual(material1.material_key, material2.material_key)


class TestIntegration(unittest.TestCase):
    """Integration tests"""
    
    def test_end_to_end_parsing(self):
        """Test complete parsing workflow"""
        parser = MaterialParser()
        
        # Test data simulating a table row
        table_rows = [
            ['2', 'Tubo cuadrado de 2"x2.5"x.25"x15"', 'Steel'],
            ['1', 'IPE 200', 'Beam'],
            ['3', 'Angular 3x3x1/4x10', 'Angle']
        ]
        
        parsed_materials = []
        for row in table_rows:
            material = parser.parse_table_row(row)
            if material:
                parsed_materials.append(material)
        
        self.assertEqual(len(parsed_materials), 3)
        
        # Check that materials were parsed correctly
        types = [m.normalized_type for m in parsed_materials]
        self.assertIn('PTR', types)
        self.assertIn('IPE', types)
        self.assertIn('ANGLE', types)
        
        # Check quantities
        quantities = [m.quantity for m in parsed_materials]
        self.assertEqual(sum(quantities), 6)  # 2 + 1 + 3


if __name__ == '__main__':
    unittest.main()