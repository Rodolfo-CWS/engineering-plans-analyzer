"""
Basic Extraction Interface - Streamlit components for steps 1-4 of the new pipeline
"""
import streamlit as st
import pandas as pd
from typing import List, Optional, Dict

from ..analyzers.pdf_analyzer import PDFAnalyzer, PageAnalysis
from ..analyzers.description_detector import DescriptionFieldDetector, ColumnAnalysis
from ..extractors.basic_material_extractor import BasicMaterialExtractor, ExtractionResult
from ..utils.logger import get_logger

logger = get_logger(__name__)


class BasicExtractionInterface:
    """Streamlit interface for basic material extraction (steps 1-4)"""
    
    def __init__(self):
        self.pdf_analyzer = PDFAnalyzer()
        self.description_detector = DescriptionFieldDetector()
        self.material_extractor = BasicMaterialExtractor()
    
    def render_step1_pdf_analysis(self):
        """Step 1: PDF upload and page analysis"""
        st.header("Paso 1: Análisis de PDF")
        
        uploaded_file = st.file_uploader(
            "Cargar dibujo técnico (PDF)",
            type=['pdf'],
            help="Selecciona un archivo PDF con listas de materiales"
        )
        
        if uploaded_file is not None:
            if st.button("Analizar PDF"):
                with st.spinner("Analizando PDF..."):
                    # Use a better temporary file approach
                    import tempfile
                    import os
                    
                    # Create temporary file in a more controlled way
                    temp_dir = tempfile.gettempdir()
                    temp_name = f"pdf_analysis_{hash(uploaded_file.name)}_{os.getpid()}.pdf"
                    temp_path = os.path.join(temp_dir, temp_name)
                    
                    # Write file
                    with open(temp_path, 'wb') as f:
                        f.write(uploaded_file.getvalue())
                    
                    try:
                        # Load and analyze PDF
                        success = self.pdf_analyzer.load_pdf(temp_path)
                        if success:
                            page_analyses = self.pdf_analyzer.analyze_all_pages()
                            
                            # Close the PDF analyzer first to release file handles
                            self.pdf_analyzer.close()
                            
                            # Store in session state
                            st.session_state['pdf_analyses'] = page_analyses
                            st.session_state['pdf_name'] = uploaded_file.name
                            
                            st.success(f"PDF analizado exitosamente: {len(page_analyses)} páginas con tablas de materiales")
                            
                            # Display results
                            self._display_page_analysis_results(page_analyses)
                        else:
                            st.error("Error al cargar el PDF")
                            self.pdf_analyzer.close()
                    except Exception as e:
                        st.error(f"Error durante el análisis: {str(e)}")
                        self.pdf_analyzer.close()
                    finally:
                        # Clean up temp file with better error handling
                        if os.path.exists(temp_path):
                            try:
                                os.unlink(temp_path)
                            except (PermissionError, OSError) as e:
                                # File might still be in use - try once more after short delay
                                import time
                                time.sleep(0.5)
                                try:
                                    os.unlink(temp_path)
                                except (PermissionError, OSError):
                                    # Windows will eventually clean it up
                                    pass
    
    def render_step2_description_detection(self):
        """Step 2: Description field detection"""
        st.header("Paso 2: Identificación del Campo Descripción")
        
        if 'pdf_analyses' not in st.session_state:
            st.info("Primero analiza un PDF en el Paso 1")
            return
        
        page_analyses = st.session_state['pdf_analyses']
        
        # Select page to work with
        page_options = [f"Página {analysis.page_number}" for analysis in page_analyses]
        selected_page_idx = st.selectbox("Seleccionar página:", range(len(page_options)), 
                                       format_func=lambda x: page_options[x])
        
        if selected_page_idx is not None:
            selected_analysis = page_analyses[selected_page_idx]
            
            if not selected_analysis.tables:
                st.warning(f"No se encontraron tablas en la página {selected_analysis.page_number}")
                return
            
            # Select table from page
            table_options = [f"Tabla {i+1} ({len(table)} filas × {len(table.columns)} columnas)" 
                           for i, table in enumerate(selected_analysis.tables)]
            selected_table_idx = st.selectbox("Seleccionar tabla:", range(len(table_options)),
                                            format_func=lambda x: table_options[x])
            
            if selected_table_idx is not None:
                selected_table = selected_analysis.tables[selected_table_idx]
                
                # Show original table
                st.subheader("Tabla Original")
                st.dataframe(selected_table)
                
                # Show simplified preview with just ID and potential descriptions
                if len(selected_table.columns) >= 2:
                    st.subheader("Vista Previa: ID + Posibles Descripciones")
                    
                    # Show first column (ID) and a few potential description columns
                    preview_df = pd.DataFrame()
                    preview_df['ID (Col 0)'] = selected_table.iloc[:, 0]
                    
                    # Show up to 3 columns that might be descriptions
                    for i in range(1, min(4, len(selected_table.columns))):
                        col_name = f'Posible Desc (Col {i})'
                        preview_df[col_name] = selected_table.iloc[:, i]
                    
                    st.dataframe(preview_df.head(10), use_container_width=True)
                    st.caption("Esta es solo una vista previa. En el paso siguiente se extraerán solo ID y Descripción.")
                
                # Auto-detect description column
                if st.button("Detectar Columna Descripción"):
                    with st.spinner("Detectando columna descripción..."):
                        suggestions = self.description_detector.get_column_suggestions(selected_table, top_n=3)
                        
                        st.session_state['description_suggestions'] = suggestions
                        st.session_state['selected_table'] = selected_table
                        st.session_state['selected_page'] = selected_analysis.page_number
                        st.session_state['selected_table_idx'] = selected_table_idx
                
                # Show suggestions if available
                if 'description_suggestions' in st.session_state:
                    self._display_description_suggestions(st.session_state['description_suggestions'])
    
    def render_step3_4_basic_extraction(self):
        """Steps 3-4: Basic extraction and structured table creation"""
        st.header("Pasos 3-4: Extracción Básica")
        
        if 'description_suggestions' not in st.session_state:
            st.info("Primero completa el Paso 2")
            return
        
        suggestions = st.session_state['description_suggestions']
        selected_table = st.session_state['selected_table']
        
        # Let user confirm or override description column
        st.subheader("Confirmar Columna Descripción")
        
        column_options = [f"Columna {i}: '{col}'" for i, col in enumerate(selected_table.columns)]
        
        # Default to best suggestion
        default_choice = suggestions[0].column_index if suggestions else 0
        
        description_column_idx = st.selectbox(
            "Columna de descripción:",
            range(len(selected_table.columns)),
            index=default_choice,
            format_func=lambda x: column_options[x],
            help="Selecciona la columna que contiene las descripciones de materiales"
        )
        
        if st.button("Extraer Información Básica"):
            with st.spinner("Extrayendo información básica..."):
                try:
                    # Perform basic extraction
                    extraction_result = self.material_extractor.extract_basic_materials(
                        selected_table, 
                        user_description_column=description_column_idx
                    )
                    
                    # Store results
                    st.session_state['extraction_result'] = extraction_result
                    
                    # Create structured table
                    structured_table = self.material_extractor.create_structured_table(extraction_result)
                    st.session_state['structured_table'] = structured_table
                    
                    st.success(f"Extracción completada: {len(extraction_result.entries)} materiales extraídos")
                    
                    # Display results - show simplified extraction first
                    self._display_basic_extraction_results(extraction_result)
                    
                    # Show full structured table
                    st.subheader("📋 Tabla Final Estructurada")
                    st.info("Esta es la tabla pre-hecha que se usará en los siguientes pasos. Las columnas Largo, Ancho y Espesor se llenarán con IA posteriormente.")
                    st.dataframe(structured_table, use_container_width=True)
                    
                except Exception as e:
                    st.error(f"Error en la extracción: {str(e)}")
                    logger.error(f"Extraction error: {e}")
    
    def _display_page_analysis_results(self, page_analyses: List[PageAnalysis]):
        """Display PDF page analysis results"""
        st.subheader("Páginas con Listas de Materiales")
        
        # Add page comparison tool
        if len(page_analyses) > 1:
            st.info("💡 **Tip para Debug**: Usa las herramientas '🔍 Inspección Raw' y '🧪 Test Extracción' en cada página para comparar qué es diferente en la página 4.")
            
            # Add debug mode toggle
            debug_mode = st.checkbox(
                "🚨 Modo Debug Avanzado", 
                value=False,
                help="Muestra TODAS las tablas detectadas, incluso las filtradas"
            )
            
            if debug_mode:
                st.warning("⚠️ Modo Debug: Se mostrarán todas las tablas detectadas, incluso las que normalmente se filtran.")
        
        for analysis in page_analyses:
            # Color code based on confidence
            confidence_emoji = "🟢" if analysis.confidence_score > 0.7 else "🟡" if analysis.confidence_score > 0.4 else "🔴"
            
            with st.expander(f"{confidence_emoji} Página {analysis.page_number} - {analysis.table_count} tabla(s) - Confianza: {analysis.confidence_score:.2f}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Tablas encontradas:** {analysis.table_count}")
                    st.write(f"**Confianza:** {analysis.confidence_score:.3f}")
                    st.write(f"**Tiene tablas:** {'✅' if analysis.has_tables else '❌'}")
                
                with col2:
                    st.write(f"**Palabras:** {analysis.metadata.get('word_count', 'N/A')}")
                    st.write(f"**Líneas:** {analysis.metadata.get('line_count', 'N/A')}")
                    st.write(f"**Método extracción:** {analysis.metadata.get('extraction_method', 'N/A')}")
                
                if analysis.tables:
                    st.write("---")
                    for i, table in enumerate(analysis.tables):
                        table_emoji = "📊" if len(table) > 3 else "⚠️"
                        st.write(f"{table_emoji} **Tabla {i+1}:** {len(table)} filas × {len(table.columns)} columnas")
                        
                        # Show table quality indicators
                        if len(table) == 0:
                            st.warning("⚠️ Tabla vacía")
                        elif len(table) < 3:
                            st.warning("⚠️ Muy pocas filas - posible problema de extracción")
                        
                        # Show column headers if available
                        if hasattr(table, 'columns') and len(table.columns) > 0:
                            headers = [str(col) for col in table.columns[:5]]  # First 5 headers
                            st.write(f"   📋 **Columnas:** {', '.join(headers)}")
                        
                        with st.expander(f"Ver Tabla {i+1} completa"):
                            st.dataframe(table.head(20))  # Show more rows for debugging
                            
                            # Show data quality info
                            if not table.empty:
                                empty_cells = table.isna().sum().sum()
                                total_cells = len(table) * len(table.columns)
                                empty_ratio = empty_cells / total_cells if total_cells > 0 else 0
                                st.write(f"**Calidad de datos:** {empty_ratio:.1%} células vacías")
                                
                                # Add raw data inspection for debugging
                                with st.expander(f"🔍 Inspección Raw - Tabla {i+1}"):
                                    st.write("**Primeras 3 filas - datos crudos:**")
                                    for row_idx in range(min(3, len(table))):
                                        st.write(f"**Fila {row_idx}:**")
                                        row_data = table.iloc[row_idx]
                                        for col_idx, value in enumerate(row_data):
                                            st.write(f"  Col {col_idx}: `{repr(value)}` (tipo: {type(value).__name__})")
                                        st.write("---")
                                    
                                    # Show column types and info
                                    st.write("**Información de Columnas:**")
                                    for i, col in enumerate(table.columns):
                                        unique_vals = table.iloc[:, i].dropna().unique()[:3]
                                        st.write(f"Col {i} '{col}': {len(unique_vals)} valores únicos, ejemplos: {list(unique_vals)}")
                                        
                            # Quick extraction test
                            with st.expander(f"🧪 Test Extracción - Tabla {i+1}"):
                                if st.button(f"Probar Extracción Tabla {i+1}", key=f"test_extract_{analysis.page_number}_{i}"):
                                    self._test_table_extraction(table, analysis.page_number, i+1)
                else:
                    st.warning("⚠️ No se pudieron extraer tablas de esta página")
    
    def _display_description_suggestions(self, suggestions: List[ColumnAnalysis]):
        """Display description column suggestions"""
        st.subheader("Sugerencias de Columna Descripción")
        
        for i, suggestion in enumerate(suggestions):
            confidence_color = "🟢" if suggestion.confidence > 0.7 else "🟡" if suggestion.confidence > 0.4 else "🔴"
            
            st.write(f"{confidence_color} **Opción {i+1}:** Columna {suggestion.column_index} - '{suggestion.column_name}'")
            st.write(f"   • Confianza: {suggestion.confidence:.3f}")
            st.write(f"   • Longitud promedio: {suggestion.avg_length:.1f} caracteres")
            st.write(f"   • Palabras clave materiales: {suggestion.material_keywords}")
            
            if suggestion.sample_values:
                st.write(f"   • Ejemplos: {', '.join(suggestion.sample_values[:2])}")
    
    def _display_basic_extraction_results(self, extraction_result: ExtractionResult):
        """Display basic extraction results focusing on ID and Description only"""
        
        # Show extraction metadata
        st.subheader("✅ Resultados de Extracción Básica")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Filas procesadas", extraction_result.extraction_metadata['total_rows'])
        with col2:
            st.metric("Materiales extraídos", extraction_result.extraction_metadata['extracted_entries'])
        with col3:
            success_rate = extraction_result.extraction_metadata['success_rate'] * 100
            st.metric("Tasa de éxito", f"{success_rate:.1f}%")
        
        # Show duplicate descriptions warning
        if extraction_result.duplicate_descriptions:
            st.warning("⚠️ Descripciones duplicadas detectadas:")
            for desc, row_indices in extraction_result.duplicate_descriptions:
                st.write(f"• '{desc}' (filas: {', '.join(map(str, row_indices))})")
        
        # Show simplified extraction: ID + Description only
        st.subheader("🎯 Extracción: ID + Descripción")
        st.info("Esta es la información básica extraída. Solo ID y Descripción por ahora.")
        
        # Create simplified table with only ID and Description
        basic_data = []
        for entry in extraction_result.entries:
            basic_data.append({
                'ID': entry.id_value,
                'Descripción': entry.description
            })
        
        basic_df = pd.DataFrame(basic_data)
        st.dataframe(basic_df, use_container_width=True)
        
        # Show extraction issues if any
        issues = extraction_result.extraction_metadata.get('extraction_issues', [])
        if issues:
            with st.expander(f"⚠️ Problemas de Extracción ({len(issues)} filas)"):
                st.warning("Estas filas no se pudieron extraer:")
                for issue in issues:
                    st.write(f"• {issue}")

        # Show individual entries in expandable format
        with st.expander("Ver detalles de cada entrada extraída"):
            for i, entry in enumerate(extraction_result.entries):
                st.write(f"**{i+1}. ID: `{entry.id_value}`**")
                st.write(f"   📝 **Descripción:** {entry.description}")
                if entry.quantity:
                    st.write(f"   🔢 **Cantidad detectada:** {entry.quantity}")
                st.write("   ---")
    
    def _display_full_extraction_results(self, extraction_result: ExtractionResult, structured_table: pd.DataFrame):
        """Display complete extraction results with structured table"""
        
        # Show structured table
        st.subheader("📋 Tabla Final Estructurada")
        st.info("Esta es la tabla pre-hecha completa. Las columnas Largo, Ancho y Espesor se llenarán en el siguiente paso con IA.")
        
        st.dataframe(structured_table, use_container_width=True)
        
        # Download option
        if st.button("Descargar Tabla Básica (CSV)"):
            csv = structured_table.to_csv(index=False, encoding='utf-8')
            st.download_button(
                label="Descargar CSV",
                data=csv,
                file_name="tabla_basica_materiales.csv",
                mime="text/csv"
            )
    
    def _test_table_extraction(self, table: pd.DataFrame, page_number: int, table_number: int):
        """Test extraction on a specific table to debug issues"""
        st.write(f"🧪 **Probando extracción en Página {page_number}, Tabla {table_number}**")
        
        try:
            # Test description detection
            suggestions = self.description_detector.get_column_suggestions(table, top_n=2)
            
            st.write("**Detección de Descripción:**")
            if suggestions:
                for i, suggestion in enumerate(suggestions):
                    st.write(f"  Opción {i+1}: Col {suggestion.column_index} '{suggestion.column_name}' - Confianza: {suggestion.confidence:.3f}")
                
                # Test basic extraction with best suggestion
                best_desc_col = suggestions[0].column_index
                st.write(f"**Usando columna {best_desc_col} para descripción**")
                
                extraction_result = self.material_extractor.extract_basic_materials(table, best_desc_col)
                
                st.write(f"**Resultados:**")
                st.write(f"- Filas procesadas: {extraction_result.extraction_metadata['total_rows']}")
                st.write(f"- Materiales extraídos: {extraction_result.extraction_metadata['extracted_entries']}")
                st.write(f"- Tasa de éxito: {extraction_result.extraction_metadata['success_rate']:.1%}")
                
                # Show issues
                issues = extraction_result.extraction_metadata.get('extraction_issues', [])
                if issues:
                    st.write("**⚠️ Problemas encontrados:**")
                    for issue in issues[:5]:  # Show first 5 issues
                        st.write(f"  • {issue}")
                
                # Show first few extracted entries
                if extraction_result.entries:
                    st.write("**✅ Primeras extracciones exitosas:**")
                    for entry in extraction_result.entries[:3]:
                        st.write(f"  • ID: `{entry.id_value}` → `{entry.description[:50]}...`")
                else:
                    st.error("❌ No se extrajeron materiales de esta tabla")
                    
            else:
                st.error("❌ No se pudieron detectar columnas de descripción")
                
        except Exception as e:
            st.error(f"❌ Error durante la prueba: {str(e)}")
            import traceback
            with st.expander("Ver traceback completo"):
                st.code(traceback.format_exc())


def render_basic_extraction_flow():
    """Main function to render the basic extraction flow"""
    st.title("Nuevo Flujo de Extracción - Pasos 1-4")
    
    interface = BasicExtractionInterface()
    
    # Create tabs for each step
    tabs = st.tabs(["Paso 1: Análisis PDF", "Paso 2: Detectar Descripción", "Pasos 3-4: Extracción Básica"])
    
    with tabs[0]:
        interface.render_step1_pdf_analysis()
    
    with tabs[1]:
        interface.render_step2_description_detection()
    
    with tabs[2]:
        interface.render_step3_4_basic_extraction()