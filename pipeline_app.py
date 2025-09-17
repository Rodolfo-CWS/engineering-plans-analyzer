"""
Engineering Plans Analyzer - 5-Stage Technical Pipeline
"""
import streamlit as st
import pandas as pd
import tempfile
import os
import io
from typing import Optional, List

from src.pipeline import TableDetector, RawTranscriptor, DimensionAnalyzer, ReviewInterface, MaterialConsolidator


def main():
    """Main application with 5-stage pipeline"""
    st.set_page_config(
        page_title="Engineering Plans Analyzer - Technical Pipeline",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("Engineering Plans Analyzer")
    st.markdown("Pipeline técnico de 5 etapas para análisis de dibujos industriales")
    
    # Sidebar for navigation
    st.sidebar.title("Etapas del Pipeline")
    current_stage = st.sidebar.radio(
        "Seleccionar etapa:",
        ["1. Cargar Archivo", "2. Detectar Tablas", "3. Extraer Datos", "4. Analizar Dimensiones", "5. Revisar y Editar", "6. Consolidar Materiales"],
        index=0
    )
    
    # Initialize session state
    if 'pipeline_stage' not in st.session_state:
        st.session_state.pipeline_stage = 1
    
    # Route to appropriate stage
    if current_stage.startswith("1"):
        stage_1_file_upload()
    elif current_stage.startswith("2"):
        stage_2_table_detection()
    elif current_stage.startswith("3"):
        stage_3_raw_transcription()
    elif current_stage.startswith("4"):
        stage_4_dimension_analysis()
    elif current_stage.startswith("5"):
        stage_5_manual_review()
    elif current_stage.startswith("6"):
        stage_6_material_consolidation()


def stage_1_file_upload():
    """Stage 1: File upload and basic info"""
    st.header("Etapa 1: Cargar Archivo PDF")
    
    uploaded_file = st.file_uploader(
        "Selecciona un archivo PDF de dibujos técnicos",
        type=['pdf'],
        help="Carga archivos PDF que contengan listas de materiales"
    )
    
    if uploaded_file is not None:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(uploaded_file.read())
            temp_path = tmp_file.name
        
        # Store file info
        st.session_state.uploaded_file_path = temp_path
        st.session_state.uploaded_file_name = uploaded_file.name
        st.session_state.pipeline_stage = 2
        
        # File info
        st.success(f"Archivo cargado: {uploaded_file.name}")
        st.info(f"Tamaño: {uploaded_file.size / 1024:.1f} KB")
        
        st.info("✅ Archivo listo. Procede a la Etapa 2: Detectar Tablas")


def stage_2_table_detection():
    """Stage 2: Table detection and page analysis"""
    st.header("Etapa 2: Detección de Tablas")
    
    if 'uploaded_file_path' not in st.session_state:
        st.error("❌ Necesitas cargar un archivo en la Etapa 1")
        return
    
    if st.button("Detectar Tablas en PDF", type="primary"):
        detect_tables()
    
    # Display detection results if available
    if 'table_detection_results' in st.session_state:
        display_table_detection_results()


def detect_tables():
    """Run table detection on uploaded PDF"""
    
    file_path = st.session_state.uploaded_file_path
    
    with st.spinner("Detectando tablas en el PDF..."):
        try:
            detector = TableDetector()
            page_analyses = detector.analyze_pdf(file_path)
            
            st.session_state.table_detection_results = page_analyses
            st.session_state.pipeline_stage = 3
            
            st.success(f"✅ Detección completada: {len(page_analyses)} páginas analizadas")
            
        except Exception as e:
            st.error(f"❌ Error en detección de tablas: {str(e)}")
            with st.expander("Detalles del error"):
                st.code(str(e))


def display_table_detection_results():
    """Display table detection results"""
    
    results = st.session_state.table_detection_results
    
    st.subheader("Resultados de Detección")
    
    # Summary metrics
    total_tables = sum(len(page.detected_tables) for page in results)
    pages_with_tables = sum(1 for page in results if len(page.detected_tables) > 0)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Páginas Analizadas", len(results))
    with col2:
        st.metric("Páginas con Tablas", pages_with_tables)
    with col3:
        st.metric("Tablas Detectadas", total_tables)
    
    # Page-by-page breakdown
    st.subheader("Análisis por Página")
    
    for page_analysis in results:
        with st.expander(f"Página {page_analysis.page_number} - {len(page_analysis.detected_tables)} tablas (confianza: {page_analysis.confidence_score:.2f})"):
            
            if page_analysis.detected_tables:
                for i, table in enumerate(page_analysis.detected_tables):
                    st.write(f"**Tabla {i+1}:**")
                    st.write(f"- Método: {table.extraction_method}")
                    st.write(f"- Dimensiones: {table.row_count} filas × {table.col_count} columnas")
                    st.write(f"- Confianza: {table.confidence_score:.2f}")
                    
                    if table.sample_content:
                        st.write("- Contenido ejemplo:")
                        for sample in table.sample_content[:3]:
                            st.write(f"  • {sample}")
            else:
                st.write("No se detectaron tablas en esta página")
            
            if page_analysis.material_keywords_found:
                st.write(f"**Palabras clave encontradas:** {', '.join(page_analysis.material_keywords_found)}")
    
    if total_tables > 0:
        st.info("✅ Detección completada. Procede a la Etapa 3: Extraer Datos")


def stage_3_raw_transcription():
    """Stage 3: Raw data transcription"""
    st.header("Etapa 3: Extracción de Datos")
    
    if 'table_detection_results' not in st.session_state:
        st.error("❌ Necesitas completar la Etapa 2: Detectar Tablas")
        return
    
    if st.button("Extraer ID, Descripción y Cantidad", type="primary"):
        transcribe_raw_data()
    
    # Display transcription results if available
    if 'transcription_results' in st.session_state:
        display_transcription_results()


def transcribe_raw_data():
    """Run raw transcription on detected tables"""
    
    detection_results = st.session_state.table_detection_results
    
    with st.spinner("Extrayendo datos de las tablas..."):
        try:
            transcriptor = RawTranscriptor()
            
            # Extract detected tables from page analyses
            detected_tables = []
            for page_analysis in detection_results:
                detected_tables.extend(page_analysis.detected_tables)
            
            transcription_results = transcriptor.transcribe_tables(detected_tables)
            
            st.session_state.transcription_results = transcription_results
            st.session_state.pipeline_stage = 4
            
            total_materials = sum(len(result.materials) for result in transcription_results)
            st.success(f"✅ Extracción completada: {total_materials} materiales extraídos")
            
        except Exception as e:
            st.error(f"❌ Error en extracción de datos: {str(e)}")
            with st.expander("Detalles del error"):
                st.code(str(e))


def display_transcription_results():
    """Display raw transcription results"""
    
    results = st.session_state.transcription_results
    
    st.subheader("Datos Extraídos")
    
    # Summary metrics
    total_materials = sum(len(result.materials) for result in results)
    avg_success_rate = sum(result.success_rate for result in results) / len(results) if results else 0
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Materiales Extraídos", total_materials)
    with col2:
        st.metric("Tablas Procesadas", len(results))
    with col3:
        st.metric("Tasa de Éxito Promedio", f"{avg_success_rate:.1%}")
    
    # Show extracted materials
    if total_materials > 0:
        # Combine all materials into one dataframe
        all_materials_data = []
        
        for result in results:
            for material in result.materials:
                all_materials_data.append({
                    'ID': material.id_value,
                    'Descripción': material.description,
                    'Cantidad': material.quantity,
                    'Página': material.source_page,
                    'Tabla': material.source_table
                })
        
        df = pd.DataFrame(all_materials_data)
        st.dataframe(df, use_container_width=True)
        
        st.info("✅ Extracción completada. Procede a la Etapa 4: Analizar Dimensiones")
    else:
        st.warning("No se extrajeron materiales")


def stage_4_dimension_analysis():
    """Stage 4: Dimension analysis from descriptions"""
    st.header("Etapa 4: Análisis de Dimensiones")
    
    if 'transcription_results' not in st.session_state:
        st.error("❌ Necesitas completar la Etapa 3: Extraer Datos")
        return
    
    if st.button("Analizar Dimensiones en Descripciones", type="primary"):
        analyze_dimensions()
    
    # Display analysis results if available
    if 'dimension_analysis_results' in st.session_state:
        display_dimension_analysis_results()


def analyze_dimensions():
    """Run dimension analysis on transcribed materials"""
    
    transcription_results = st.session_state.transcription_results
    
    with st.spinner("Analizando dimensiones en las descripciones..."):
        try:
            analyzer = DimensionAnalyzer()
            analysis_results = analyzer.analyze_transcription_results(transcription_results)
            
            st.session_state.dimension_analysis_results = analysis_results
            st.session_state.pipeline_stage = 5
            
            total_analyzed = sum(result.total_processed for result in analysis_results)
            total_successful = sum(result.successful_extractions for result in analysis_results)
            
            st.success(f"✅ Análisis completado: {total_successful}/{total_analyzed} dimensiones extraídas")
            
        except Exception as e:
            st.error(f"❌ Error en análisis de dimensiones: {str(e)}")
            with st.expander("Detalles del error"):
                st.code(str(e))


def display_dimension_analysis_results():
    """Display dimension analysis results"""
    
    results = st.session_state.dimension_analysis_results
    
    st.subheader("Dimensiones Analizadas")
    
    # Summary metrics
    total_analyzed = sum(result.total_processed for result in results)
    total_successful = sum(result.successful_extractions for result in results)
    avg_extraction_rate = sum(result.extraction_rate for result in results) / len(results) if results else 0
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Materiales Analizados", total_analyzed)
    with col2:
        st.metric("Extracciones Exitosas", total_successful)
    with col3:
        st.metric("Tasa de Extracción", f"{avg_extraction_rate:.1%}")
    
    # Show analyzed materials with dimensions
    all_analyzed_data = []
    
    for result in results:
        for analyzed_material in result.analyzed_materials:
            all_analyzed_data.append({
                'ID': analyzed_material.raw_material.id_value,
                'Descripción': analyzed_material.raw_material.description,
                'Cantidad': analyzed_material.raw_material.quantity,
                'Tipo Material': analyzed_material.material_type,
                'Espesor': analyzed_material.dimensions.espesor,
                'Ancho': analyzed_material.dimensions.ancho,
                'Largo': analyzed_material.dimensions.largo,
                'Confianza Dim.': f"{analyzed_material.dimensions.confidence:.2f}",
                'Confianza Tipo': f"{analyzed_material.material_confidence:.2f}",
                'Necesita Revisión': analyzed_material.needs_review,
                'Página': analyzed_material.raw_material.source_page
            })
    
    if all_analyzed_data:
        df = pd.DataFrame(all_analyzed_data)
        st.dataframe(df, use_container_width=True)
        
        # Show materials that need review
        materials_needing_review = [item for item in all_analyzed_data if item['Necesita Revisión']]
        if materials_needing_review:
            st.warning(f"⚠️ {len(materials_needing_review)} materiales necesitan revisión manual")
        
        st.info("✅ Análisis completado. Procede a la Etapa 5: Revisar y Editar")
    else:
        st.warning("No se analizaron materiales")


def stage_5_manual_review():
    """Stage 5: Manual review and editing interface"""
    st.header("Etapa 5: Revisión Manual")
    
    if 'dimension_analysis_results' not in st.session_state:
        st.error("❌ Necesitas completar la Etapa 4: Analizar Dimensiones")
        return
    
    # Initialize review interface
    if 'review_interface' not in st.session_state:
        st.session_state.review_interface = ReviewInterface()
    
    if 'review_session' not in st.session_state:
        create_review_session()
    
    display_review_interface()


def create_review_session():
    """Create review session from analysis results"""
    
    analysis_results = st.session_state.dimension_analysis_results
    review_interface = st.session_state.review_interface
    
    with st.spinner("Creando sesión de revisión..."):
        try:
            review_session = review_interface.create_review_session(analysis_results)
            st.session_state.review_session = review_session
            
            st.success("✅ Sesión de revisión creada")
            
        except Exception as e:
            st.error(f"❌ Error creando sesión de revisión: {str(e)}")


def display_review_interface():
    """Display manual review interface"""
    
    review_session = st.session_state.review_session
    review_interface = st.session_state.review_interface
    
    # Session summary
    summary = review_interface.get_session_summary(review_session)
    
    st.subheader("Resumen de Sesión")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Materiales", summary.get('total_materials', 0))
    with col2:
        st.metric("Necesitan Revisión", summary.get('materials_needing_review', 0))
    with col3:
        st.metric("Con Dimensiones", summary.get('materials_with_dimensions', 0))
    with col4:
        st.metric("Páginas Procesadas", summary.get('pages_processed', 0))
    
    # Review options
    review_mode = st.selectbox(
        "Modo de revisión:",
        ["Ver todos los materiales", "Solo materiales que necesitan revisión"]
    )
    
    # Get appropriate dataframe
    if review_mode == "Solo materiales que necesitan revisión":
        df = review_interface.get_materials_needing_review(review_session)
        if df.empty:
            st.success("✅ No hay materiales que necesiten revisión")
            df = review_interface.get_review_dataframe(review_session)
    else:
        df = review_interface.get_review_dataframe(review_session)
    
    if not df.empty:
        st.subheader("Tabla de Materiales - Editable")
        st.info("💡 Puedes editar las dimensiones directamente en la tabla")
        
        # Editable dataframe
        edited_df = st.data_editor(
            df,
            use_container_width=True,
            column_config={
                'Espesor': st.column_config.NumberColumn('Espesor', format="%.3f"),
                'Ancho': st.column_config.NumberColumn('Ancho', format="%.3f"),
                'Largo': st.column_config.NumberColumn('Largo', format="%.3f"),
                'Cantidad': st.column_config.NumberColumn('Cantidad', format="%.0f"),
                'Necesita Revisión': st.column_config.CheckboxColumn('Necesita Revisión'),
                'Editado por Usuario': st.column_config.CheckboxColumn('Editado por Usuario'),
            },
            disabled=['ID', 'Descripción', 'Página', 'Confianza'],
            key="material_editor"
        )
        
        # Update session with changes
        if st.button("Guardar Cambios", type="primary"):
            try:
                updated_session = review_interface.update_from_dataframe(edited_df, review_session)
                st.session_state.review_session = updated_session
                st.session_state.pipeline_stage = 6
                
                st.success(f"✅ Cambios guardados. Tasa de revisión: {updated_session.review_completion_rate:.1%}")
                st.info("✅ Revisión completada. Procede a la Etapa 6: Consolidar Materiales")
                
            except Exception as e:
                st.error(f"❌ Error guardando cambios: {str(e)}")


def stage_6_material_consolidation():
    """Stage 6: Material consolidation and final report"""
    st.header("Etapa 6: Consolidación de Materiales")
    
    if 'review_session' not in st.session_state:
        st.error("❌ Necesitas completar la Etapa 5: Revisar y Editar")
        return
    
    if st.button("Consolidar Materiales", type="primary"):
        consolidate_materials()
    
    # Display consolidation results if available
    if 'consolidation_result' in st.session_state:
        display_consolidation_results()


def consolidate_materials():
    """Run material consolidation"""
    
    review_session = st.session_state.review_session
    
    with st.spinner("Consolidando materiales similares..."):
        try:
            consolidator = MaterialConsolidator()
            consolidation_result = consolidator.consolidate_materials(review_session)
            
            st.session_state.consolidation_result = consolidation_result
            st.session_state.consolidator = consolidator
            
            st.success(f"✅ Consolidación completada: {consolidation_result.original_material_count} → {consolidation_result.consolidated_material_count} materiales únicos")
            
        except Exception as e:
            st.error(f"❌ Error en consolidación: {str(e)}")
            with st.expander("Detalles del error"):
                st.code(str(e))


def display_consolidation_results():
    """Display final consolidation results and download options"""
    
    result = st.session_state.consolidation_result
    consolidator = st.session_state.consolidator
    
    st.subheader("Reporte Final de Materiales")
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Materiales Únicos", result.consolidated_material_count)
    with col2:
        st.metric("Consolidación", f"{result.consolidation_ratio:.1%}")
    with col3:
        st.metric("Cantidad Total", f"{result.total_quantity:.0f}")
    with col4:
        if result.total_length:
            st.metric("Longitud Total", f"{result.total_length:.1f}\"")
        elif result.total_area:
            st.metric("Área Total", f"{result.total_area:.1f} in²")
        else:
            st.metric("Peso Total", "N/A")
    
    # Export final report
    df_report = consolidator.export_consolidation_report(result)
    
    st.subheader("Reporte Consolidado")
    st.dataframe(df_report, use_container_width=True)
    
    # Download options
    st.subheader("Descargar Reporte Final")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # CSV download
        csv_data = df_report.to_csv(index=False, encoding='utf-8')
        st.download_button(
            label="📄 Descargar CSV",
            data=csv_data,
            file_name=f"reporte_materiales_consolidado.csv",
            mime="text/csv"
        )
    
    with col2:
        # Excel download
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df_report.to_excel(writer, sheet_name='Materiales Consolidados', index=False)
        
        st.download_button(
            label="📊 Descargar Excel",
            data=buffer.getvalue(),
            file_name=f"reporte_materiales_consolidado.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    # Summary by material type
    if result.consolidation_summary:
        with st.expander("Resumen por Tipo de Material"):
            for material_type, summary in result.consolidation_summary.items():
                st.write(f"**{material_type}:**")
                st.write(f"- {summary['count']} tipos únicos")
                st.write(f"- {summary['total_quantity']:.0f} unidades totales")
                if 'total_length' in summary:
                    st.write(f"- {summary['total_length']:.1f}\" longitud total")
                if 'total_area' in summary:
                    st.write(f"- {summary['total_area']:.1f} in² área total")
                st.write("---")
    
    st.success("🎉 Análisis técnico completo. Pipeline de 5 etapas finalizado exitosamente.")


if __name__ == "__main__":
    main()