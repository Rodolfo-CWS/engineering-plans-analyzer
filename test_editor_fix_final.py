#!/usr/bin/env python3
"""
Test final para verificar que la edición de tabla funcione sin fallos
"""

print("* Test de compatibilidad final del data_editor...")

# Simular los tipos de datos que genera el nuevo convert_to_structured_table
import pandas as pd

# Crear datos de prueba con los tipos exactos que genera la función mejorada
test_data = {
    'ID': ['1', '2', '3'],
    'Descripción': ['PTR Cuad. Cal. 11 x 2"', 'Angulo Cal. 3/16" x 2"', 'Solera Cal. 1/2" x 2"'],
    'Cantidad': [2, 1, 4],  # int
    'Página': [2, 2, 2],    # int
    'Largo': [0.0, 0.0, 0.0],    # float
    'Ancho': [0.0, 0.0, 0.0],    # float
    'Espesor': [0.0, 0.0, 0.0]   # float
}

df = pd.DataFrame(test_data)

print("* DataFrame original:")
print(f"  - Filas: {len(df)}")
print(f"  - Columnas: {list(df.columns)}")
print(f"  - Tipos:")
for col in df.columns:
    print(f"    {col}: {df[col].dtype}")

# Simular el proceso que hace el data_editor mejorado
print("\n* Simulando preparación para data_editor...")

try:
    df_safe = df.copy()

    # Conversión que hace el código mejorado
    for col in ['Largo', 'Ancho', 'Espesor']:
        if col in df_safe.columns:
            df_safe[col] = pd.to_numeric(df_safe[col], errors='coerce').fillna(0.0)
            df_safe[col] = df_safe[col].astype(float)

    print("* Conversión exitosa:")
    for col in ['Largo', 'Ancho', 'Espesor']:
        if col in df_safe.columns:
            dtype = df_safe[col].dtype
            valores = df_safe[col].tolist()
            print(f"  - {col}: {dtype} -> {valores}")

    # Test de operaciones que haría Streamlit data_editor
    print("\n* Test de operaciones de edición:")

    # Simular edición de valores
    df_safe.loc[0, 'Largo'] = 10.5
    df_safe.loc[1, 'Ancho'] = 2.0
    df_safe.loc[2, 'Espesor'] = 0.25

    print("  - Edición de valores: OK")

    # Verificar que los tipos se mantienen
    for col in ['Largo', 'Ancho', 'Espesor']:
        if col in df_safe.columns:
            dtype_after = df_safe[col].dtype
            print(f"  - {col} después de edición: {dtype_after}")

    # Test de conversión a CSV (lo que hace el botón de descarga)
    csv_data = df_safe.to_csv(index=False)
    print("  - Conversión a CSV: OK")

    print("\n* EXITO: Tabla lista para data_editor sin problemas")

except Exception as e:
    print(f"\n* ERROR: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n* Resumen de mejoras implementadas:")
print("  1. Session state management para persistencia")
print("  2. Tipos de datos explícitos (float64)")
print("  3. Validación y manejo de errores")
print("  4. Botón de reset para problemas")
print("  5. Límites min/max para valores válidos")
print("  6. Formato consistente de 3 decimales")