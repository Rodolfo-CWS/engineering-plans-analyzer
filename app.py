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
import re
from datetime import datetime
from typing import List, Dict, Optional
from collections import defaultdict

# AI extractor
from src.ai_extractors.deepseek_extractor import DeepSeekExtractor

# Multi-unit formatter
from src.utils.multi_unit_formatter import MultiUnitFormatter


def convert_dimension(value_inches: float, target_unit: str) -> float:
    """Convert dimension from inches to target unit"""
    if value_inches is None:
        return None

    if target_unit == "Pulgadas":
        return value_inches
    elif target_unit == "Milímetros":
        return value_inches * 25.4  # 1 inch = 25.4 mm
    elif target_unit == "Centímetros":
        return value_inches * 2.54  # 1 inch = 2.54 cm
    elif target_unit == "Metros":
        return value_inches * 0.0254  # 1 inch = 0.0254 m
    else:
        return value_inches


def get_unit_label(unit_system: str) -> str:
    """Get the unit label for display"""
    unit_map = {
        "Pulgadas": "pulg",
        "Milímetros": "mm",
        "Centímetros": "cm",
        "Metros": "m"
    }
    return unit_map.get(unit_system, "pulg")


def convert_mm_to_unit(value_mm: float, unit_label: str) -> float:
    """Convert millimeter value to target unit"""
    if unit_label == "m":
        return value_mm / 1000
    elif unit_label == "pulg":
        return value_mm / 25.4
    elif unit_label == "cm":
        return value_mm / 10
    else:
        return value_mm  # Return as-is for mm or unknown units


def convert_mm2_to_unit(value_mm2: float, unit_label: str) -> float:
    """Convert square millimeter value to target unit"""
    if unit_label == "m":
        return value_mm2 / 1000000  # mm² to m²
    elif unit_label == "pulg":
        return value_mm2 / 645.16  # mm² to in²
    elif unit_label == "cm":
        return value_mm2 / 100  # mm² to cm²
    else:
        return value_mm2  # Return as-is for mm² or unknown units


def get_decimal_places(unit_system: str) -> int:
    """Get appropriate decimal places for each unit system"""
    decimal_map = {
        "Pulgadas": 3,
        "Milímetros": 1,
        "Centímetros": 2,
        "Metros": 4
    }
    return decimal_map.get(unit_system, 3)


