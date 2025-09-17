"""
Quick start script for Engineering Plans Analyzer
"""
import subprocess
import sys
import os
from pathlib import Path


def check_dependencies():
    """Check if dependencies are installed"""
    try:
        import streamlit
        import pandas
        import fitz  # PyMuPDF
        return True
    except ImportError as e:
        print(f"Error: Dependencias faltantes: {e}")
        print("Ejecuta: python setup.py")
        return False


def main():
    """Main entry point"""
    print("Engineering Plans Analyzer")
    print("=" * 40)
    
    # Check if we're in the right directory
    if not Path("app.py").exists():
        print("Error: Ejecuta este script desde el directorio del proyecto")
        return
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Create output directory if it doesn't exist
    Path("output").mkdir(exist_ok=True)
    
    print("Iniciando aplicación Streamlit...")
    print("La aplicación se abrirá en tu navegador")
    print("Presiona Ctrl+C para detener")
    print("-" * 40)
    
    try:
        # Run Streamlit app
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.headless", "false",
            "--server.fileWatcherType", "none",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\nAplicación detenida")
    except Exception as e:
        print(f"Error ejecutando aplicación: {e}")


if __name__ == "__main__":
    main()