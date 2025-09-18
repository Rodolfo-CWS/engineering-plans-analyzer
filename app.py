"""
Engineering Plans Analyzer - AI-Powered Streamlit Application
"""
import streamlit as st
import pandas as pd
from pathlib import Path
import tempfile
import os
import io
import json
from datetime import datetime
from typing import List, Dict, Optional

# AI extractor
from src.ai_extractors.deepseek_extractor import DeepSeekExtractor


def convert_dimension(value_inches: float, target_unit: str) -> float:
    """Convert dimension from inches to target unit"""
    if value_inches is None:
        return None

    if target_unit == "Pulgadas":
        return value_inches
    elif target_unit == "Milímetros":
        return value_inches * 25.4  # 1 inch = 25.4 mm
    elif target_unit == "Metros":
        return value_inches * 0.0254  # 1 inch = 0.0254 m
    else:
        return value_inches


def get_unit_label(unit_system: str) -> str:
    """Get the unit label for display"""
    unit_map = {
        "Pulgadas": "pulg",
        "Milímetros": "mm",
        "Metros": "m"
    }
    return unit_map.get(unit_system, "pulg")


def get_decimal_places(unit_system: str) -> int:
    """Get appropriate decimal places for each unit system"""
    decimal_map = {
        "Pulgadas": 3,
        "Milímetros": 1,
        "Metros": 4
    }
    return decimal_map.get(unit_system, 3)


def main():
    st.set_page_config(
        page_title="Engineering Plans Analyzer",
        page_icon="⚙️",
        layout="wide"
    )

    st.title("⚙️ Engineering Plans Analyzer")
    st.markdown("**Análisis automático de planos técnicos con IA - DeepSeek**")

    # Sidebar with info
    with st.sidebar:
        st.header("📊 Estadísticas")
        stats = st.session_state.get('analysis_stats', {})
        if stats:
            st.metric("PDFs procesados", stats.get('pdfs_processed', 0))
            st.metric("Páginas analizadas", stats.get('pages_analyzed', 0))
            st.metric("Materiales encontrados", stats.get('materials_found', 0))

    # Main content area - AI Analysis Only
    tabs = st.tabs(["Análisis", "Resultados"])

    with tabs[0]:
        render_ai_analysis()

    with tabs[1]:
        display_results()


def render_ai_analysis():
    """AI analysis interface"""
    st.header("Análisis IA de Dibujos Técnicos")
    st.markdown("Carga un archivo PDF y analízalo automáticamente con DeepSeek AI")

    # File uploader
    uploaded_file = st.file_uploader(
        "Selecciona un archivo PDF",
        type=['pdf'],
        help="Carga archivos PDF que contengan listas de materiales o planos técnicos"
    )

    if uploaded_file is not None:
        # Save file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(uploaded_file.read())
            tmp_file_path = tmp_file.name

        st.success(f"Archivo cargado: {uploaded_file.name}")

        # Analysis button
        if st.button("🚀 Ejecutar Análisis IA", type="primary"):
            analyze_with_ai(tmp_file_path, uploaded_file.name)

        # Clean up temp file
        try:
            os.unlink(tmp_file_path)
        except:
            pass


def analyze_with_ai(file_path: str, file_name: str):
    """Execute AI analysis"""
    with st.spinner("Ejecutando análisis IA..."):
        try:
            # Initialize AI extractor
            extractor = DeepSeekExtractor()

            # Process PDF
            result = extractor.process_pdf(file_path)

            if not result.materials:
                st.warning("No se encontraron materiales en el documento.")
                return

            # Convert to structured table
            df = extractor.convert_to_structured_table(result)

            st.success(f"Análisis completado: {len(result.materials)} materiales encontrados")
            st.info(f"Costo del análisis: ${result.total_cost_usd:.4f}")
            st.info(f"Tiempo de procesamiento: {result.processing_time_seconds:.2f}s")

            # Store results in session state
            st.session_state.ai_analysis_results = {
                'ai_results': result,
                'structured_table': df,
                'file_name': file_name
            }

            # Update stats
            st.session_state.analysis_stats = {
                'pdfs_processed': st.session_state.get('analysis_stats', {}).get('pdfs_processed', 0) + 1,
                'pages_analyzed': result.total_pages_processed,
                'materials_found': result.total_materials_found
            }

            # Show results
            st.subheader("Vista Previa de Resultados")
            st.dataframe(df.head(10), use_container_width=True)

            if len(df) > 10:
                st.info(f"Mostrando los primeros 10 de {len(df)} materiales. Ve a la pestaña 'Resultados' para ver todos.")

        except Exception as e:
            st.error(f"Error durante el análisis: {str(e)}")