def generate_materials_totals_summary(df: pd.DataFrame, unit_system: str) -> Dict:
    """Generate detailed materials totals summary with shopping list format"""
    import re

    # Group materials by specific material specifications
    material_groups = defaultdict(lambda: {"items": [], "total_qty": 0, "unique_specs": set(), "total_length": 0, "total_area": 0, "breakdown_details": []})

    unit_label = get_unit_label(unit_system)

    # Try different column name possibilities
    possible_desc_columns = ['Descripcion', 'Descripción', 'Description', 'DESCRIPCION', 'descripcion']
    desc_column = None

    for col in possible_desc_columns:
        if col in df.columns:
            desc_column = col
            break

    for _, row in df.iterrows():
        # Use the correct description column
        if desc_column:
            description = str(row.get(desc_column, '')).upper()
        else:
            description = str(row.get('Descripcion', '')).upper()
        qty = row.get('Cantidad', 0)
        largo = row.get('Largo', 0) or 0
        ancho = row.get('Ancho', 0) or 0
        espesor = row.get('Espesor', 0) or 0
        tipo_material = row.get('Tipo_Material', 'DESCONOCIDO')

        # Create material key for grouping by specifications
        if "PTR" in description:
            # Extract PTR specifications - handle formats like "1-1/2"" VDE

            # Try different patterns for PTR - handle real format like "PTR 1-1/2" VDE"
            ptr_match = re.search(r'PTR\s+(\d+(?:-\d+)?/\d+)"', description)
            if not ptr_match:
                # Try pattern without quotes
                ptr_match = re.search(r'PTR\s+(\d+(?:-\d+)?/\d+)', description)

            if ptr_match:
                spec = ptr_match.group(1)
                # Get additional specs like VDE
                if "VDE" in description:
                    group = f"PTR {spec} VDE"
                else:
                    cal_match = re.search(r'CAL\.?\s*(\d+)', description)
                    if cal_match:
                        group = f"PTR {spec} CAL.{cal_match.group(1)}"
                    else:
                        group = f"PTR {spec}"
            else:
                # Fallback - use full description for debugging
                group = f"PTR GENERAL ({description[:30]}...)"
        elif "TUBO" in description:
            # Extract TUBO specifications - handle formats like "TUBO 1-1/4" CED.30"
            tubo_match = re.search(r'TUBO\s+(\d+(?:-\d+)?/\d+)"', description)
            if tubo_match:
                spec = tubo_match.group(1)
                ced_match = re.search(r'CED\.?(\d+)', description)
                ced_spec = f" CED.{ced_match.group(1)}" if ced_match else ""
                group = f"TUBO {spec}{ced_spec}"
            else:
                group = f"TUBO GENERAL ({description[:30]}...)"
        elif "ANGULO" in description:
            # Extract ANGULO specifications - handle formats like "ANGULO 3/16" x 1-1/2""
            angulo_match = re.search(r'ANGULO\s+(\d+/\d+)"\s*[Xx]\s*(\d+(?:-\d+)?/\d+)"', description)
            if angulo_match:
                spec1 = angulo_match.group(1)
                spec2 = angulo_match.group(2)
                group = f"ANGULO {spec1} x {spec2}"
            else:
                group = f"ANGULO GENERAL ({description[:30]}...)"
        elif "PLACA" in description:
            # Extract PLACA specifications - handle formats like "PLACA 1/4""
            placa_match = re.search(r'PLACA\s+(\d+/\d+)"', description)
            if placa_match:
                spec = placa_match.group(1)
                group = f"PLACA {spec}"
            else:
                group = f"PLACA GENERAL ({description[:30]}...)"
        elif "LAMINA" in description:
            # Extract LAMINA specifications - handle CAL.16 format
            cal_match = re.search(r'CAL\.(\d+)', description)
            if cal_match:
                group = f"LAMINA CAL.{cal_match.group(1)}"
            else:
                group = f"LAMINA GENERAL ({description[:30]}...)"
        elif "SOLERA" in description:
            # Extract SOLERA specifications - handle formats like "SOLERA EPDM 1/4" X 4""
            solera_match = re.search(r'SOLERA\s+(?:EPDM\s+)?(\d+/\d+)"\s*[Xx]\s*(\d+)"', description)
            if solera_match:
                spec1 = solera_match.group(1)
                spec2 = solera_match.group(2)
                group = f"SOLERA {spec1} X {spec2}"
            else:
                group = f"SOLERA GENERAL ({description[:30]}...)"
        elif "EVA FOAM" in description:
            group = "EVA FOAM COLOR NEGRO"
        elif "STACKING CAP" in description:
            group = "STACKING CAP ESPECIFICO"
        elif "CANAL" in description:
            group = "CANAL FORMADO"
        elif "ANGULO" in description:
            group = "ANGULO FORMADO"
        else:
            group = tipo_material if tipo_material != 'DESCONOCIDO' else "OTROS"

        # Calculate totals
        if largo > 0 and qty > 0:
            total_length = largo * qty
            material_groups[group]["total_length"] += total_length

        if largo > 0 and ancho > 0 and qty > 0:
            total_area = largo * ancho * qty
            material_groups[group]["total_area"] += total_area

        material_groups[group]["total_qty"] += qty

        # Create breakdown detail string - store individual item breakdowns
        material_groups[group]["breakdown_details"].append({
            "qty": qty,
            "largo": largo,
            "ancho": ancho,
            "description": description
        })

        material_groups[group]["items"].append({
            "descripcion": description,
            "cantidad": qty,
            "largo": largo,
            "ancho": ancho,
            "espesor": espesor,
            "subtotal_length": largo * qty if largo > 0 else 0,
            "subtotal_area": largo * ancho * qty if (largo > 0 and ancho > 0) else 0
        })
        material_groups[group]["unique_specs"].add(description)

    return material_groups


