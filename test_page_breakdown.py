#!/usr/bin/env python3
"""
Test script for page breakdown functionality with separated dimensions
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import app
from src.aggregators.material_aggregator import MaterialGroup, MaterialEntry

def test_page_breakdown_functions():
    """Test the new page breakdown functionality"""
    
    print("Testing Page Breakdown with Separated Dimensions")
    print("=" * 50)
    
    # Create sample data similar to what would be in session state
    sample_materials = {
        "PTR_1": MaterialGroup(
            material_key="PTR_1",
            material_type="PTR",
            base_dimensions={'width': 1.5, 'height': 1.5, 'thickness': 0.120},
            total_quantity=2,
            total_length=62.31,
            entries=[
                MaterialEntry(
                    original_text="HSS 1.50 X 1.50 X 11GA (.120) X 3.00 -STL. TUBING",
                    page_number=1,
                    quantity=1,
                    length=3.0,
                    dimensions={'width': 1.5, 'height': 1.5, 'thickness': 0.120, 'length': 3.0},
                    confidence=0.85,
                    source_metadata={}
                ),
                MaterialEntry(
                    original_text="HSS 1.50 X 1.50 X 11GA (.120) X 59.31 -STL. TUBING",
                    page_number=1,
                    quantity=1,
                    length=59.31,
                    dimensions={'width': 1.5, 'height': 1.5, 'thickness': 0.120, 'length': 59.31},
                    confidence=0.85,
                    source_metadata={}
                )
            ],
            confidence=0.85
        ),
        "PLATE_1": MaterialGroup(
            material_key="PLATE_1",
            material_type="PLATE",
            base_dimensions={'thickness': 0.25},
            total_quantity=1,
            total_length=0.0,
            entries=[
                MaterialEntry(
                    original_text="PL .250 X 9.20 X 16.88 LG. - H.R.S.",
                    page_number=2,
                    quantity=1,
                    length=0.0,
                    dimensions={'thickness': 0.25, 'length': 16.88, 'width': 9.20},
                    confidence=0.90,
                    source_metadata={}
                )
            ],
            confidence=0.90
        )
    }
    
    # Test _create_page_materials_breakdown function
    print("1. Testing _create_page_materials_breakdown():")
    page_materials = app._create_page_materials_breakdown(sample_materials)
    
    print(f"   Pages found: {sorted(page_materials.keys())}")
    print(f"   Page 1 materials: {len(page_materials.get(1, []))}")
    print(f"   Page 2 materials: {len(page_materials.get(2, []))}")
    
    # Test _extract_dimension_value function
    print("\n2. Testing _extract_dimension_value():")
    
    # Test PTR dimensions
    ptr_dims = {'width': 1.5, 'height': 1.5, 'thickness': 0.120, 'length': 3.0}
    largo_ptr = app._extract_dimension_value(ptr_dims, ['length'])
    ancho_ptr = app._extract_dimension_value(ptr_dims, ['width'])
    espesor_ptr = app._extract_dimension_value(ptr_dims, ['thickness', 'gauge_thickness', 'wall_thickness'])
    
    print(f"   PTR - Largo: {largo_ptr}, Ancho: {ancho_ptr}, Espesor: {espesor_ptr}")
    
    # Test PLATE dimensions  
    plate_dims = {'thickness': 0.25, 'length': 16.88, 'width': 9.20}
    largo_plate = app._extract_dimension_value(plate_dims, ['length'])
    ancho_plate = app._extract_dimension_value(plate_dims, ['width'])
    espesor_plate = app._extract_dimension_value(plate_dims, ['thickness', 'gauge_thickness', 'wall_thickness'])
    
    print(f"   PLATE - Largo: {largo_plate}, Ancho: {ancho_plate}, Espesor: {espesor_plate}")
    
    # Test missing dimensions
    empty_dims = {}
    missing_largo = app._extract_dimension_value(empty_dims, ['length'])
    print(f"   Missing dimension: {missing_largo}")
    
    print("\n3. Testing page materials structure:")
    for page_num, materials in page_materials.items():
        print(f"   Page {page_num}:")
        for i, material in enumerate(materials):
            print(f"     Material {i+1}: {material['material_type']} - {material['original_text'][:30]}...")
            print(f"       Dimensions: {material['dimensions']}")
    
    print("\n" + "=" * 50)
    print("Test completed successfully!")
    
    # Verify expected results
    assert len(page_materials) == 2  # Should have 2 pages
    assert len(page_materials[1]) == 2  # Page 1 should have 2 materials (PTR entries)
    assert len(page_materials[2]) == 1  # Page 2 should have 1 material (PLATE entry)
    assert largo_ptr == 3.0
    assert ancho_ptr == 1.5
    assert espesor_ptr == 0.120
    assert largo_plate == 16.88
    assert ancho_plate == 9.20
    assert espesor_plate == 0.25
    assert missing_largo is None
    
    print("✓ All assertions passed!")

if __name__ == "__main__":
    test_page_breakdown_functions()