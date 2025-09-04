"""
Engineering Plans Analyzer - Main Streamlit Application
"""
import streamlit as st
import pandas as pd
from pathlib import Path
import tempfile
import os
from typing import List, Dict, Optional

# Import our components
from src.analyzers.pdf_analyzer import PDFAnalyzer
from src.parsers.material_parser import MaterialParser
from src.aggregators.material_aggregator import MaterialAggregator
from src.aggregators.report_generator import ReportGenerator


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
    tabs = st.tabs(["Cargar PDF", "Análisis", "Resultados", "Reportes"])
    
    with tabs[0]:
        handle_pdf_upload(confidence_threshold)
    
    with tabs[1]:
        handle_analysis(show_debug)
    
    with tabs[2]:
        display_results()
    
    with tabs[3]:
        generate_reports()


def handle_pdf_upload(confidence_threshold: float):
    """Handle PDF file upload and initial processing"""
    
    st.header("Cargar Archivo PDF")
    
    uploaded_file = st.file_uploader(
        "Selecciona un archivo PDF de dibujos técnicos",
        type=['pdf'],
        help="Carga archivos PDF que contengan listas de materiales o planos técnicos"
    )
    
    if uploaded_file is not None:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(uploaded_file.read())
            tmp_path = tmp_file.name
        
        st.success(f"Archivo cargado: {uploaded_file.name}")
        
        # Store file info in session state
        st.session_state.uploaded_file = {
            'name': uploaded_file.name,
            'path': tmp_path,
            'confidence_threshold': confidence_threshold
        }
        
        # Display file info
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"**Archivo:** {uploaded_file.name}")
            st.info(f"**Tamaño:** {uploaded_file.size / 1024:.1f} KB")
        
        with col2:
            st.info(f"**Umbral de confianza:** {confidence_threshold}")
        
        if st.button("Iniciar Análisis", type="primary"):
            st.session_state.start_analysis = True
            st.rerun()


def handle_analysis(show_debug: bool):
    """Handle PDF analysis process"""
    
    st.header("Análisis de Documento")
    
    if 'uploaded_file' not in st.session_state:
        st.warning("Primero debes cargar un archivo PDF en la pestaña 'Cargar PDF'")
        return
    
    if 'start_analysis' not in st.session_state:
        st.info("Ve a la pestaña 'Cargar PDF' y haz clic en 'Iniciar Análisis'")
        return
    
    # Run analysis
    file_info = st.session_state.uploaded_file
    
    with st.spinner("Procesando archivo PDF..."):
        try:
            results = run_pdf_analysis(
                file_info['path'], 
                file_info['confidence_threshold'],
                show_debug
            )
            
            if results:
                st.session_state.analysis_results = results
                st.success("Análisis completado exitosamente")
                
                # Update session stats
                if 'session_stats' not in st.session_state:
                    st.session_state.session_stats = {}
                
                stats = st.session_state.session_stats
                stats['pdfs_processed'] = stats.get('pdfs_processed', 0) + 1
                stats['pages_analyzed'] = len(results['page_analyses'])
                stats['materials_found'] = len(results['aggregated_materials'])
            else:
                st.error("Error durante el análisis")
                
        except Exception as e:
            st.error(f"Error: {str(e)}")
            if show_debug:
                st.exception(e)
    
    # Display analysis progress and results
    if 'analysis_results' in st.session_state:
        display_analysis_summary(st.session_state.analysis_results, show_debug)


def run_pdf_analysis(pdf_path: str, confidence_threshold: float, show_debug: bool) -> Optional[Dict]:
    """Run the complete PDF analysis pipeline"""
    
    try:
        # Step 1: PDF Analysis
        pdf_analyzer = PDFAnalyzer(confidence_threshold=confidence_threshold)
        if not pdf_analyzer.load_pdf(pdf_path):
            return None
        
        page_analyses = pdf_analyzer.analyze_all_pages()
        
        # Step 2: Material Parsing
        material_parser = MaterialParser()
        parsed_materials = []
        
        for analysis in page_analyses:
            for table in analysis.tables:
                for _, row in table.iterrows():
                    row_data = [str(cell) for cell in row.values if str(cell).strip()]
                    material = material_parser.parse_table_row(row_data)
                    if material:
                        parsed_materials.append((material, analysis.page_number))
        
        # Step 3: Aggregation
        aggregator = MaterialAggregator()
        aggregated_materials = aggregator.aggregate_materials(parsed_materials)
        
        # Step 4: Generate statistics
        summary_stats = aggregator.generate_summary_statistics(aggregated_materials)
        anomalies = aggregator.detect_anomalies(aggregated_materials)
        
        # Clean up
        pdf_analyzer.close()
        
        return {
            'page_analyses': page_analyses,
            'parsed_materials': parsed_materials,
            'aggregated_materials': aggregated_materials,
            'summary_stats': summary_stats,
            'anomalies': anomalies
        }
        
    except Exception as e:
        st.error(f"Error en análisis: {str(e)}")
        return None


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
    
    if 'analysis_results' not in st.session_state:
        st.warning("No hay resultados disponibles. Ejecuta el análisis primero.")
        return
    
    results = st.session_state.analysis_results
    aggregated_materials = results['aggregated_materials']
    
    if not aggregated_materials:
        st.warning("No se encontraron materiales en el documento.")
        return
    
    # Display options
    col1, col2 = st.columns([3, 1])
    with col1:
        view_mode = st.selectbox(
            "Vista:",
            ["Resumen por Material", "Lista Detallada", "Por Páginas"],
            index=0
        )
    
    with col2:
        sort_by = st.selectbox(
            "Ordenar por:",
            ["Cantidad", "Espesor", "Tipo", "Confianza"],
            index=0
        )
    
    # Display based on view mode
    if view_mode == "Resumen por Material":
        display_material_summary(aggregated_materials, sort_by)
    elif view_mode == "Lista Detallada":
        display_detailed_list(aggregated_materials, sort_by)
    elif view_mode == "Por Páginas":
        display_page_breakdown(results['page_analyses'])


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


def display_page_breakdown(page_analyses: List):
    """Display page-by-page breakdown with separated dimensions"""
    
    st.subheader("Análisis por Página")
    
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
                        largo = _extract_dimension_value(dimensions, ['length']) 
                        ancho = _extract_dimension_value(dimensions, ['width'])
                        espesor = _extract_dimension_value(dimensions, ['thickness', 'gauge_thickness', 'wall_thickness'])
                        
                        df_data.append({
                            'Tipo Material': material_info['material_type'],
                            'Descripción Original': material_info['original_text'],
                            'Cantidad': material_info['quantity'],
                            'Largo (pulg)': round(largo, 3) if largo else None,
                            'Ancho (pulg)': round(ancho, 3) if ancho else None, 
                            'Espesor (pulg)': round(espesor, 4) if espesor else None,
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
    for key in dimension_keys:
        if key in dimensions and dimensions[key] is not None:
            return dimensions[key]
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