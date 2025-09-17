"""
Engineering Plans Analyzer - Step-by-Step Interface
"""
import streamlit as st
import pandas as pd
import tempfile
import os
import io
from typing import Optional

from src.pipeline import TableDetector, RawTranscriptor, DimensionAnalyzer, ReviewInterface, MaterialConsolidator


def main():
    """Main application with step-by-step interface"""
    st.set_page_config(
        page_title="Engineering Plans Analyzer",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    st.title("Engineering Plans Analyzer")
    st.markdown("Análisis paso a paso de dibujos técnicos")

    # Debug mode toggle
    debug_mode = st.sidebar.checkbox("🔧 Modo Debug", help="Muestra información detallada del proceso")
    st.session_state.debug_mode = debug_mode

    # Initialize session state
    if 'current_step' not in st.session_state:
        st.session_state.current_step = 0

    # Progress indicator
    show_progress_indicator()

    # Route to current step
    if st.session_state.current_step == 0:
        step_0_file_upload()
    elif st.session_state.current_step == 1:
        step_1_detection_and_transcription()
    elif st.session_state.current_step == 2:
        step_2_dimension_analysis_and_review()
    elif st.session_state.current_step == 3:
        step_3_material_consolidation()


def show_progress_indicator():
    """Show progress indicator for current step"""

    steps = [
        "Cargar PDF",
        "Detectar y Extraer",
        "Dimensiones y Revisión",
        "Consolidación Final"
    ]

    current = st.session_state.current_step

    # Create progress bar
    progress_cols = st.columns(len(steps))

    for i, (col, step_name) in enumerate(zip(progress_cols, steps)):
        with col:
            if i < current:
                st.success(f"✅ {step_name}")
            elif i == current:
                st.info(f"🔄 {step_name}")
            else:
                st.write(f"⏳ {step_name}")

    st.divider()


def step_0_file_upload():
    """Step 0: File upload"""
    st.header("Paso 1: Cargar Archivo PDF")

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

        # File info
        st.success(f"Archivo cargado: {uploaded_file.name}")
        st.info(f"Tamaño: {uploaded_file.size / 1024:.1f} KB")

        # Proceed to next step
        if st.button("Comenzar Análisis", type="primary", use_container_width=True):
            st.session_state.current_step = 1
            st.rerun()


def step_1_detection_and_transcription():
    """Step 1: Table detection and transcription combined"""
    st.header("Paso 1: Detección de Tablas y Extracción de Datos")

    if 'uploaded_file_path' not in st.session_state:
        st.error("❌ Error: No hay archivo cargado")
        if st.button("Volver a Cargar Archivo"):
            st.session_state.current_step = 0
            st.rerun()
        return

    # Run detection and transcription if not done yet
    if 'step1_results' not in st.session_state:
        run_detection_and_transcription()

    # Display results if available
    if 'step1_results' in st.session_state:
        display_step1_results()


def run_detection_and_transcription():
    """Run table detection and transcription"""

    file_path = st.session_state.uploaded_file_path

    with st.spinner("Detectando tablas y extrayendo datos..."):
        try:
            # Stage 1: Table Detection
            detector = TableDetector()
            page_analyses = detector.analyze_pdf(file_path)

            detected_tables = []
            for page_analysis in page_analyses:
                detected_tables.extend(page_analysis.detected_tables)

            if not detected_tables:
                st.error("❌ No se detectaron tablas en el PDF")
                st.session_state.step1_error = "No se detectaron tablas válidas"
                return

            # Stage 2: Raw Transcription
            transcriptor = RawTranscriptor()
            transcription_results = transcriptor.transcribe_tables(detected_tables)

            # Combine all materials
            all_materials = []
            for result in transcription_results:
                all_materials.extend(result.materials)

            if not all_materials:
                st.error("❌ No se extrajeron materiales de las tablas")
                st.session_state.step1_error = "No se extrajeron materiales válidos"
                return

            # Store results
            st.session_state.step1_results = {
                'page_analyses': page_analyses,
                'detected_tables': detected_tables,
                'transcription_results': transcription_results,
                'all_materials': all_materials,
                'total_pages': len(page_analyses),
                'total_tables': len(detected_tables),
                'total_materials': len(all_materials)
            }

            st.success(f"✅ Extracción completada: {len(all_materials)} materiales encontrados")

        except Exception as e:
            st.error(f"❌ Error en extracción: {str(e)}")
            st.session_state.step1_error = str(e)

            with st.expander("Detalles del error"):
                st.code(str(e))
                import traceback
                st.code(traceback.format_exc())


def display_step1_results():
    """Display Step 1 results"""

    results = st.session_state.step1_results

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Páginas Procesadas", results['total_pages'])
    with col2:
        st.metric("Tablas Detectadas", results['total_tables'])
    with col3:
        st.metric("Materiales Extraídos", results['total_materials'])

    # Show extracted materials table
    st.subheader("Materiales Extraídos")

    # Create DataFrame from extracted materials
    materials_data = []
    for material in results['all_materials']:
        materials_data.append({
            'ID': material.id_value,
            'Descripción': material.description,
            'Cantidad': material.quantity if material.quantity else 1,
            'Página': material.source_page
        })

    df = pd.DataFrame(materials_data)
    st.dataframe(df, use_container_width=True)

    # Debug information
    if st.session_state.get('debug_mode', False):
        with st.expander("🔧 Debug Info: Detección"):
            st.write("**Análisis por Página:**")
            for page_analysis in results['page_analyses']:
                st.write(f"**Página {page_analysis.page_number}:**")
                st.write(f"- Tablas detectadas: {len(page_analysis.detected_tables)}")
                st.write(f"- Confianza: {page_analysis.confidence_score:.3f}")
                st.write(f"- Keywords: {page_analysis.material_keywords_found}")

                for i, table in enumerate(page_analysis.detected_tables):
                    st.write(f"  - Tabla {i}: {table.row_count}x{table.col_count} ({table.extraction_method})")
                    if table.sample_content:
                        st.write(f"    Muestra: {table.sample_content[:2]}")
                st.write("---")

            st.write("**Transcripción:**")
            for result in results['transcription_results']:
                st.write(f"- Materiales extraídos: {len(result.materials)}")
                st.write(f"- Tasa de éxito: {result.success_rate:.1%}")
                if result.warnings:
                    st.write(f"- Advertencias: {result.warnings}")
                st.write("---")

    # Show page breakdown
    with st.expander("Detalles por Página"):
        page_counts = {}
        for material in results['all_materials']:
            page = material.source_page
            page_counts[page] = page_counts.get(page, 0) + 1

        for page, count in sorted(page_counts.items()):
            st.write(f"📄 Página {page}: {count} materiales")

    # Next button
    st.divider()
    if st.button("Siguiente: Analizar Dimensiones ➡️", type="primary", use_container_width=True):
        st.session_state.current_step = 2
        st.rerun()


def step_2_dimension_analysis_and_review():
    """Step 2: Dimension analysis and manual review"""
    st.header("Paso 2: Análisis de Dimensiones y Revisión")

    if 'step1_results' not in st.session_state:
        st.error("❌ Error: Necesitas completar el Paso 1 primero")
        if st.button("Volver al Paso 1"):
            st.session_state.current_step = 1
            st.rerun()
        return

    # Run dimension analysis if not done yet
    if 'step2_results' not in st.session_state:
        run_dimension_analysis()

    # Display results if available
    if 'step2_results' in st.session_state:
        display_step2_results()


def run_dimension_analysis():
    """Run dimension analysis on transcribed materials"""

    step1_results = st.session_state.step1_results

    with st.spinner("Analizando dimensiones en las descripciones..."):
        try:
            # Run dimension analysis
            analyzer = DimensionAnalyzer()
            analysis_results = analyzer.analyze_transcription_results(step1_results['transcription_results'])

            # Create review session
            review_interface = ReviewInterface()
            review_session = review_interface.create_review_session(analysis_results)

            # Get review DataFrame
            review_df = review_interface.get_review_dataframe(review_session)

            # Store results
            st.session_state.step2_results = {
                'analysis_results': analysis_results,
                'review_interface': review_interface,
                'review_session': review_session,
                'review_df': review_df.copy(),  # Keep original for comparison
                'total_analyzed': len(review_df),
                'materials_with_dimensions': len(review_df[review_df[['Espesor', 'Ancho', 'Largo']].notna().any(axis=1)])
            }

            st.success("✅ Análisis de dimensiones completado")

        except Exception as e:
            st.error(f"❌ Error en análisis de dimensiones: {str(e)}")
            st.session_state.step2_error = str(e)

            with st.expander("Detalles del error"):
                st.code(str(e))
                import traceback
                st.code(traceback.format_exc())


def display_step2_results():
    """Display Step 2 results and allow editing"""

    results = st.session_state.step2_results

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Materiales Analizados", results['total_analyzed'])
    with col2:
        st.metric("Con Dimensiones", results['materials_with_dimensions'])
    with col3:
        extraction_rate = results['materials_with_dimensions'] / results['total_analyzed'] if results['total_analyzed'] > 0 else 0
        st.metric("Tasa de Extracción", f"{extraction_rate:.1%}")

    # Editable table for review
    st.subheader("Tabla de Materiales con Dimensiones")
    st.info("💡 Puedes editar las dimensiones directamente en la tabla")

    # Get current DataFrame (use edited version if available)
    if 'edited_df' in st.session_state:
        current_df = st.session_state.edited_df
    else:
        current_df = results['review_df']

    # Handle missing columns by adding them with None values
    required_columns = ['Espesor', 'Ancho', 'Largo', 'Cantidad', 'Necesita Revisión']
    for col in required_columns:
        if col not in current_df.columns:
            current_df[col] = None

    # Ensure columns exist and handle NaN values
    current_df = current_df.fillna('')

    # Editable dataframe with better column configuration
    try:
        edited_df = st.data_editor(
            current_df,
            use_container_width=True,
            column_config={
                'ID': st.column_config.TextColumn('ID', disabled=True),
                'Descripción': st.column_config.TextColumn('Descripción', disabled=True, width="large"),
                'Cantidad': st.column_config.NumberColumn('Cantidad', format="%.0f", min_value=0, max_value=1000),
                'Espesor': st.column_config.NumberColumn('Espesor', format="%.4f", help="Thickness in inches", min_value=0, max_value=100),
                'Ancho': st.column_config.NumberColumn('Ancho', format="%.4f", help="Width in inches", min_value=0, max_value=100),
                'Largo': st.column_config.NumberColumn('Largo', format="%.4f", help="Length in inches", min_value=0, max_value=1000),
                'Tipo': st.column_config.SelectboxColumn('Tipo', options=['PTR', 'PLACA', 'HSS', 'ANGULO', 'VIGA', 'TUBO', 'BARRA', 'SOLERA', 'FB', 'PL', 'RB', 'HRS', 'UNKNOWN']),
                'Página': st.column_config.NumberColumn('Página', disabled=True),
                'Confianza': st.column_config.TextColumn('Confianza', disabled=True),
                'Necesita Revisión': st.column_config.CheckboxColumn('Necesita Revisión'),
                'Editado por Usuario': st.column_config.CheckboxColumn('Editado por Usuario'),
                'Notas': st.column_config.TextColumn('Notas', help="Add notes here")
            },
            hide_index=True,
            key="step2_material_editor",
            height=400
        )
    except Exception as e:
        st.error(f"Error con el editor de tabla: {str(e)}")
        st.write("Tabla de solo lectura:")
        st.dataframe(current_df, use_container_width=True)
        # Use current_df as fallback
        edited_df = current_df.copy()

    # Store edited DataFrame
    st.session_state.edited_df = edited_df

    # Show materials that might need attention
    materials_needing_review = edited_df[edited_df['Necesita Revisión'] == True]
    if len(materials_needing_review) > 0:
        with st.expander(f"⚠️ {len(materials_needing_review)} materiales necesitan atención"):
            st.dataframe(materials_needing_review[['ID', 'Descripción', 'Espesor', 'Ancho', 'Largo', 'Confianza']], use_container_width=True)

    # Debug information for dimension analysis
    if st.session_state.get('debug_mode', False):
        with st.expander("🔧 Debug Info: Análisis de Dimensiones"):
            st.write("**Resultados del Análisis:**")
            for result in results['analysis_results']:
                st.write(f"- Materiales procesados: {result.total_processed}")
                st.write(f"- Extracciones exitosas: {result.successful_extractions}")
                st.write(f"- Tasa de extracción: {result.extraction_rate:.1%}")

                if result.warnings:
                    st.write(f"- Advertencias: {result.warnings}")

                st.write("**Métodos de extracción usados:**")
                extraction_methods = {}
                for material in result.analyzed_materials:
                    method = material.dimensions.extraction_method
                    extraction_methods[method] = extraction_methods.get(method, 0) + 1

                for method, count in extraction_methods.items():
                    st.write(f"  - {method}: {count} materiales")

                st.write("---")

            st.write("**Patrones de Dimensiones Probados:**")
            analyzer = DimensionAnalyzer()
            for i, pattern in enumerate(analyzer.dimension_patterns[:5]):  # Show first 5 patterns
                st.code(f"Pattern {i}: {pattern}")

            # Show sample material analysis
            if 'analysis_results' in results and results['analysis_results']:
                sample_materials = results['analysis_results'][0].analyzed_materials[:3]
                st.write("**Análisis de Muestra:**")
                for material in sample_materials:
                    st.write(f"ID: {material.raw_material.id_value}")
                    st.write(f"Descripción: {material.raw_material.description[:50]}...")
                    st.write(f"Tipo identificado: {material.material_type} (conf: {material.material_confidence:.2f})")
                    st.write(f"Dimensiones: E={material.dimensions.espesor}, A={material.dimensions.ancho}, L={material.dimensions.largo}")
                    st.write(f"Método: {material.dimensions.extraction_method}")
                    st.write("---")

    # Review completed button
    st.divider()
    col1, col2 = st.columns([1, 3])

    with col1:
        if st.button("⬅️ Volver al Paso 1"):
            st.session_state.current_step = 1
            st.rerun()

    with col2:
        if st.button("Revisado: Consolidar Materiales ➡️", type="primary", use_container_width=True):
            # Update review session with edited data
            review_interface = results['review_interface']
            updated_session = review_interface.update_from_dataframe(edited_df)
            st.session_state.step2_results['final_review_session'] = updated_session

            st.session_state.current_step = 3
            st.rerun()


def step_3_material_consolidation():
    """Step 3: Material consolidation and final report"""
    st.header("Paso 3: Consolidación de Materiales")

    if 'step2_results' not in st.session_state:
        st.error("❌ Error: Necesitas completar el Paso 2 primero")
        if st.button("Volver al Paso 2"):
            st.session_state.current_step = 2
            st.rerun()
        return

    # Run consolidation if not done yet
    if 'step3_results' not in st.session_state:
        run_material_consolidation()

    # Display results if available
    if 'step3_results' in st.session_state:
        display_step3_results()


def run_material_consolidation():
    """Run material consolidation"""

    step2_results = st.session_state.step2_results

    with st.spinner("Consolidando materiales similares..."):
        try:
            # Get final review session
            if 'final_review_session' in step2_results:
                review_session = step2_results['final_review_session']
            else:
                # Use original session if no edits were made
                review_session = step2_results['review_session']

            # Run consolidation
            consolidator = MaterialConsolidator()
            consolidation_result = consolidator.consolidate_materials(review_session)

            # Generate final report
            final_report_df = consolidator.export_consolidation_report(consolidation_result)

            # Store results
            st.session_state.step3_results = {
                'consolidation_result': consolidation_result,
                'consolidator': consolidator,
                'final_report_df': final_report_df,
                'original_count': consolidation_result.original_material_count,
                'consolidated_count': consolidation_result.consolidated_material_count,
                'consolidation_ratio': consolidation_result.consolidation_ratio
            }

            # Clean up temp file
            try:
                if 'uploaded_file_path' in st.session_state:
                    os.unlink(st.session_state.uploaded_file_path)
            except:
                pass  # Ignore cleanup errors

            st.success(f"✅ Consolidación completada: {consolidation_result.consolidated_material_count} materiales únicos")

        except Exception as e:
            st.error(f"❌ Error en consolidación: {str(e)}")
            st.session_state.step3_error = str(e)

            with st.expander("Detalles del error"):
                st.code(str(e))
                import traceback
                st.code(traceback.format_exc())


def display_step3_results():
    """Display final consolidation results"""

    results = st.session_state.step3_results
    consolidation_result = results['consolidation_result']

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Materiales Únicos", results['consolidated_count'])
    with col2:
        st.metric("Reducción", f"{results['consolidation_ratio']:.1%}")
    with col3:
        st.metric("Cantidad Total", f"{consolidation_result.total_quantity:.0f}")
    with col4:
        if consolidation_result.total_length:
            st.metric("Longitud Total", f"{consolidation_result.total_length:.1f}\"")
        elif consolidation_result.total_area:
            st.metric("Área Total", f"{consolidation_result.total_area:.1f} in²")
        else:
            st.metric("Medidas", "Consolidadas")

    # Final consolidated table
    st.subheader("📋 Reporte Final de Materiales")

    final_df = results['final_report_df']
    st.dataframe(final_df, use_container_width=True)

    # Download options
    st.subheader("📥 Descargar Resultados")

    file_name = st.session_state.get('uploaded_file_name', 'materiales').replace('.pdf', '')

    col1, col2, col3 = st.columns(3)

    with col1:
        # CSV download
        csv_data = final_df.to_csv(index=False, encoding='utf-8')
        st.download_button(
            label="📄 Descargar CSV",
            data=csv_data,
            file_name=f"materiales_consolidados_{file_name}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col2:
        # Excel download
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            final_df.to_excel(writer, sheet_name='Materiales Consolidados', index=False)

        st.download_button(
            label="📊 Descargar Excel",
            data=buffer.getvalue(),
            file_name=f"materiales_consolidados_{file_name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    with col3:
        if st.button("🔄 Nuevo Análisis", use_container_width=True):
            # Clear all session state
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    # Summary by material type
    if consolidation_result.consolidation_summary:
        with st.expander("📊 Resumen por Tipo de Material"):
            for material_type, summary in consolidation_result.consolidation_summary.items():
                st.write(f"**{material_type}:**")
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"• {summary['count']} tipos únicos")
                    st.write(f"• {summary['total_quantity']:.0f} unidades totales")
                with col2:
                    if 'total_length' in summary:
                        st.write(f"• {summary['total_length']:.1f}\" longitud total")
                    if 'total_area' in summary:
                        st.write(f"• {summary['total_area']:.1f} in² área total")
                st.write("---")

    # Navigation
    st.divider()
    if st.button("⬅️ Volver al Paso 2", use_container_width=True):
        st.session_state.current_step = 2
        st.rerun()

    st.success("🎉 Análisis completado exitosamente")


if __name__ == "__main__":
    main()