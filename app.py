"""
Engineering Plans Analyzer - Main Streamlit Application
"""
import streamlit as st
import pandas as pd
from pathlib import Path
import tempfile
import os
import io
import json
from typing import List, Dict, Optional

# Import our components
from src.aggregators.report_generator import ReportGenerator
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
        page_icon=None,
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("Engineering Plans Analyzer")
    st.markdown("**Analisis inteligente de dibujos tecnicos con IA**")
    
    # Sidebar for settings
    with st.sidebar:
        st.header("Configuracion")
        
        confidence_threshold = st.slider(
            "Umbral de confianza",
            min_value=0.1,
            max_value=1.0,
            value=0.7,
            step=0.1,
            help="Nivel mínimo de confianza para aceptar extracciones"
        )
        
        show_debug = st.checkbox(
            "Mostrar información de debug",
            value=False,
            help="Mostrar detalles técnicos del procesamiento"
        )
        
        st.header("Estadísticas de Sesión")
        if 'session_stats' in st.session_state:
            stats = st.session_state.session_stats
            st.metric("PDFs procesados", stats.get('pdfs_processed', 0))
            st.metric("Páginas analizadas", stats.get('pages_analyzed', 0))
            st.metric("Materiales encontrados", stats.get('materials_found', 0))
    
    # Main content area
    tabs = st.tabs(["Análisis", "Resultados", "Reportes"])

    with tabs[0]:
        render_ai_analysis()

    with tabs[1]:
        display_results()

    with tabs[2]:
        generate_reports()


def render_ai_analysis():
    """Simple AI analysis interface"""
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
            tmp_path = tmp_file.name

        st.success(f"Archivo cargado: {uploaded_file.name} ({uploaded_file.size / 1024:.1f} KB)")

        # Analysis button
        if st.button("Analizar con IA", type="primary", width="stretch"):
            with st.spinner("Analizando con DeepSeek AI..."):
                try:
                    # Initialize DeepSeek extractor
                    extractor = DeepSeekExtractor()

                    # Extract materials
                    result = extractor.process_pdf(tmp_path)

                    # Convert to structured table with dimensions
                    df = extractor.convert_to_structured_table(result)

                    # Store results in session state (both formats for compatibility)
                    st.session_state.ai_results = result
                    st.session_state.ai_analysis_results = {
                        'ai_results': result,
                        'structured_table': df,
                        'file_name': uploaded_file.name
                    }

                    # Display results
                    st.success(f"Análisis completado! Encontrados {len(result.materials)} materiales")

                    # Show summary
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Materiales encontrados", result.total_materials_found)
                    with col2:
                        st.metric("Costo de análisis", f"${result.total_cost_usd:.4f}")
                    with col3:
                        st.metric("Tiempo de procesamiento", f"{result.processing_time_seconds:.1f}s")

                    # Display materials table
                    if result.materials:
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.subheader("Materiales Extraídos")
                        with col2:
                            if st.button("Resetear Tabla", help="Resetea la tabla si hay problemas de edición"):
                                if 'editor_data_main' in st.session_state:
                                    del st.session_state.editor_data_main
                                st.rerun()

                        # Make dimensions editable with improved state management
                        try:
                            # Initialize safe DataFrame with proper types
                            if 'editor_data_main' not in st.session_state:
                                df_safe = df.copy()
                                # Convert dimension columns to float and handle NaN/None values
                                for col in ['Largo', 'Ancho', 'Espesor']:
                                    if col in df_safe.columns:
                                        df_safe[col] = pd.to_numeric(df_safe[col], errors='coerce').fillna(0.0)
                                        # Ensure column is explicitly float type
                                        df_safe[col] = df_safe[col].astype(float)
                                st.session_state.editor_data_main = df_safe

                            # Use session state data for editor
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
                                        max_value=100.0,
                                        step=0.001
                                    )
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
                            st.dataframe(df, use_container_width=True)
                            edited_df = df
                            # Clear problematic session state
                            if 'editor_data_main' in st.session_state:
                                del st.session_state.editor_data_main

                        # Store edited data in session state
                        st.session_state.edited_materials = edited_df

                        # Export options with edited data
                        csv = edited_df.to_csv(index=False)
                        st.download_button(
                            label="Descargar CSV",
                            data=csv,
                            file_name=f"{uploaded_file.name}_materiales.csv",
                            mime="text/csv"
                        )

                except Exception as e:
                    st.error(f"Error durante el análisis: {str(e)}")
                finally:
                    # Clean up temp file
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)

