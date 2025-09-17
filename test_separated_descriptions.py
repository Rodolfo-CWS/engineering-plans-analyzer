#!/usr/bin/env python3
"""
Test script for separated descriptions functionality
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.aggregators.material_aggregator import MaterialGroup, MaterialEntry, MaterialAggregator
from src.parsers.material_parser import ParsedMaterial

def test_separated_descriptions():
    """Test the separated descriptions functionality"""
    
    print("Testing Separated Descriptions Functionality")
    print("=" * 50)
    
    # Create a sample MaterialGroup for PTR (linear material)
    ptr_group = MaterialGroup(
        material_key="PTR_linear_width:1.500_height:1.500_thickness:0.120",
        material_type="PTR",
        base_dimensions={
            'width': 1.5,
            'height': 1.5,
            'thickness': 0.120
        },
        total_quantity=4,
        total_length=180.0,  # Total aggregated length in inches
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
                quantity=3,
                length=59.31,
                dimensions={'width': 1.5, 'height': 1.5, 'thickness': 0.120, 'length': 59.31},
                confidence=0.85,
                source_metadata={}
            )
        ],
        confidence=0.85
    )
    
    # Create a sample MaterialGroup for PLATE (area material)
    plate_group = MaterialGroup(
        material_key="PLATE_area_thickness:0.250",
        material_type="PLATE",
        base_dimensions={
            'thickness': 0.25
        },
        total_quantity=2,
        total_length=0.0,  # Not applicable for plates
        entries=[
            MaterialEntry(
                original_text="PL .250 X 9.20 X 16.88 LG. - H.R.S.",
                page_number=2,
                quantity=2,
                length=0.0,
                dimensions={'thickness': 0.25, 'length': 16.88, 'width': 9.20},
                confidence=0.90,
                source_metadata={}
            )
        ],
        confidence=0.90
    )
    
    # Initialize the aggregator
    aggregator = MaterialAggregator()
    
    # Test PTR (Linear Material)
    print("\n1. Testing PTR (Linear Material):")
    aggregator._generate_separated_description(ptr_group)
    
    print(f"Material Type: {ptr_group.material_type}")
    print(f"Description: {ptr_group.material_description}")
    print(f"Category: {ptr_group.measurement_category}")
    print(f"Thickness (inches): {ptr_group.thickness_inches}")
    print(f"Length (inches): {ptr_group.length_inches}")
    print(f"Width (inches): {ptr_group.width_inches}")
    print(f"Expected: PTR de 1.50\"×1.50\" con 0.120 pulg de espesor")
    
    # Test PLATE (Area Material)  
    print("\n2. Testing PLATE (Area Material):")
    aggregator._generate_separated_description(plate_group)
    
    print(f"Material Type: {plate_group.material_type}")
    print(f"Description: {plate_group.material_description}")
    print(f"Category: {plate_group.measurement_category}")
    print(f"Thickness (inches): {plate_group.thickness_inches}")
    print(f"Length (inches): {plate_group.length_inches}")
    print(f"Width (inches): {plate_group.width_inches}")
    print(f"Expected: Placa de espesor 0.250 pulg")
    
    # Test original normalized description
    print(f"\nOriginal normalized: {plate_group.normalized_description}")
    
    print("\n" + "=" * 50)
    print("Test completed successfully!")
    
    # Verify expected values
    assert ptr_group.measurement_category == "Lineal"
    assert plate_group.measurement_category == "Área"
    assert ptr_group.thickness_inches == 0.120
    assert plate_group.thickness_inches == 0.25
    assert "PTR de 1.50" in ptr_group.material_description
    assert "Placa de espesor" in plate_group.material_description
    
    print("✓ All assertions passed!")

if __name__ == "__main__":
    test_separated_descriptions()