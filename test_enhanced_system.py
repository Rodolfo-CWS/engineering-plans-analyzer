#!/usr/bin/env python3
"""
Test script for enhanced DeepSeek system with automatic dimension extraction
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from ai_extractors.deepseek_extractor import DeepSeekExtractor
import json

def test_enhanced_bmw_extraction():
    """Test enhanced system with BMW PDF"""
    print("🧪 Testing Enhanced DeepSeek System with BMW PDF")
    print("=" * 60)

    # Initialize extractor
    extractor = DeepSeekExtractor()

    # Test file
    pdf_path = r"C:\Users\SDS\Downloads\TEM_UPDATE_KON_180928_Dolly_B_8in_2D.pdf"

    if not os.path.exists(pdf_path):
        print(f"❌ PDF file not found: {pdf_path}")
        return

    print(f"📄 Processing: {os.path.basename(pdf_path)}")

    try:
        # Extract materials with enhanced system
        result = extractor.extract_materials_from_pdf(pdf_path)

        print(f"✅ Extraction completed successfully!")
        print(f"📊 Total materials found: {len(result['materials'])}")
        print(f"💰 Total cost: ${result['cost']}")
        print(f"⚡ Processing time: {result['processing_time']:.2f}s")

        # Show materials with dimensions
        print("\n📋 Extracted Materials with Dimensions:")
        print("-" * 80)

        count = 0
        for material in result['materials']:
            count += 1
            desc = material['description']
            qty = material['quantity']
            page = material['page']

            # Check if dimensions were extracted
            dims = []
            if material.get('largo'):
                dims.append(f"Largo: {material['largo']}")
            if material.get('ancho'):
                dims.append(f"Ancho: {material['ancho']}")
            if material.get('espesor'):
                dims.append(f"Espesor: {material['espesor']}")

            dim_str = " | ".join(dims) if dims else "Sin dimensiones"

            print(f"{count:2d}. {desc}")
            print(f"    Qty: {qty} | Page: {page} | {dim_str}")

            if count >= 10:  # Show first 10 for brevity
                print(f"    ... and {len(result['materials']) - 10} more materials")
                break

        # Count materials with dimensions
        materials_with_dims = sum(1 for m in result['materials']
                                 if m.get('largo') or m.get('ancho') or m.get('espesor'))

        print(f"\n📏 Materials with automatic dimensions: {materials_with_dims}/{len(result['materials'])}")

        # Export to CSV for verification
        output_file = "enhanced_bmw_extraction_test.csv"
        import pandas as pd
        df = pd.DataFrame(result['materials'])
        df.to_csv(output_file, index=False)
        print(f"💾 Results saved to: {output_file}")

        return True

    except Exception as e:
        print(f"❌ Error during extraction: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_enhanced_bmw_extraction()
    print(f"\n{'✅ Test PASSED' if success else '❌ Test FAILED'}")