#!/usr/bin/env python3
"""
Test HSS specific parsing issue
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.parsers.dimension_parser import DimensionParser
import re

def test_hss_patterns():
    """Test HSS specific patterns"""
    
    print("Testing HSS Pattern Matching")
    print("=" * 40)
    
    hss_text = "HSS 1.50 X 1.50 X 11GA (.120) X 3.00 -STL. TUBING"
    
    patterns_to_test = [
        # From _parse_ptr_dimensions (carpet rack format)
        r'hss\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+)\s*ga\s*\(\s*(\d+\.?\d*)\s*\)\s*x\s*(\d+\.?\d*)',
        # Standard pattern
        r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
        # With fractions
        r'(\d+\.?\d*)\s*x\s*(\d+(?:-\d+/\d+)?\.?\d*)\s*x\s*(\d+/\d+|\d+\.?\d*)\s*x\s*(\d+\.?\d*)',
    ]
    
    print(f"Testing patterns for: {hss_text}")
    for j, pattern in enumerate(patterns_to_test):
        match = re.search(pattern, hss_text, re.IGNORECASE)
        print(f"   Pattern {j+1}: {pattern}")
        print(f"   Match: {match.groups() if match else 'None'}")
        if match:
            print(f"   Groups: {match.groups()}")
    
    # Test the dimension parser
    print(f"\nTesting DimensionParser:")
    parser = DimensionParser()
    result = parser.parse_dimensions(hss_text, 'HSS')
    if result:
        print(f"   Dimensions: {result.dimensions}")
        print(f"   Normalized: {result.normalized_text}")
    else:
        print(f"   No result from parser")

if __name__ == "__main__":
    test_hss_patterns()