# Classical analysis functions removed - using only AI analysis now


def handle_ai_analysis(show_debug: bool):
    """Handle AI-powered analysis"""
    
    st.subheader("🤖 Análisis con Inteligencia Artificial")
    
    file_info = st.session_state.uploaded_file
    
    with st.spinner("Procesando PDF con IA DeepSeek... ⏳"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        try:
            # Initialize AI extractor
            ai_extractor = DeepSeekExtractor()
            status_text.text("Inicializando extractor IA...")
            progress_bar.progress(10)
            
            # Process PDF
            status_text.text("Extrayendo materiales con IA...")
            progress_bar.progress(30)
            
            ai_results = ai_extractor.process_pdf(file_info['path'])
            progress_bar.progress(80)
            
            # Convert to structured table
            status_text.text("Generando tabla estructurada...")
            structured_table = ai_extractor.convert_to_structured_table(ai_results)
            progress_bar.progress(100)
            
            # Store results in session state
            st.session_state.ai_analysis_results = {
                'ai_results': ai_results,
                'structured_table': structured_table,
                'file_name': file_info['name']
            }
            
            status_text.empty()
            progress_bar.empty()
            
            # Display success message
            st.success("✅ Análisis con IA completado exitosamente")
            
            # Display results summary
            display_ai_results_summary(ai_results, structured_table, show_debug)
            
        except Exception as e:
            st.error(f"❌ Error en análisis con IA: {str(e)}")
            if show_debug:
                st.exception(e)


def display_ai_results_summary(ai_results, structured_table, show_debug: bool):
    """Display AI analysis results summary"""
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("📄 Páginas Procesadas", ai_results.total_pages_processed)
    
    with col2:
        st.metric("🔧 Materiales Encontrados", ai_results.total_materials_found)
    
    with col3:
        st.metric("⏱️ Tiempo (segundos)", f"{ai_results.processing_time_seconds:.1f}")
    
    with col4:
        st.metric("💰 Costo IA (USD)", f"${ai_results.total_cost_usd:.4f}")
    
    # Show errors if any
    if ai_results.errors:
        st.warning(f"⚠️ Se encontraron {len(ai_results.errors)} errores durante el procesamiento:")
        for error in ai_results.errors:
            st.write(f"• {error}")
    
    # Display extracted materials
    st.subheader("📋 Materiales Extraídos")
    
    if not structured_table.empty:
        st.dataframe(structured_table, use_container_width=True)
        
        # Download options
        st.subheader("💾 Descargar Resultados")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            csv_data = structured_table.to_csv(index=False, encoding='utf-8')
            st.download_button(
                label="📊 Descargar CSV",
                data=csv_data,
                file_name="materiales_ai_extraction.csv",
                mime="text/csv"
            )
        
        with col2:
            # Excel download
            import io
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                structured_table.to_excel(writer, sheet_name='Materiales', index=False)
            
            st.download_button(
                label="📑 Descargar Excel",
                data=buffer.getvalue(),
                file_name="materiales_ai_extraction.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        
        with col3:
            import json
            json_data = structured_table.to_json(orient='records', indent=2)
            st.download_button(
                label="🔗 Descargar JSON",
                data=json_data,
                file_name="materiales_ai_extraction.json",
                mime="application/json"
            )
    else:
        st.warning("No se encontraron materiales en el PDF")
    
    # Debug information
    if show_debug:
        with st.expander("🔍 Información de Debug"):
            st.write("**Configuración IA:**")
            st.write(f"- Modelo: deepseek-chat")
            st.write(f"- API: DeepSeek")
            st.write(f"- Costo input: $0.14/1M tokens")
            st.write(f"- Costo output: $0.28/1M tokens")
            
            st.write("**Materiales por Página:**")
            page_counts = {}
            for material in ai_results.materials:
                page_counts[material.page_number] = page_counts.get(material.page_number, 0) + 1
            
            for page, count in sorted(page_counts.items()):
                st.write(f"- Página {page}: {count} materiales")


def display_analysis_summary(results: Dict, show_debug: bool):
    """Display analysis summary and statistics"""
    
    st.subheader("Resumen del Análisis")
    
    stats = results['summary_stats']
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Grupos de Materiales", stats['total_material_groups'])
    
    with col2:
        st.metric("Cantidad Total", stats['total_quantity'])
    
    with col3:
        st.metric("Peso Estimado (lbs)", f"{stats['total_estimated_weight_lbs']:.1f}")
    
    with col4:
        st.metric("Confianza Promedio", f"{stats['average_confidence']:.1%}")
    
    # Material type distribution
    st.subheader("Distribución por Tipo de Material")
    
    if stats['material_type_distribution']:
        df_dist = pd.DataFrame(
            list(stats['material_type_distribution'].items()),
            columns=['Tipo de Material', 'Cantidad']
        )
        st.bar_chart(df_dist.set_index('Tipo de Material'))
    
    # Anomalies
    if results['anomalies']:
        st.subheader("Anomalías Detectadas")
        for anomaly in results['anomalies']:
            st.write(f"[{anomaly['severity'].upper()}] {anomaly['description']}")
    
    # Debug information
    if show_debug:
        st.subheader("Información de Debug")
        st.json(stats)


def display_results():
    """Display detailed analysis results"""

    st.header("Resultados Detallados")

    # Check for AI analysis results first
    if 'ai_analysis_results' in st.session_state:
        st.subheader("📋 Resultados de Análisis IA")
        ai_results = st.session_state.ai_analysis_results
        structured_table = ai_results['structured_table']

        if not structured_table.empty:
            # Display options
            col1, col2 = st.columns([2, 1])
            with col1:
                unit_system = st.selectbox(
                    "Unidades de dimensiones:",
                    ["Pulgadas", "Milímetros", "Metros"],
                    index=0
                )

            with col2:
                sort_by = st.selectbox(
                    "Ordenar por:",
                    ["Página", "Cantidad", "Tipo Material"],
                    index=0
                )

            # Sort the dataframe
            if sort_by == "Página":
                structured_table = structured_table.sort_values('Página')
            elif sort_by == "Cantidad":
                structured_table = structured_table.sort_values('Cantidad', ascending=False)
            elif sort_by == "Tipo Material":
                structured_table = structured_table.sort_values('Descripción')

            # Display AI results with editable dimensions
            col1, col2 = st.columns([3, 1])
            with col1:
                st.subheader(f"📊 Materiales Encontrados por IA ({len(structured_table)} materiales)")
            with col2:
                if st.button("🔄 Resetear Tabla", help="Resetea la tabla si hay problemas de edición", key="reset_results"):
                    if 'editor_data_results' in st.session_state:
                        del st.session_state.editor_data_results
                    st.rerun()

            # Make dimensions editable with improved state management
            try:
                # Initialize safe DataFrame with proper types
                if 'editor_data_results' not in st.session_state:
                    table_safe = structured_table.copy()
                    # Convert dimension columns to float and handle NaN/None values
                    for col in ['Largo', 'Ancho', 'Espesor']:
                        if col in table_safe.columns:
                            table_safe[col] = pd.to_numeric(table_safe[col], errors='coerce').fillna(0.0)
                            # Ensure column is explicitly float type
                            table_safe[col] = table_safe[col].astype(float)
                    st.session_state.editor_data_results = table_safe

                # Use session state data for editor
                edited_df = st.data_editor(
                    st.session_state.editor_data_results,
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
                            max_value=100.0,
                            step=0.001
                        )
                    },
                    use_container_width=True,
                    hide_index=True,
                    num_rows="fixed",
                    key="materials_editor_results"
                )

                # Update session state with edited data
                st.session_state.editor_data_results = edited_df

            except Exception as e:
                st.error(f"Error al mostrar la tabla editable: {str(e)}")
                # Fallback to simple dataframe
                st.dataframe(structured_table, use_container_width=True)
                edited_df = structured_table
                # Clear problematic session state
                if 'editor_data_results' in st.session_state:
                    del st.session_state.editor_data_results

            # Store edited data in session state
            st.session_state.edited_materials = edited_df

            # Export options with edited data
            st.subheader("💾 Exportar Resultados")
            col1, col2, col3 = st.columns(3)

            with col1:
                csv = edited_df.to_csv(index=False)
                st.download_button(
                    label="📊 Descargar CSV",
                    data=csv,
                    file_name=f"{ai_results['file_name']}_editado.csv",
                    mime="text/csv"
                )

            with col2:
                # Excel download
                import io
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                    edited_df.to_excel(writer, sheet_name='Materiales', index=False)

                st.download_button(
                    label="📑 Descargar Excel",
                    data=buffer.getvalue(),
                    file_name=f"{ai_results['file_name']}_editado.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

            with col3:
                import json
                json_data = edited_df.to_json(orient='records', indent=2)
                st.download_button(
                    label="🔗 Descargar JSON",
                    data=json_data,
                    file_name=f"{ai_results['file_name']}_editado.json",
                    mime="application/json"
                )
        else:
            st.warning("No se encontraron materiales en el análisis IA.")
        return

    # Fallback to traditional analysis results
    if 'analysis_results' not in st.session_state:
        st.warning("No hay resultados disponibles. Ejecuta el análisis primero.")
        return

    results = st.session_state.analysis_results
    aggregated_materials = results['aggregated_materials']

    if not aggregated_materials:
        st.warning("No se encontraron materiales en el documento.")
        return

    # Display options
    col1, col2 = st.columns([2, 1])
    with col1:
        unit_system = st.selectbox(
            "Unidades de dimensiones:",
            ["Pulgadas", "Milímetros", "Metros"],
            index=0
        )

    with col2:
        sort_by = st.selectbox(
            "Ordenar por:",
            ["Cantidad", "Espesor", "Tipo", "Confianza"],
            index=0
        )

    # Always display page breakdown
    display_page_breakdown(results['page_analyses'], unit_system)


def display_material_summary(aggregated_materials: Dict, sort_by: str):
    """Display material summary table"""
    
    data = []
    id_counter = 1
    
    for group in aggregated_materials.values():
        # Extract dimensions from the first entry if available
        espesor = 0.25  # Default thickness
        largo = 0
        ancho = 0
        
        if group.entries and hasattr(group.entries[0], 'dimensions') and group.entries[0].dimensions:
            dims = group.entries[0].dimensions
            if 'thickness' in dims:
                espesor = dims['thickness']
            elif 'width' in dims:
                espesor = dims['width']
            
            if 'length' in dims:
                largo = dims['length']
            elif 'height' in dims:
                largo = dims['height']
            
            if 'width' in dims and 'thickness' not in dims:
                ancho = dims['width']
            elif 'depth' in dims:
                ancho = dims['depth']
        
        # Use total_length from group if available
        if hasattr(group, 'total_length') and group.total_length > 0:
            largo = group.total_length
        
        # Generate ID based on material type following A01, A01M, B01 pattern
        if group.material_type == 'RB':
            material_id = f"B{id_counter:02d}"
        elif group.material_type in ['HRS', 'HSS', 'FB']:
            # Check if this needs a variant (M suffix) based on similar dimensions
            has_variant = any(
                existing_group.material_type == group.material_type and 
                abs(existing_group.entries[0].dimensions.get('thickness', 0) - 
                    group.entries[0].dimensions.get('thickness', 0)) < 0.001
                for existing_group in aggregated_materials.values() 
                if existing_group != group and existing_group.entries
            )
            
            if has_variant and group.material_type == 'HRS':
                material_id = f"A{id_counter:02d}M"
            else:
                material_id = f"A{id_counter:02d}"
        else:
            material_id = f"A{id_counter:02d}"
        
        data.append({
            'ID': material_id,
            'Tipo Material': group.material_type,
            'Descripción': group.material_description if hasattr(group, 'material_description') else group.normalized_description,
            'Cantidad': int(group.total_quantity),
            'Espesor (pulg)': round(group.thickness_inches, 3) if hasattr(group, 'thickness_inches') and group.thickness_inches else round(espesor, 3),
            'Largo (pulg)': round(group.length_inches, 2) if hasattr(group, 'length_inches') and group.length_inches else round(largo, 2),
            'Ancho (pulg)': round(group.width_inches, 2) if hasattr(group, 'width_inches') and group.width_inches else (round(ancho, 2) if ancho > 0 else None),
            'Categoría': group.measurement_category if hasattr(group, 'measurement_category') else 'N/A'
        })
        id_counter += 1
    
    df = pd.DataFrame(data)
    
    # Sort data
    sort_column_map = {
        'Cantidad': 'Cantidad',
        'Espesor': 'Espesor (pulg)',
        'Tipo': 'Tipo Material',
        'Confianza': 'Tipo Material'  # Fallback to Tipo Material since we removed confidence
    }
    
    if sort_by in sort_column_map:
        sort_col = sort_column_map[sort_by]
        if sort_col in df.columns:
            ascending = sort_by not in ['Cantidad', 'Espesor']
            df = df.sort_values(sort_col, ascending=ascending)
    
    st.dataframe(df, use_container_width=True, hide_index=True)


def display_detailed_list(aggregated_materials: Dict, sort_by: str):
    """Display detailed material list"""
    
    data = []
    for group in aggregated_materials.values():
        for entry in group.entries:
            data.append({
                'Tipo Material': group.material_type,
                'Descripción': group.material_description if hasattr(group, 'material_description') else group.normalized_description,
                'Texto Original': entry.original_text,
                'Página': entry.page_number,
                'Cantidad': entry.quantity,
                'Longitud (pulg)': round(entry.length, 3),
                'Categoría': group.measurement_category if hasattr(group, 'measurement_category') else 'N/A',
                'Confianza': f"{entry.confidence:.1%}"
            })
    
    df = pd.DataFrame(data)
    
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay datos detallados disponibles.")


def display_page_breakdown(page_analyses: List, unit_system: str = "Pulgadas"):
    """Display page-by-page breakdown with separated dimensions"""
    
    st.subheader("Análisis por Página")
    
# Removed material database initialization
    
    # Get processed materials from session state
    if 'analysis_results' in st.session_state:
        aggregated_materials = st.session_state.analysis_results.get('aggregated_materials', {})
        
        if aggregated_materials:
            # Create page-by-page material breakdown
            page_materials = _create_page_materials_breakdown(aggregated_materials)
            
            for page_num in sorted(page_materials.keys()):
                materials_in_page = page_materials[page_num]
                
                with st.expander(f"Página {page_num} - {len(materials_in_page)} materiales encontrados"):
                    # Create DataFrame with separated dimensions
                    df_data = []
                    
                    for material_info in materials_in_page:
                        # Extract separated dimensions
                        dimensions = material_info['dimensions']
                        largo_inches = _extract_dimension_value(dimensions, ['length']) 
                        ancho_inches = _extract_dimension_value(dimensions, ['width'])
                        espesor_inches = _extract_dimension_value(dimensions, ['thickness', 'gauge_thickness', 'wall_thickness'])
                        
                        # Convert only Largo and Ancho to selected unit system
                        largo_converted = convert_dimension(largo_inches, unit_system)
                        ancho_converted = convert_dimension(ancho_inches, unit_system)
                        # Keep Espesor always in inches
                        espesor_converted = espesor_inches
                        
                        # Get appropriate labels and decimal places for Largo/Ancho
                        unit_label = get_unit_label(unit_system)
                        decimal_places = get_decimal_places(unit_system)
                        
                        df_data.append({
                            'Tipo Material': material_info['material_type'],
                            'Descripción Original': material_info['original_text'],
                            'Cantidad': material_info['quantity'],
                            f'Largo ({unit_label})': round(largo_converted, decimal_places) if largo_converted else None,
                            f'Ancho ({unit_label})': round(ancho_converted, decimal_places) if ancho_converted else None, 
                            'Espesor (pulg)': round(espesor_converted, 4) if espesor_converted else None,
                            'Confianza': f"{material_info['confidence']:.1%}"
                        })
                    
                    if df_data:
                        df = pd.DataFrame(df_data)
                        st.dataframe(df, use_container_width=True, hide_index=True)
                    else:
                        st.write("No se encontraron materiales procesados en esta página.")
        else:
            st.warning("No hay materiales procesados disponibles. Ejecuta el análisis primero.")
    else:
        st.warning("No hay resultados de análisis disponibles.")


def _create_page_materials_breakdown(aggregated_materials: Dict):
    """Create breakdown of materials by page"""
    page_materials = {}
    
    for group in aggregated_materials.values():
        for entry in group.entries:
            page_num = entry.page_number
            
            if page_num not in page_materials:
                page_materials[page_num] = []
            
            page_materials[page_num].append({
                'material_type': group.material_type,
                'original_text': entry.original_text,
                'quantity': entry.quantity,
                'dimensions': entry.dimensions,
                'confidence': entry.confidence
            })
    
    return page_materials


def _extract_dimension_value(dimensions: Dict[str, float], dimension_keys: List[str]) -> float:
    """Extract dimension value from dimensions dict using priority list"""
    # First try the specific named fields
    for key in dimension_keys:
        if key in dimensions and dimensions[key] is not None:
            return dimensions[key]
    
    # If no specific fields found, try to map from generic dimension fields
    # based on the context of what we're looking for
    if not dimensions:
        return None
        
    # Special handling for different dimension types
    if 'length' in dimension_keys:
        # For length, try dimension3 (usually length in our patterns), then dimension1
        for fallback_key in ['dimension3', 'dimension1', 'length']:
            if fallback_key in dimensions and dimensions[fallback_key] is not None:
                # Skip very small values that are likely thickness/gauge
                if dimensions[fallback_key] > 1.0:  # Assume length > 1 inch
                    return dimensions[fallback_key]
    
    elif 'width' in dimension_keys:
        # For width, try dimension2 (usually width), then dimension1
        for fallback_key in ['dimension2', 'dimension1', 'width']:
            if fallback_key in dimensions and dimensions[fallback_key] is not None:
                # Skip very small values that are likely thickness
                if dimensions[fallback_key] > 0.5:  # Assume width > 0.5 inch
                    return dimensions[fallback_key]
    
    elif any(key in ['thickness', 'gauge_thickness', 'wall_thickness'] for key in dimension_keys):
        # For thickness, try specific thickness fields first, then smallest dimension
        for fallback_key in ['thickness', 'wall_thickness', 'gauge_thickness']:
            if fallback_key in dimensions and dimensions[fallback_key] is not None:
                return dimensions[fallback_key]
        
        # If no specific thickness, find the smallest dimension value
        dimension_values = []
        for key, value in dimensions.items():
            if key.startswith('dimension') and value is not None and value > 0:
                dimension_values.append(value)
        
        if dimension_values:
            return min(dimension_values)  # Smallest is likely thickness
    
    return None


def generate_reports():
    """Generate and download reports"""
    
    st.header("Generar Reportes")
    
    if 'analysis_results' not in st.session_state:
        st.warning("No hay resultados disponibles. Ejecuta el análisis primero.")
        return
    
    results = st.session_state.analysis_results
    aggregated_materials = results['aggregated_materials']
    
    if not aggregated_materials:
        st.warning("No hay materiales para generar reportes.")
        return
    
    st.subheader("Formatos Disponibles")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Generar Excel", type="primary"):
            generate_excel_report(aggregated_materials)
    
    with col2:
        if st.button("Generar CSV", type="secondary"):
            generate_csv_report(aggregated_materials)
    
    with col3:
        if st.button("Generar JSON", type="secondary"):
            generate_json_report(aggregated_materials)
    
    # Display generated reports
    if 'generated_reports' in st.session_state:
        st.subheader("Reportes Generados")
        for report in st.session_state.generated_reports:
            st.success(f"{report['type']}: {report['filename']}")


def generate_excel_report(aggregated_materials: Dict):
    """Generate Excel report"""
    try:
        report_gen = ReportGenerator()
        filepath = report_gen.generate_excel_report(aggregated_materials)
        
        # Store in session state
        if 'generated_reports' not in st.session_state:
            st.session_state.generated_reports = []
        
        st.session_state.generated_reports.append({
            'type': 'Excel',
            'filename': Path(filepath).name,
            'path': filepath
        })
        
        st.success(f"Reporte Excel generado: {Path(filepath).name}")
        
    except Exception as e:
        st.error(f"Error generando reporte Excel: {str(e)}")


def generate_csv_report(aggregated_materials: Dict):
    """Generate CSV report"""
    try:
        report_gen = ReportGenerator()
        filepath = report_gen.generate_csv_summary(aggregated_materials)
        
        if 'generated_reports' not in st.session_state:
            st.session_state.generated_reports = []
        
        st.session_state.generated_reports.append({
            'type': 'CSV',
            'filename': Path(filepath).name,
            'path': filepath
        })
        
        st.success(f"Reporte CSV generado: {Path(filepath).name}")
        
    except Exception as e:
        st.error(f"Error generando reporte CSV: {str(e)}")


def generate_json_report(aggregated_materials: Dict):
    """Generate JSON report"""
    try:
        report_gen = ReportGenerator()
        filepath = report_gen.generate_json_report(aggregated_materials)
        
        if 'generated_reports' not in st.session_state:
            st.session_state.generated_reports = []
        
        st.session_state.generated_reports.append({
            'type': 'JSON',
            'filename': Path(filepath).name,
            'path': filepath
        })
        
        st.success(f"Reporte JSON generado: {Path(filepath).name}")
        
    except Exception as e:
        st.error(f"Error generando reporte JSON: {str(e)}")


if __name__ == "__main__":
    main()