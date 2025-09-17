#!/usr/bin/env python3
"""
Test dimension parsing for specific problematic cases
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.parsers.material_database import MaterialDatabase
from src.parsers.dimension_parser import DimensionParser

def test_problematic_cases():
    """Test the specific cases that are failing"""
    
    print("Testing Dimension Parsing for Problematic Cases")
    print("=" * 50)
    
    # Initialize parsers
    mat_db = MaterialDatabase()
    dim_parser = DimensionParser()
    
    # Test cases from user feedback
    test_cases = [
        "PL .250 X 9.20 X 16.88 LG. - H.R.S.",
        "FB .50 X 1.00 X 6.00 LG. - FLAT BAR",
        "HSS 1.50 X 1.50 X 11GA (.120) X 3.00 -STL. TUBING"
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. Testing: {test_case}")
        print("-" * 40)
        
        # Step 1: Material identification
        material_type = mat_db.identify_material_type(test_case)
        print(f"   Material Type Identified: {material_type}")
        
        # Step 2: Dimension parsing
        if material_type:
            dimensions = dim_parser.parse_dimensions(test_case, material_type)
            if dimensions:
                print(f"   Dimensions Parsed: {dimensions.dimensions}")
                print(f"   Confidence: {dimensions.confidence}")
                print(f"   Normalized: {dimensions.normalized_text}")
            else:
                print(f"   ❌ Dimensions NOT parsed")
        else:
            print(f"   ❌ Material type NOT identified")
    
    # Test individual patterns for debugging
    print("\n" + "=" * 50)
    print("Testing Individual Regex Patterns")
    print("=" * 50)
    
    import re
    
    # Test PL pattern
    pl_text = "PL .250 X 9.20 X 16.88 LG. - H.R.S."
    patterns_to_test = [
        # From _parse_plate_dimensions
        r'pl\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*lg?',
        r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
        # New pattern to test
        r'pl\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*lg\.',
    ]
    
    print(f"\nTesting patterns for: {pl_text}")
    for j, pattern in enumerate(patterns_to_test):
        match = re.search(pattern, pl_text, re.IGNORECASE)
        print(f"   Pattern {j+1}: {pattern}")
        print(f"   Match: {match.groups() if match else 'None'}")
    
    # Test FB pattern
    fb_text = "FB .50 X 1.00 X 6.00 LG. - FLAT BAR"
    patterns_to_test_fb = [
        # From _parse_flat_bar_dimensions
        r'fb\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)',
        r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
        # New pattern to test
        r'fb\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*lg\.',
    ]
    
    print(f"\nTesting patterns for: {fb_text}")
    for j, pattern in enumerate(patterns_to_test_fb):
        match = re.search(pattern, fb_text, re.IGNORECASE)
        print(f"   Pattern {j+1}: {pattern}")
        print(f"   Match: {match.groups() if match else 'None'}")

if __name__ == "__main__":
    test_problematic_cases()