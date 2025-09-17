"""
Setup script for Engineering Plans Analyzer
"""
import subprocess
import sys
from pathlib import Path


def install_requirements():
    """Install required packages"""
    print("📦 Instalando dependencias...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✅ Dependencias instaladas correctamente")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error instalando dependencias: {e}")
        return False


def setup_directories():
    """Create necessary directories"""
    print("📁 Creando directorios...")
    
    directories = [
        "output",
        "examples",
        "tests/data",
        "logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True, parents=True)
        print(f"✅ Directorio creado: {directory}")


def check_tesseract():
    """Check if Tesseract OCR is installed"""
    print("🔍 Verificando Tesseract OCR...")
    
    try:
        subprocess.check_output(["tesseract", "--version"])
        print("✅ Tesseract OCR encontrado")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  Tesseract OCR no encontrado")
        print("📋 Para instalar Tesseract:")
        print("   Windows: Descargar desde https://github.com/UB-Mannheim/tesseract/wiki")
        print("   Linux: sudo apt-get install tesseract-ocr")
        print("   macOS: brew install tesseract")
        return False


def create_example_script():
    """Create example usage script"""
    print("📝 Creando script de ejemplo...")
    
    example_script = """#!/usr/bin/env python3
\"\"\"
Ejemplo de uso del Engineering Plans Analyzer
\"\"\"

from pathlib import Path
from src.analyzers.pdf_analyzer import PDFAnalyzer
from src.parsers.material_parser import MaterialParser
from src.aggregators.material_aggregator import MaterialAggregator
from src.aggregators.report_generator import ReportGenerator


def analyze_pdf_example(pdf_path: str):
    \"\"\"Ejemplo completo de análisis de PDF\"\"\"
    
    print(f"Analizando: {pdf_path}")
    
    # 1. Cargar y analizar PDF
    analyzer = PDFAnalyzer(confidence_threshold=0.7)
    if not analyzer.load_pdf(pdf_path):
        print("Error cargando PDF")
        return
    
    page_analyses = analyzer.analyze_all_pages()
    print(f"Páginas analizadas: {len(page_analyses)}")
    
    # 2. Parser materiales
    parser = MaterialParser()
    parsed_materials = []
    
    for analysis in page_analyses:
        for table in analysis.tables:
            for _, row in table.iterrows():
                row_data = [str(cell) for cell in row.values]
                material = parser.parse_table_row(row_data)
                if material:
                    parsed_materials.append((material, analysis.page_number))
    
    print(f"Materiales parseados: {len(parsed_materials)}")
    
    # 3. Agregar materiales
    aggregator = MaterialAggregator()
    aggregated = aggregator.aggregate_materials(parsed_materials)
    
    print(f"Grupos de materiales: {len(aggregated)}")
    
    # 4. Generar reportes
    report_gen = ReportGenerator()
    excel_path = report_gen.generate_excel_report(aggregated)
    json_path = report_gen.generate_json_report(aggregated)
    
    print(f"Reportes generados:")
    print(f"  Excel: {excel_path}")
    print(f"  JSON: {json_path}")
    
    analyzer.close()


if __name__ == "__main__":
    # Ejemplo de uso
    pdf_path = "examples/sample_drawing.pdf"  # Reemplaza con tu PDF
    
    if Path(pdf_path).exists():
        analyze_pdf_example(pdf_path)
    else:
        print(f"Archivo no encontrado: {pdf_path}")
        print("Coloca un PDF de ejemplo en la carpeta 'examples/'")
"""
    
    Path("example_usage.py").write_text(example_script, encoding='utf-8')
    print("✅ Script de ejemplo creado: example_usage.py")


def main():
    """Main setup function"""
    print("🔧 Engineering Plans Analyzer - Setup")
    print("=" * 50)
    
    # Setup directories
    setup_directories()
    
    # Install requirements
    if not install_requirements():
        print("❌ Error en la instalación. Verifica los requisitos.")
        return
    
    # Check Tesseract
    tesseract_ok = check_tesseract()
    
    # Create example script
    create_example_script()
    
    print("\n" + "=" * 50)
    print("🎉 Setup completado!")
    print("\n📋 Próximos pasos:")
    print("1. Ejecutar la aplicación: streamlit run app.py")
    print("2. O usar el script de ejemplo: python example_usage.py")
    
    if not tesseract_ok:
        print("\n⚠️  Recuerda instalar Tesseract OCR para mejor precisión")
    
    print("\n📁 Estructura creada:")
    print("  output/          - Reportes generados")
    print("  examples/        - PDFs de ejemplo")
    print("  tests/data/      - Datos de prueba")
    print("  logs/            - Archivos de log")


if __name__ == "__main__":
    main()