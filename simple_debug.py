#!/usr/bin/env python3
"""
Simple debug of parsing
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.parsers.material_parser import MaterialParser

def simple_debug():
    parser = MaterialParser()
    
    case = "PL .250 X 9.20 X 16.88 LG. - H.R.S."
    print(f"Testing: {case}")
    
    result = parser.parse_material_entry(case, quantity=1)
    
    if result:
        print(f"Material Type: {result.normalized_type}")
        print(f"Dimensions: {result.dimensions}")
        print(f"Length: {result.dimensions.get('length')}")
        print(f"Width: {result.dimensions.get('width')}")
        print(f"Thickness: {result.dimensions.get('thickness')}")
    else:
        print("FAILED - No result")

if __name__ == "__main__":
    simple_debug()