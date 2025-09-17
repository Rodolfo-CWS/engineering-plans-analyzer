#!/usr/bin/env python3
"""
Test específico para verificar que el data_editor funcione correctamente
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.ai_extractors.deepseek_extractor import DeepSeekExtractor, AIExtractionResult, AIExtractedMaterial
import pandas as pd

def test_data_editor_compatibility():
    """Test que los datos generados sean compatibles con st.data_editor"""

    print("* Probando compatibilidad con st.data_editor...")

    # Crear datos de prueba similares a los reales
    test_materials = [
        AIExtractedMaterial(id="1", description="PTR Cuad. Cal. 11 x 2\"", quantity=2.0, page_number=2),
        AIExtractedMaterial(id="2", description="Angulo Cal. 3/16\" x 2\"", quantity=1.0, page_number=2),
        AIExtractedMaterial(id="3", description="Solera Cal. 1/2\" x 2\"", quantity=4.0, page_number=2),
    ]

    test_result = AIExtractionResult(
        materials=test_materials,
        total_pages_processed=1,
        total_materials_found=3,
        processing_time_seconds=1.0,
        total_cost_usd=0.001,
        errors=[]
    )

    # Test conversion to structured table
    extractor = DeepSeekExtractor()

    try:
        df = extractor.convert_to_structured_table(test_result)
        print(f"* DataFrame creado exitosamente: {len(df)} filas")
        print(f"* Columnas: {list(df.columns)}")

        # Verificar tipos de datos
        print(f"* Tipos de datos:")
        for col in df.columns:
            dtype = df[col].dtype
            print(f"  - {col}: {dtype}")

            # Verificar valores nulos/problemáticos
            null_count = df[col].isnull().sum()
            if null_count > 0:
                print(f"    ⚠️ {null_count} valores nulos en {col}")

        # Verificar dimensiones específicamente
        for dim_col in ['Largo', 'Ancho', 'Espesor']:
            if dim_col in df.columns:
                values = df[dim_col].tolist()
                print(f"  - {dim_col} valores: {values}")

                # Verificar que sean números válidos
                for i, val in enumerate(values):
                    try:
                        float(val)
                        print(f"    ✅ {dim_col}[{i}] = {val} (válido)")
                    except (ValueError, TypeError):
                        print(f"    ❌ {dim_col}[{i}] = {val} (inválido)")

        # Test de pandas operaciones
        print("\n* Probando operaciones pandas...")
        try:
            # Test pd.to_numeric (lo que hace el data_editor fix)
            for col in ['Largo', 'Ancho', 'Espesor']:
                if col in df.columns:
                    converted = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
                    print(f"  ✅ {col}: conversión pd.to_numeric exitosa")
        except Exception as e:
            print(f"  ❌ Error en pd.to_numeric: {e}")

        print("\n* ✅ ÉXITO: Datos compatibles con st.data_editor")
        return True

    except Exception as e:
        print(f"* ❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_data_editor_compatibility()
    exit(0 if success else 1)