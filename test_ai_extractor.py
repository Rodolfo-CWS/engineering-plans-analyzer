"""
Test script for AI extractor with DeepSeek API
"""
from src.ai_extractors.deepseek_extractor import DeepSeekExtractor


def test_ai_extractor():
    """Test the AI extractor with a simple text sample"""
    
    print("🤖 Testing DeepSeek AI Extractor")
    print("=" * 50)
    
    # Sample text that mimics a material table
    sample_text = """
    MATERIALS LIST - PROYECTO ESTRUCTURAL
    
    ID   DESCRIPCION                    QTY
    E1   PLACA FABRICANTE              1
    E2   SOLERA 1/4" X 2"             2  
    E3   TUBO CUADRADO 1"×1"×14GA     4
    E4   ANGULO 1/2" X 1/2"           6
    """
    
    # Test AI extraction
    try:
        extractor = DeepSeekExtractor()
        print("✅ Extractor initialized successfully")
        
        # Test single page extraction
        print("\n📄 Testing single page extraction...")
        materials, cost = extractor._extract_materials_from_page(sample_text, 1)
        
        print(f"📊 Results:")
        print(f"  - Materials found: {len(materials)}")
        print(f"  - Cost: ${cost:.4f}")
        print(f"  - Materials:")
        
        for material in materials:
            print(f"    • {material.id}: {material.description} (qty: {material.quantity})")
        
        print("\n✅ AI extractor test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    test_ai_extractor()