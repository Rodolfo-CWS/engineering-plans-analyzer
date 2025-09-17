import pandas as pd

# Read the CSV and check material descriptions
df = pd.read_csv(r'C:\Users\SDS\Downloads\bmw_materials_ai_extracted.csv')

print(f"Total materials: {len(df)}")
print("\nSample material descriptions:")
for i, desc in enumerate(df['Descripción'].head(10)):
    print(f"{i+1:2d}. {desc}")

print(f"\nMaterials with dimension patterns:")
for i, desc in enumerate(df['Descripción']):
    if any(char in desc for char in ['x', 'X', '"', "'"]):
        if len(desc) < 80:  # Only show shorter ones
            print(f"  {desc}")