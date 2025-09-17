#!/usr/bin/env python3
"""
Debug the actual parsing flow that the app is using
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.parsers.material_parser import MaterialParser

def debug_real_parsing():
    """Debug the actual parsing that happens in the app"""
    
    print("Debugging Real Application Parsing Flow")
    print("=" * 50)
    
    # Initialize the material parser like the app does
    material_parser = MaterialParser()
    
    # Test the exact cases that are failing in the app
    test_cases = [
        "PL .19 X 2.38 X 2.38 LG. - H.R.S.",
        "PL .250 X 9.20 X 16.88 LG. - H.R.S.", 
        "FB .25 X 2.00 X 62.89 - FLAT BAR",
        "FB .50 X 1.00 X 6.00 LG. - FLAT BAR",
        ".50 DIA. x 2.50 LG. - ROUND BAR"
    ]
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{i}. Testing: {case}")
        print("-" * 40)
        
        # Use the actual material parser's parse_material_entry method
        # This is what the app calls
        result = material_parser.parse_material_entry(case, quantity=1)
        
        if result:
            print(f"   + Material Type: {result.normalized_type}")
            print(f"   + Dimensions: {result.dimensions}")
            print(f"   + Confidence: {result.confidence}")
            
            # Check the specific dimensions that should appear in the CSV
            largo = result.dimensions.get('length')
            ancho = result.dimensions.get('width') 
            espesor = result.dimensions.get('thickness')
            
            print(f"   > Largo (length): {largo}")
            print(f"   > Ancho (width): {ancho}")
            print(f"   > Espesor (thickness): {espesor}")
            
        else:
            print(f"   X FAILED - No result from parse_material_entry")
    
    print(f"\n" + "=" * 50)
    print("This shows exactly what the app should be getting!")

if __name__ == "__main__":
    debug_real_parsing()