def display_detailed_totals_summary(df: pd.DataFrame, unit_system: str):
    """Display detailed totals summary section"""

    st.subheader("Resumen Detallado de Totales")
    st.markdown("---")

    material_groups = generate_materials_totals_summary(df, unit_system)
    unit_label = get_unit_label(unit_system)
    decimal_places = get_decimal_places(unit_system)

    if not material_groups:
        st.info("No hay datos suficientes para generar el resumen de totales.")
        return

    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["Lista de Compras", "Por Tipo de Material", "Totales Generales", "Detalle Completo"])

    with tab1:
        st.markdown("### Lista de Materiales para Compras")

        # Create shopping list table
        shopping_data = []

        for group_name, group_data in sorted(material_groups.items()):
            # Calculate total quantity needed
            total_qty = group_data['total_qty']
            total_length = group_data['total_length']
            total_area = group_data['total_area']

            # Create desglose (breakdown) string
            desglose_parts = []

            # Group by similar length specifications for cleaner breakdown
            for detail in group_data['breakdown_details']:
                qty = detail['qty']
                largo = detail['largo']
                ancho = detail['ancho']
                description = detail['description']

                # Determine if this is an area material based on material type
                is_area_material = any(area_type in description for area_type in ["PLACA", "LAMINA"])

                if largo > 0 and ancho > 0 and is_area_material:
                    # Area material (PLACA, LAMINA only) - show dimensions
                    largo_converted = convert_mm_to_unit(largo, unit_label)
                    ancho_converted = convert_mm_to_unit(ancho, unit_label)
                    desglose_parts.append(f"{qty} pcs × {largo_converted:.3f}×{ancho_converted:.3f}{unit_label}")
                elif largo > 0:
                    # Linear material (PTR, ANGULO, SOLERA, TUBO, etc.) - show length only
                    largo_converted = convert_mm_to_unit(largo, unit_label)
                    desglose_parts.append(f"{qty} pcs × {largo_converted:.3f}{unit_label}")
                else:
                    desglose_parts.append(f"{qty} pcs")

            desglose = " + ".join(desglose_parts)

            # Determine quantity format - show both pieces and UDM (units of measure)
            if total_length > 0:
                # Convert from mm to target unit (assuming AI input is always in mm for linear materials)
                if unit_label == "m" and total_length > 10:  # Convert mm to meters
                    total_length_converted = total_length / 1000
                    cantidad_total = f"{total_qty} pcs | {total_length_converted:.{decimal_places}f} m"
                elif unit_label == "pulg" and total_length > 50:  # Convert mm to inches (1 inch = 25.4 mm)
                    total_length_converted = total_length / 25.4
                    cantidad_total = f"{total_qty} pcs | {total_length_converted:.{decimal_places}f} pulg"
                elif unit_label == "cm" and total_length > 5:  # Convert mm to cm
                    total_length_converted = total_length / 10
                    cantidad_total = f"{total_qty} pcs | {total_length_converted:.{decimal_places}f} cm"
                else:
                    cantidad_total = f"{total_qty} pcs | {total_length:.{decimal_places}f} {unit_label}"
            elif total_area > 0:
                # Convert area from mm² to target unit
                if unit_label == "m" and total_area > 1:  # Convert mm² to m²
                    total_area_converted = total_area / 1000000
                    cantidad_total = f"{total_qty} pcs | {total_area_converted:.{decimal_places}f} m²"
                elif unit_label == "pulg" and total_area > 100:  # Convert mm² to square inches (1 in² = 645.16 mm²)
                    total_area_converted = total_area / 645.16
                    cantidad_total = f"{total_qty} pcs | {total_area_converted:.{decimal_places}f} pulg²"
                elif unit_label == "cm" and total_area > 10:  # Convert mm² to cm²
                    total_area_converted = total_area / 100
                    cantidad_total = f"{total_qty} pcs | {total_area_converted:.{decimal_places}f} cm²"
                else:
                    cantidad_total = f"{total_qty} pcs | {total_area:.{decimal_places}f} {unit_label}²"
            else:
                cantidad_total = f"{total_qty} pcs"

            shopping_data.append({
                'Material': group_name,
                'Cantidad Total': cantidad_total,
                'Desglose': desglose
            })

        if shopping_data:
            shopping_df = pd.DataFrame(shopping_data)
            st.dataframe(shopping_df, use_container_width=True, hide_index=True)

            # Export option for shopping list
            csv_data = shopping_df.to_csv(index=False)
            timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M")

            st.download_button(
                label="Descargar Lista de Compras (CSV)",
                data=csv_data,
                file_name=f"lista_compras_{timestamp}.csv",
                mime="text/csv"
            )

    with tab2:
        st.markdown("### Agrupación por Tipo de Material")

        for group_name, group_data in sorted(material_groups.items()):
            with st.expander(f"**{group_name}** ({group_data['total_qty']} piezas)", expanded=True):

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Total Piezas", group_data['total_qty'])

                with col2:
                    if group_data['total_length'] > 0:
                        # Convert from mm to target unit
                        length_converted = convert_mm_to_unit(group_data['total_length'], unit_label)
                        st.metric(f"Longitud Total", f"{length_converted:.{decimal_places}f} {unit_label}")
                    else:
                        st.metric("Longitud Total", "N/A")

                with col3:
                    if group_data['total_area'] > 0:
                        # Convert from mm² to target unit
                        area_converted = convert_mm2_to_unit(group_data['total_area'], unit_label)
                        area_unit = f"{unit_label}²"
                        st.metric(f"Área Total", f"{area_converted:.{decimal_places}f} {area_unit}")
                    else:
                        st.metric("Área Total", "N/A")

                # Show breakdown of items in this group
                if len(group_data['items']) > 1:
                    st.markdown("**Desglose por ítem:**")
                    for item in group_data['items']:
                        if item['subtotal_length'] > 0:
                            # Convert individual dimensions from mm to target unit
                            largo_converted = convert_mm_to_unit(item['largo'], unit_label)
                            subtotal_converted = convert_mm_to_unit(item['subtotal_length'], unit_label)
                            st.text(f"• {item['cantidad']} pzs × {largo_converted:.{decimal_places}f} {unit_label} = {subtotal_converted:.{decimal_places}f} {unit_label}")
                        elif item['subtotal_area'] > 0:
                            # Convert individual dimensions from mm to target unit
                            largo_converted = convert_mm_to_unit(item['largo'], unit_label)
                            ancho_converted = convert_mm_to_unit(item['ancho'], unit_label)
                            subtotal_area_converted = convert_mm2_to_unit(item['subtotal_area'], unit_label)
                            st.text(f"• {item['cantidad']} pzs × {largo_converted:.{decimal_places}f}×{ancho_converted:.{decimal_places}f} {unit_label} = {subtotal_area_converted:.{decimal_places}f} {unit_label}²")
                        else:
                            st.text(f"• {item['cantidad']} pzs")

    with tab3:
        st.markdown("### Totales Generales del Proyecto")

        # Calculate grand totals
        grand_total_qty = sum(group['total_qty'] for group in material_groups.values())
        grand_total_length = sum(group['total_length'] for group in material_groups.values())
        grand_total_area = sum(group['total_area'] for group in material_groups.values())
        total_material_types = len(material_groups)
        total_unique_specs = sum(len(group['unique_specs']) for group in material_groups.values())

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Total de Piezas", grand_total_qty)
            if grand_total_length > 0:
                # Convert grand total length from mm to target unit
                grand_length_converted = convert_mm_to_unit(grand_total_length, unit_label)
                st.metric("Longitud Total", f"{grand_length_converted:.{decimal_places}f} {unit_label}")
            else:
                st.metric("Longitud Total", "N/A")

            if grand_total_area > 0:
                # Convert grand total area from mm² to target unit
                grand_area_converted = convert_mm2_to_unit(grand_total_area, unit_label)
                st.metric("Área Total", f"{grand_area_converted:.{decimal_places}f} {unit_label}²")
            else:
                st.metric("Área Total", "N/A")

        with col2:
            st.metric("Tipos de Materiales", total_material_types)
            st.metric("Especificaciones Únicas", total_unique_specs)

            # Calculate average per type
            if total_material_types > 0:
                avg_per_type = grand_total_qty / total_material_types
                st.metric("Promedio por Tipo", f"{avg_per_type:.1f} pzs")

        # Materials distribution chart
        st.markdown("### Distribución de Materiales")

        # Create data for chart
        chart_data = pd.DataFrame({
            'Tipo_Material': list(material_groups.keys()),
            'Cantidad': [group['total_qty'] for group in material_groups.values()],
            'Porcentaje': [group['total_qty']/grand_total_qty*100 for group in material_groups.values()]
        })

        # Display as bar chart
        st.bar_chart(chart_data.set_index('Tipo_Material')['Cantidad'])

        # Display percentages table
        st.dataframe(
            chart_data.style.format({'Cantidad': '{:,.0f}', 'Porcentaje': '{:.1f}%'}),
            use_container_width=True,
            hide_index=True
        )

    with tab4:
        st.markdown("### Detalle Completo por Material")

        # Create detailed breakdown table
        detailed_data = []

        for group_name, group_data in sorted(material_groups.items()):
            for item in group_data['items']:
                detailed_data.append({
                    'Grupo': group_name,
                    'Descripción': item['descripcion'],
                    'Cantidad': item['cantidad'],
                    f'Largo ({unit_label})': f"{item['largo']:.{decimal_places}f}" if item['largo'] > 0 else "N/A",
                    f'Ancho ({unit_label})': f"{item['ancho']:.{decimal_places}f}" if item['ancho'] > 0 else "N/A",
                    f'Subtotal Longitud ({unit_label})': f"{item['subtotal_length']:.{decimal_places}f}" if item['subtotal_length'] > 0 else "N/A",
                    f'Subtotal Área ({unit_label}²)': f"{item['subtotal_area']:.{decimal_places}f}" if item['subtotal_area'] > 0 else "N/A"
                })

        if detailed_data:
            detailed_df = pd.DataFrame(detailed_data)
            st.dataframe(detailed_df, use_container_width=True, hide_index=True)

            # Export option for detailed summary
            csv_data = detailed_df.to_csv(index=False)
            timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M")

            st.download_button(
                label="Descargar Resumen Detallado (CSV)",
                data=csv_data,
                file_name=f"{timestamp}_resumen_totales.csv",
                mime="text/csv"
            )


