#!/usr/bin/env python3
"""
Simple test for the enhanced system using existing import pattern
"""
import os
import sys
import tempfile

# Add src to path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(current_dir, 'src')
sys.path.insert(0, src_path)

def test_enhanced_extraction():
    """Test the enhanced AI system"""
    print("Testing Enhanced Engineering Plans Analyzer")
    print("=" * 55)

    # Import after path setup
    try:
        from ai_extractors.deepseek_extractor import DeepSeekExtractor
        print("DeepSeekExtractor imported successfully")
    except ImportError as e:
        print(f"Import failed: {e}")
        return False

    # Test PDF path
    pdf_path = r"C:\Users\SDS\Downloads\TEM_UPDATE_KON_180928_Dolly_B_8in_2D.pdf"

    if not os.path.exists(pdf_path):
        print(f"BMW PDF not found at: {pdf_path}")
        return False

    print(f"Found BMW test file: {os.path.basename(pdf_path)}")

    try:
        # Initialize extractor
        extractor = DeepSeekExtractor()
        print("DeepSeek extractor initialized")

        # Extract materials
        print("Starting extraction...")
        result = extractor.extract_materials_from_pdf(pdf_path)

        materials = result.get('materials', [])
        cost = result.get('cost', 0)
        processing_time = result.get('processing_time', 0)

        print(f"Extraction completed!")
        print(f"Materials found: {len(materials)}")
        print(f"Cost: ${cost:.4f}")
        print(f"Time: {processing_time:.2f}s")

        # Check dimension extraction
        materials_with_dims = 0
        dimension_examples = []

        for i, material in enumerate(materials[:10]):  # Check first 10
            has_dims = any([material.get('largo'), material.get('ancho'), material.get('espesor')])
            if has_dims:
                materials_with_dims += 1
                dims = []
                if material.get('largo'): dims.append(f"L:{material['largo']}")
                if material.get('ancho'): dims.append(f"W:{material['ancho']}")
                if material.get('espesor'): dims.append(f"T:{material['espesor']}")

                dimension_examples.append({
                    'desc': material['description'][:50] + "..." if len(material['description']) > 50 else material['description'],
                    'dims': " | ".join(dims)
                })

        print(f"Materials with auto-dimensions: {materials_with_dims}/{min(10, len(materials))} (sample)")

        if dimension_examples:
            print("\nDimension Extraction Examples:")
            for i, example in enumerate(dimension_examples[:3]):
                print(f"  {i+1}. {example['desc']}")
                print(f"     {example['dims']}")

        # Quick validation - should have materials from pages 2,3,4
        pages = set(m.get('page', 0) for m in materials)
        expected_pages = {2, 3, 4}

        if expected_pages.issubset(pages):
            print(f"Found materials from expected pages: {sorted(pages)}")
        else:
            print(f"WARNING: Pages found: {sorted(pages)}, expected: {sorted(expected_pages)}")

        return len(materials) > 20  # Should find ~35 materials

    except Exception as e:
        print(f"Error during extraction: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_enhanced_extraction()
    if success:
        print("\nEnhanced system test PASSED!")
    else:
        print("\nEnhanced system test FAILED!")