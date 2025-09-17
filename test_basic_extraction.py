"""
Test script for basic material extraction (steps 1-4)
"""
import pandas as pd
from src.analyzers.description_detector import DescriptionFieldDetector
from src.extractors.basic_material_extractor import BasicMaterialExtractor


def test_basic_extraction():
    """Test the basic extraction pipeline with sample data"""
    print("Testing Basic Material Extraction Pipeline")
    print("=" * 50)
    
    # Create sample material table data
    sample_data = {
        'ITEM': ['A01', 'B02', 'C03', 'D04', 'A01'],  # Note: A01 is duplicated
        'DESCRIPTION': [
            'PTR de 1.5"×1.5"×10.2" calibre 14',
            'PL .250 X 9.20 X 16.88 LG.',
            'FB .50 X 1.00 X 6.00 LG.',
            'PLACA C10 3.2"×4.5"',
            'PTR de 1.5"×1.5"×10.2" calibre 14'  # Duplicate description
        ],
        'QTY': [2, 4, 1, 3, 2],
        'NOTES': ['Steel', 'Hot rolled', 'Cold rolled', 'Galvanized', 'Steel']
    }
    
    sample_table = pd.DataFrame(sample_data)
    print("Sample Table:")
    print(sample_table)
    print()
    
    # Test Step 2: Description field detection
    print("Step 2: Testing Description Field Detection")
    print("-" * 40)
    
    detector = DescriptionFieldDetector()
    suggestions = detector.get_column_suggestions(sample_table, top_n=3)
    
    for i, suggestion in enumerate(suggestions):
        print(f"Suggestion {i+1}:")
        print(f"  Column {suggestion.column_index}: '{suggestion.column_name}'")
        print(f"  Confidence: {suggestion.confidence:.3f}")
        print(f"  Avg length: {suggestion.avg_length:.1f}")
        print(f"  Material keywords: {suggestion.material_keywords}")
        print()
    
    # Test Steps 3-4: Basic extraction
    print("Steps 3-4: Testing Basic Extraction")
    print("-" * 40)
    
    extractor = BasicMaterialExtractor()
    
    # Use the best suggestion for description column
    desc_column_idx = suggestions[0].column_index if suggestions else 1
    
    extraction_result = extractor.extract_basic_materials(
        sample_table, 
        user_description_column=desc_column_idx
    )
    
    print(f"Extraction Results:")
    print(f"  Total entries extracted: {len(extraction_result.entries)}")
    print(f"  Description column: {extraction_result.description_column.column_index}")
    print(f"  Quantity column: {extraction_result.quantity_column_index}")
    print(f"  Success rate: {extraction_result.extraction_metadata['success_rate']:.1%}")
    print()
    
    # Show duplicate warnings
    if extraction_result.duplicate_descriptions:
        print("⚠️  Duplicate descriptions found:")
        for desc, row_indices in extraction_result.duplicate_descriptions:
            print(f"  '{desc}' at rows: {row_indices}")
        print()
    
    # Test structured table creation
    print("Step 4: Creating Structured Table")
    print("-" * 40)
    
    structured_table = extractor.create_structured_table(extraction_result)
    print("Structured Table (pre-made format):")
    print(structured_table)
    print()
    
    # Test simplified ID + Description display (what user should see)
    print("What User Sees: ID + Description Only")
    print("-" * 40)
    
    basic_data = []
    for entry in extraction_result.entries:
        basic_data.append({
            'ID': entry.id_value,
            'Descripción': entry.description
        })
    
    import pandas as pd
    basic_df = pd.DataFrame(basic_data)
    print("Basic Table (ID + Description):")
    print(basic_df)
    print()
    
    # Show individual entries
    print("Individual Material Entries:")
    print("-" * 30)
    for entry in extraction_result.entries:
        print(f"Row {entry.row_index}:")
        print(f"  ID: '{entry.id_value}'")
        print(f"  Description: '{entry.description}'")
        print(f"  Quantity: {entry.quantity}")
        print()
    
    print("✅ Basic extraction test completed successfully!")
    return True


if __name__ == "__main__":
    try:
        test_basic_extraction()
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()