def main():
    st.set_page_config(
        page_title="Engineering Plans Analyzer",
        layout="wide"
    )

    # Hide default Streamlit icons with custom CSS
    st.markdown("""
    <style>
    .css-1jc7ptx, .e1ewe7hr3, .viewerBadge_container__1QSob,
    .styles_viewerBadge__1yB5_, .viewerBadge_link__1S137,
    .viewerBadge_text__1JaDK{ display: none !important; }
    .sidebar .sidebar-content .stSelectbox > label > svg,
    .css-1d391kg svg { display: none !important; }
    </style>
    """, unsafe_allow_html=True)

    st.title("Engineering Plans Analyzer")
    st.markdown("**Análisis automático de planos técnicos con IA - DeepSeek**")

    # Set default values directly without sidebar configuration
    st.session_state['unit_system'] = 'Pulgadas'
    st.session_state['default_length_unit'] = 'Milímetros'
    st.session_state['enable_auto_detection'] = True
    st.session_state['show_conversion_warnings'] = True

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
        if st.button("Ejecutar Análisis IA", type="primary"):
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

    st.subheader("Tabla de Materiales - Editable")
    st.markdown("**Puedes editar las dimensiones directamente en la tabla:**")

    # Get selected unit system
    unit_system = st.session_state.get('unit_system', 'Pulgadas')
    unit_label = get_unit_label(unit_system)
    decimal_places = get_decimal_places(unit_system)

    # Prepare data for editor with session state management
    if 'editor_data_main' not in st.session_state:
        st.session_state.editor_data_main = structured_table.copy()

        # Ensure proper data types
        for col in ['Largo', 'Ancho', 'Espesor']:
            if col in st.session_state.editor_data_main.columns:
                st.session_state.editor_data_main[col] = pd.to_numeric(
                    st.session_state.editor_data_main[col], errors='coerce'
                ).fillna(0.0).astype(float)

    # Multi-unit display option
    col1, col2 = st.columns([3, 1])
    with col2:
        show_multi_units = st.checkbox(
            "Mostrar múltiples unidades",
            value=st.session_state.get('show_multi_units', False),
            help="Muestra dimensiones en formato mm (pulgadas) y espesor con mm (pulgadas, calibre/cédula)"
        )
        st.session_state.show_multi_units = show_multi_units

    # Initialize multi-unit formatter
    multi_formatter = MultiUnitFormatter()

    # Convert dimensions to selected unit system for display
    display_data = st.session_state.editor_data_main.copy()

    if show_multi_units:
        # Create multi-unit formatted columns
        if 'Descripción' in display_data.columns:
            for idx, row in display_data.iterrows():
                description = row.get('Descripción', '')
                tipo_material = row.get('Tipo_Material', '')

                # Format dimensions with multi-unit display
                largo_val = row.get('Largo', 0)
                ancho_val = row.get('Ancho', 0)
                espesor_val = row.get('Espesor', 0)

                if largo_val and largo_val > 0:
                    display_data.at[idx, 'Largo'] = multi_formatter.format_dimension_simple(largo_val)
                if ancho_val and ancho_val > 0:
                    display_data.at[idx, 'Ancho'] = multi_formatter.format_dimension_simple(ancho_val)
                if espesor_val and espesor_val > 0:
                    display_data.at[idx, 'Espesor'] = multi_formatter.format_dimension_multi_unit(
                        espesor_val, "thickness", tipo_material
                    )
    else:
        # Standard single-unit display
        for col in ['Largo', 'Ancho', 'Espesor']:
            if col in display_data.columns:
                display_data[col] = display_data[col].apply(
                    lambda x: convert_dimension(x, unit_system) if pd.notnull(x) else x
                )

    # Show unit conversion warnings if enabled
    show_warnings = st.session_state.get('show_conversion_warnings', True)
    if show_warnings and not show_multi_units:
        _display_unit_warnings(structured_table)

    # Display editable table with robust error handling
    try:
        # Dynamic format string based on decimal places
        format_str = f"%.{decimal_places}f"

        # Dynamic max value based on unit system
        max_value = 10000.0 if unit_system == "Pulgadas" else convert_dimension(10000.0, unit_system)

        # Configure columns based on display mode
        if show_multi_units:
            column_config = {
                "Largo": st.column_config.TextColumn(
                    "Largo (pulgadas + mm)",
                    help="Largo en pulgadas con equivalencia en milímetros",
                    width="medium"
                ),
                "Ancho": st.column_config.TextColumn(
                    "Ancho (pulgadas + mm)",
                    help="Ancho en pulgadas con equivalencia en milímetros",
                    width="medium"
                ),
                "Espesor": st.column_config.TextColumn(
                    "Espesor (pulgadas + mm + calibre/cédula)",
                    help="Espesor con múltiples unidades y especificaciones",
                    width="large"
                ),
            }
        else:
            column_config = {
                "Largo": st.column_config.NumberColumn(
                    f"Largo ({unit_label})",
                    help=f"Largo del material en {unit_system.lower()}",
                    format=format_str,
                    min_value=0.0,
                    max_value=max_value,
                    step=10**(-decimal_places)
                ),
                "Ancho": st.column_config.NumberColumn(
                    f"Ancho ({unit_label})",
                    help=f"Ancho del material en {unit_system.lower()}",
                    format=format_str,
                    min_value=0.0,
                    max_value=max_value,
                    step=10**(-decimal_places)
                ),
                "Espesor": st.column_config.NumberColumn(
                    f"Espesor ({unit_label})",
                    help=f"Espesor del material en {unit_system.lower()}",
                    format=format_str,
                    min_value=0.0,
                    max_value=max_value,
                    step=10**(-decimal_places)
                ),
            }

        # Add common columns to both configurations
        column_config.update({
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Descripción": st.column_config.TextColumn("Descripción", width="large"),
                "Cantidad": st.column_config.NumberColumn("Cantidad", format="%d"),
                "Página": st.column_config.NumberColumn("Página", format="%d"),

                # Nuevas columnas de clasificación
                "Tipo_Material": st.column_config.TextColumn("Tipo Material", width="medium", help="Tipo de material clasificado"),
                "Es_Material_CWS": st.column_config.TextColumn("En CWS", width="small", help="Si está en tabla CWS"),
                "Tipo_Medicion": st.column_config.TextColumn("Medición", width="small", help="Tipo de medición"),
                "Confianza_Clasificacion": st.column_config.NumberColumn("Conf. Clas.", format="%.2f", width="small", help="Confianza clasificación"),
                "Confianza_Dimensiones": st.column_config.NumberColumn("Conf. Dim.", format="%.2f", width="small", help="Confianza dimensiones")
        })

        edited_df = st.data_editor(
            display_data,
            column_config=column_config,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            key="materials_editor_main",
            disabled=["ID", "Página", "Tipo_Material", "Es_Material_CWS", "Tipo_Medicion",
                     "Confianza_Clasificacion", "Confianza_Dimensiones"] +
                     (["Largo", "Ancho", "Espesor"] if show_multi_units else [])
        )

        # Convert edited data back to inches for storage
        edited_in_inches = edited_df.copy()
        for col in ['Largo', 'Ancho', 'Espesor']:
            if col in edited_in_inches.columns:
                # Convert from current unit system back to inches
                if unit_system == "Pulgadas":
                    pass  # Already in inches
                elif unit_system == "Milímetros":
                    edited_in_inches[col] = edited_in_inches[col] / 25.4
                elif unit_system == "Centímetros":
                    edited_in_inches[col] = edited_in_inches[col] / 2.54
                elif unit_system == "Metros":
                    edited_in_inches[col] = edited_in_inches[col] / 0.0254

        # Update session state with data in inches
        st.session_state.editor_data_main = edited_in_inches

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
        if st.button("Resetear Tabla"):
            st.session_state.editor_data_main = structured_table.copy()
            st.rerun()

    # Export options
    with col2:
        # Export CSV
        csv_data = edited_df.to_csv(index=False)
        timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M")
        filename = f"{timestamp}_export.csv"

        st.download_button(
            label="Descargar CSV",
            data=csv_data,
            file_name=filename,
            mime="text/csv"
        )

    with col3:
        # Export JSON
        json_data = edited_df.to_json(orient='records', indent=2)
        st.download_button(
            label="Descargar JSON",
            data=json_data,
            file_name=f"{timestamp}_export.json",
            mime="application/json"
        )

    # Summary statistics
    st.subheader("Resumen")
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

    # Classification Statistics
    st.subheader("Estadísticas de Clasificación")

    if 'Es_Material_CWS' in edited_df.columns:
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            materiales_cws = len(edited_df[edited_df['Es_Material_CWS'] == 'Sí'])
            st.metric("Materiales CWS", materiales_cws)

        with col2:
            materiales_desconocidos = len(edited_df[edited_df['Es_Material_CWS'] == 'No'])
            st.metric("Materiales Desconocidos", materiales_desconocidos)

        with col3:
            if 'Confianza_Clasificacion' in edited_df.columns:
                conf_promedio = edited_df['Confianza_Clasificacion'].mean()
                st.metric("Confianza Promedio", f"{conf_promedio:.2f}")

        with col4:
            if 'Confianza_Dimensiones' in edited_df.columns:
                conf_dim_promedio = edited_df[edited_df['Confianza_Dimensiones'] > 0]['Confianza_Dimensiones'].mean()
                if pd.notna(conf_dim_promedio):
                    st.metric("Conf. Dimensiones", f"{conf_dim_promedio:.2f}")
                else:
                    st.metric("Conf. Dimensiones", "N/A")

        # Material types breakdown
        if 'Tipo_Material' in edited_df.columns:
            st.subheader("Distribución por Tipo de Material")
            tipo_counts = edited_df['Tipo_Material'].value_counts()

            # Try to display as horizontal bar chart
            try:
                import plotly.express as px
                fig = px.bar(
                    x=tipo_counts.values,
                    y=tipo_counts.index,
                    orientation='h',
                    title="Cantidad de Materiales por Tipo",
                    labels={'x': 'Cantidad', 'y': 'Tipo de Material'}
                )
                st.plotly_chart(fig, use_container_width=True)
            except ImportError:
                st.info("Gráfico no disponible (plotly no instalado)")

            # Show as table
            st.write("**Detalle por tipo:**")
            tipo_df = pd.DataFrame({
                'Tipo Material': tipo_counts.index,
                'Cantidad': tipo_counts.values,
                'Porcentaje': (tipo_counts.values / len(edited_df) * 100).round(1)
            })
            st.dataframe(tipo_df, use_container_width=True, hide_index=True)

        # Add detailed totals summary
        display_detailed_totals_summary(edited_df, unit_system)


