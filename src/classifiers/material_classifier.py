"""
Material Classifier - Clasifica materiales usando tabla "Para CWS Cotizador"
"""
import pandas as pd
import re
import logging
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from pathlib import Path

from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MaterialClassification:
    """Resultado de clasificación de material"""
    material_type: str  # PTR, LAMINA, Placa, Solera, etc.
    is_known_material: bool  # Si está en tabla CWS
    measurement_type: str  # "lineal", "area", "pieza"
    weight_reference: Optional[float] = None  # Peso de referencia si existe
    confidence: float = 0.0  # Confianza en la clasificación


class MaterialClassifier:
    """
    Clasificador de materiales basado en tabla "Para CWS Cotizador"
    Identifica tipo de material y si es clasificable según CWS
    """

    def __init__(self, cws_table_path: str = None):
        self.cws_table_path = cws_table_path or r"C:\Users\SDS\Downloads\Para CWS Cotizador.csv"
        self.cws_materials = {}
        self.material_patterns = {}
        self._load_cws_table()
        self._setup_patterns()

    def _load_cws_table(self):
        """Carga la tabla de CWS y crea índice de materiales"""
        try:
            logger.info(f"Cargando tabla CWS desde: {self.cws_table_path}")

            # Leer CSV saltando las primeras 2 filas (header basura)
            df = pd.read_csv(self.cws_table_path, skiprows=2, encoding='utf-8-sig')

            # Limpiar columnas
            df.columns = ['Tipo_Material', 'Peso', 'Ref_Peso'] + [f'Col_{i}' for i in range(3, len(df.columns))]

            # Filtrar filas válidas (que tengan material y peso)
            valid_materials = df.dropna(subset=['Tipo_Material', 'Peso'])

            logger.info(f"Cargados {len(valid_materials)} materiales de CWS")

            # Crear índice por tipo de material
            for _, row in valid_materials.iterrows():
                material = str(row['Tipo_Material']).strip()
                peso = row['Peso']
                ref_peso = str(row['Ref_Peso']).strip() if pd.notna(row['Ref_Peso']) else ""

                # Extraer tipo base del material
                material_type = self._extract_base_type(material)

                # Determinar tipo de medición
                measurement_type = "area" if "metro cuadrado" in ref_peso else "lineal"

                if material_type not in self.cws_materials:
                    self.cws_materials[material_type] = []

                self.cws_materials[material_type].append({
                    'full_name': material,
                    'weight': peso,
                    'measurement_type': measurement_type,
                    'reference': ref_peso
                })

            logger.info(f"Tipos de materiales CWS: {list(self.cws_materials.keys())}")

        except Exception as e:
            logger.error(f"Error cargando tabla CWS: {e}")
            self.cws_materials = {}

    def _extract_base_type(self, material_name: str) -> str:
        """Extrae el tipo base del material (PTR, LAMINA, etc.)"""
        material_lower = material_name.lower()

        # Patrones para identificar tipos base (incluyendo abreviaciones comunes)
        if ('ptr' in material_lower or 'hss' in material_lower or
            re.search(r'\brcs\b', material_lower)):  # RCS = Rectangular Cross Section
            return 'PTR'
        elif 'lamina' in material_lower:
            if 'antiderrapante' in material_lower:
                return 'LAMINA_ANTIDERRAPANTE'
            else:
                return 'LAMINA'
        elif ('placa' in material_lower or
              re.search(r'\bpl\b', material_lower) or
              'plate' in material_lower):
            return 'PLACA'
        elif ('solera' in material_lower or
              re.search(r'\bfb\b', material_lower) or
              'flat bar' in material_lower or
              re.search(r'\bfs\b', material_lower)):  # FS = Flat Steel/Flat Stock
            return 'SOLERA'
        elif 'angulo' in material_lower or 'angle' in material_lower:
            return 'ANGULO'
        elif 'canal' in material_lower or 'channel' in material_lower:
            return 'CANAL'
        elif ('tubo' in material_lower or
              re.search(r'\btub\b', material_lower) or
              'pipe' in material_lower or
              re.search(r'\brb\b', material_lower)):  # RB = Round Bar
            return 'TUBO'
        elif ('redondo' in material_lower or 'round' in material_lower or
              'cuadrado' in material_lower or 'square' in material_lower or
              'barra' in material_lower):
            # Clasificar barras redondas y cuadradas como SOLERA (tipo lineal)
            return 'SOLERA'
        elif 'viga' in material_lower or 'beam' in material_lower:
            return 'VIGA'
        elif ('metal desplegado' in material_lower or
              'malla' in material_lower or
              'net' in material_lower or
              'metal net' in material_lower or
              'desplegado' in material_lower):
            return 'METAL_DESPLEGADO'
        else:
            return 'DESCONOCIDO'

    def _setup_patterns(self):
        """Configura patrones de reconocimiento para cada tipo de material"""
        self.material_patterns = {
            'PTR': [
                r'ptr\s+(?:cuad\.?|rect\.?|rectangular|cuadrado)',
                r'ptr\s+\d',
                r'tubo\s+(?:cuadrado|rectangular)',
                r'hss\s+\d',
                r'sqr\s+tube',
                r'hss\s+[\d\.]+\s*x\s*[\d\.]+',  # HSS with dimensions
                r'hollow\s+structural\s+section',
                r'\brcs[\d\.]+x[\d\.]+',  # RCS = Rectangular Cross Section
                r'rectangular\s+cross\s+section'
            ],
            'LAMINA': [
                r'l[aá]mina(?:\s+(?:cal\.?|calibre))?',
                r'sheet\s+metal',
                r'chapa(?:\s+cal\.?)?',
                r'l[aá]mina\s+(?:perforada|lisa)'
            ],
            'PLACA': [
                r'placa(?:\s+(?:cal\.?|calibre))?',
                r'plate\s+(?:\d|cal)',
                r'hrs\s+(?:plate|placa)',
                r'\bpl\s+[\d\.]+',  # PL with dimensions
                r'plate\s+[\d\.]+\s*x\s*[\d\.]+',
                r'h\.?r\.?s\.?\s*$'  # H.R.S. at end
            ],
            'SOLERA': [
                r'solera(?:\s+(?:cal\.?|calibre))?',
                r'flat\s+bar',
                r'barra\s+plana',
                r'\bfb\s+[\d\.]+',  # FB with dimensions
                r'flat\s+bar\s+[\d\.]+\s*x\s*[\d\.]+',
                r'\bfs[\d\.]+x[\d\.]+',  # FS = Flat Steel/Flat Stock
                r'flat\s+steel',
                r'flat\s+stock',
                r'redondo\s+[\d\/\"\']+',  # Redondo with dimensions
                r'cuadrado\s+[\d\/\"\']+',  # Cuadrado with dimensions
                r'round\s+bar\s+[\d\/\"\']+',
                r'square\s+bar\s+[\d\/\"\']+',
                r'barra\s+redonda',
                r'barra\s+cuadrada',
                r'\bredondo\b',  # Redondo standalone
                r'\bcuadrado\b',  # Cuadrado standalone
                r'round\s+bar',  # Round bar standalone
                r'square\s+bar',  # Square bar standalone
                r'barra\s+[\d\/\"\']+',  # Generic barra with dimensions
                r'\bbarra\b'  # Barra standalone
            ],
            'ANGULO': [
                r'[aá]ngulo(?:\s+(?:cal\.?|calibre))?',
                r'angle\s+(?:\d|cal)',
                r'escuadra',
                r'angle\s+[\d\/]+\s*x\s*[\d\/]+'  # Angle with dimensions
            ],
            'TUBO': [
                r'tubo\s+(?:c[eé]dula|\d)',
                r'pipe\s+(?:schedule|\d)',
                r'tubería',
                r'\btub\s+[\d\.]+\s*dia',  # TUB with diameter
                r'pipe\s+sch\s*\d+',  # PIPE SCH 80
                r'[\d\.]+\s*dia\.?\s*x\s*[\d\.]+',  # DIA. format
                r'black\s+pipe',
                r'seamless',
                r'\brb\s+[\d\.]+',  # RB = Round Bar
                r'round\s+bar'
            ],
            'CANAL': [
                r'canal\s+\d',
                r'channel\s+\d',
                r'perfil\s+c'
            ],
            'VIGA': [
                r'viga\s+(?:ipr|ips|i)',
                r'beam\s+(?:ipr|ips|i)',
                r'perfil\s+i'
            ],
            'METAL_DESPLEGADO': [
                r'metal\s+desplegado',
                r'malla\s+[\d\/]+',  # MALLA with dimensions
                r'\bmalla\b',  # MALLA standalone
                r'metal\s+net',
                r'expanded\s+metal',
                r'desplegado',
                r'\bnet\s+[\d\/]+',  # NET with dimensions
                r'wire\s+mesh'
            ]
        }

    def classify_material(self, description: str) -> MaterialClassification:
        """
        Clasifica un material basado en su descripción

        Args:
            description: Descripción del material extraída del PDF

        Returns:
            MaterialClassification con tipo, si es conocido, etc.
        """
        desc_lower = description.lower().strip()

        logger.debug(f"Clasificando material: '{description}'")

        # Buscar coincidencias con patrones conocidos
        best_match = None
        best_confidence = 0.0

        for material_type, patterns in self.material_patterns.items():
            for pattern in patterns:
                if re.search(pattern, desc_lower):
                    confidence = self._calculate_confidence(desc_lower, pattern, material_type)
                    if confidence > best_confidence:
                        best_confidence = confidence
                        best_match = material_type

        if best_match and best_match in self.cws_materials:
            # Material conocido en CWS
            measurement_type = self.cws_materials[best_match][0]['measurement_type']
            weight_ref = self._find_closest_weight_reference(description, best_match)

            result = MaterialClassification(
                material_type=best_match,
                is_known_material=True,
                measurement_type=measurement_type,
                weight_reference=weight_ref,
                confidence=best_confidence
            )

            logger.info(f"Material clasificado como {best_match} (conocido en CWS)")

        else:
            # Material desconocido - transcribir tal cual
            result = MaterialClassification(
                material_type='DESCONOCIDO',
                is_known_material=False,
                measurement_type='pieza',  # Por defecto
                confidence=0.1  # Baja confianza
            )

            logger.info(f"Material '{description}' no encontrado en CWS - transcripción literal")

        return result

    def _calculate_confidence(self, description: str, pattern: str, material_type: str) -> float:
        """Calcula confianza en la clasificación"""
        base_confidence = 0.7

        # Incrementar confianza por factores adicionales
        if material_type in description.upper():
            base_confidence += 0.2

        # Si tiene dimensiones, es más probable que sea correcto
        if re.search(r'\d+(?:\.\d+)?', description):
            base_confidence += 0.1

        return min(base_confidence, 1.0)

    def _find_closest_weight_reference(self, description: str, material_type: str) -> Optional[float]:
        """Encuentra la referencia de peso más cercana en la tabla CWS"""
        if material_type not in self.cws_materials:
            return None

        # Por ahora retorna el primer peso encontrado
        # Se puede mejorar para buscar el más similar por dimensiones
        materials = self.cws_materials[material_type]
        if materials:
            return materials[0]['weight']

        return None

    def get_material_types_summary(self) -> Dict[str, int]:
        """Retorna resumen de tipos de materiales disponibles en CWS"""
        return {material_type: len(items) for material_type, items in self.cws_materials.items()}

    def is_analyzable_material(self, description: str) -> bool:
        """Determina si un material debe ser analizado para dimensiones"""
        classification = self.classify_material(description)
        return classification.is_known_material