def display_results():
    """Display AI analysis results with editable dimensions"""
    st.header("Resultados Detallados")

    # Check for AI analysis results
    if 'ai_analysis_results' not in st.session_state:
        st.warning("No hay resultados de análisis IA disponibles. Ejecuta el análisis primero.")
        return

    ai_results = st.session_state.ai_analysis_results
    structured_table = ai_results['structured_table']

    if structured_table.empty:
        st.warning("No se encontraron materiales en el análisis IA.")
        return

    st.subheader("📋 Tabla de Materiales - Editable")
    st.markdown("**Puedes editar las dimensiones directamente en la tabla:**")

    # Prepare data for editor with session state management
    if 'editor_data_main' not in st.session_state:
        st.session_state.editor_data_main = structured_table.copy()

        # Ensure proper data types
        for col in ['Largo', 'Ancho', 'Espesor']:
            if col in st.session_state.editor_data_main.columns:
                st.session_state.editor_data_main[col] = pd.to_numeric(
                    st.session_state.editor_data_main[col], errors='coerce'
                ).fillna(0.0).astype(float)

    # Display editable table with robust error handling
    try:
        edited_df = st.data_editor(
            st.session_state.editor_data_main,
            column_config={
                "Largo": st.column_config.NumberColumn(
                    "Largo (pulg)",
                    help="Largo del material en pulgadas",
                    format="%.3f",
                    min_value=0.0,
                    max_value=1000.0,
                    step=0.001
                ),
                "Ancho": st.column_config.NumberColumn(
                    "Ancho (pulg)",
                    help="Ancho del material en pulgadas",
                    format="%.3f",
                    min_value=0.0,
                    max_value=1000.0,
                    step=0.001
                ),
                "Espesor": st.column_config.NumberColumn(
                    "Espesor (pulg)",
                    help="Espesor del material en pulgadas",
                    format="%.3f",
                    min_value=0.0,
                    max_value=1000.0,
                    step=0.001
                ),
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Descripción": st.column_config.TextColumn("Descripción", width="large"),
                "Cantidad": st.column_config.NumberColumn("Cantidad", format="%d"),
                "Página": st.column_config.NumberColumn("Página", format="%d")
            },
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            key="materials_editor_main"
        )

        # Update session state with edited data
        st.session_state.editor_data_main = edited_df

    except Exception as e:
        st.error(f"Error al mostrar la tabla editable: {str(e)}")
        # Fallback to simple dataframe
        st.dataframe(structured_table, use_container_width=True)
        edited_df = structured_table
        # Clear problematic session state
        if 'editor_data_main' in st.session_state:
            del st.session_state.editor_data_main

    # Reset button
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("🔄 Resetear Tabla"):
            st.session_state.editor_data_main = structured_table.copy()
            st.rerun()

    # Export options
    with col2:
        # Export CSV
        csv_data = edited_df.to_csv(index=False)
        timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M")
        filename = f"{timestamp}_export.csv"

        st.download_button(
            label="📥 Descargar CSV",
            data=csv_data,
            file_name=filename,
            mime="text/csv"
        )

    with col3:
        # Export JSON
        json_data = edited_df.to_json(orient='records', indent=2)
        st.download_button(
            label="📄 Descargar JSON",
            data=json_data,
            file_name=f"{timestamp}_export.json",
            mime="application/json"
        )

    # Summary statistics
    st.subheader("📊 Resumen")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Materiales", len(edited_df))
    with col2:
        st.metric("Total Cantidad", int(edited_df['Cantidad'].sum()))
    with col3:
        total_cost = ai_results['ai_results'].total_cost_usd
        st.metric("Costo Análisis", f"${total_cost:.4f}")
    with col4:
        processing_time = ai_results['ai_results'].processing_time_seconds
        st.metric("Tiempo Proc.", f"{processing_time:.2f}s")


if __name__ == "__main__":
    main()