def _display_unit_warnings(df: pd.DataFrame):
    """Display warnings for unit conversions and ambiguous values"""
    warnings = []

    # Check for descriptions with LENGTH keyword (potential unit ambiguity)
    if 'Descripcion' in df.columns:
        length_materials = df[df['Descripcion'].str.contains('LENGTH', case=False, na=False)]

        if not length_materials.empty:
            ambiguous_count = 0
            metric_likely_count = 0

            for _, row in length_materials.iterrows():
                desc = row['Descripcion']

                # Check if LENGTH has explicit unit
                if 'LENGTH' in desc.upper():
                    if not any(unit in desc.upper() for unit in ['MM', 'INCHES', 'PULGADAS', 'CM']):
                        # Extract length value to check if it looks like metric
                        import re
                        length_match = re.search(r'LENGTH\s+([\d\.]+)', desc, re.IGNORECASE)
                        if length_match:
                            length_val = float(length_match.group(1))
                            if length_val > 500:  # Likely millimeters
                                metric_likely_count += 1
                            ambiguous_count += 1

            if ambiguous_count > 0:
                default_unit = st.session_state.get('default_length_unit', 'Milímetros')

                if metric_likely_count > 0:
                    st.warning(
                        f"**Detección de Unidades Ambiguas**: Se encontraron {ambiguous_count} materiales con "
                        f"longitudes sin unidad explícita. {metric_likely_count} parecen ser milímetros por sus valores altos. "
                        f"Configuración actual: **{default_unit}** por defecto."
                    )
                else:
                    st.info(
                        f"**Conversión Automática**: Se aplicaron conversiones usando la configuración: "
                        f"**{default_unit}** para {ambiguous_count} longitudes ambiguas."
                    )

    # Check for potential imperial vs metric mixing
    if 'Descripcion' in df.columns:
        mixed_units = df[
            df['Descripcion'].str.contains(r'\d+"\s*x.*mm|mm.*\d+"', case=False, na=False, regex=True)
        ]

        if not mixed_units.empty:
            st.warning(
                f"**Unidades Mixtas Detectadas**: {len(mixed_units)} materiales combinan "
                "pulgadas y milímetros. Revisa las conversiones aplicadas."
            )

    # Show heuristic confidence info if auto-detection is enabled
    auto_detection = st.session_state.get('enable_auto_detection', True)
    if auto_detection:
        st.success(
            "**Detección Automática Activa**: El sistema usa heurísticas inteligentes "
            "para detectar unidades basado en contexto y rangos de valores."
        )


if __name__ == "__main__":
    main()