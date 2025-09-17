"""
Description Field Detector - Identifies which column contains material descriptions
"""
import pandas as pd
from typing import List, Dict, Optional, Tuple
import re
from dataclasses import dataclass

from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ColumnAnalysis:
    """Analysis results for a single column"""
    column_index: int
    column_name: str
    avg_length: float
    material_keywords: int
    variability_score: float
    confidence: float
    sample_values: List[str]


class DescriptionFieldDetector:
    """
    Detects which column in a material table contains the main description field
    Uses heuristics to identify the most descriptive column
    """
    
    def __init__(self):
        # Keywords that indicate material descriptions
        self.material_keywords = [
            'ptr', 'hss', 'pipe', 'placa', 'plate', 'angle', 'angular',
            'tubo', 'viga', 'lamina', 'perfil', 'steel', 'acero', 
            'ipe', 'beam', 'round bar', 'flat bar', 'square', 'rectangular',
            'h.r.s', 'black pipe', 'seamless', 'calibre', 'gauge', 'ga',
            'schedule', 'sch', 'diameter', 'dia', 'thickness', 'espesor',
            'length', 'largo', 'width', 'ancho', 'soldadura', 'welding'
        ]
        
        # Header patterns that typically indicate description columns
        self.description_headers = [
            r'desc', r'description', r'descripcion', r'material',
            r'item', r'part', r'component', r'elemento', r'detalle'
        ]
        
        # Header patterns that indicate non-description columns
        self.non_description_headers = [
            r'qty', r'cantidad', r'cant', r'pcs', r'pieces',
            r'no', r'num', r'id', r'pos', r'position',
            r'length', r'largo', r'width', r'ancho', r'thickness', r'espesor',
            r'weight', r'peso', r'area', r'volume', r'volumen'
        ]
    
    def detect_description_column(self, table: pd.DataFrame) -> ColumnAnalysis:
        """
        Detect the most likely description column in a material table
        
        Args:
            table: pandas DataFrame of the material table
            
        Returns:
            ColumnAnalysis with the best description column candidate
        """
        if table.empty:
            raise ValueError("Cannot analyze empty table")
        
        logger.info(f"Analyzing table with {len(table)} rows and {len(table.columns)} columns")
        
        # Analyze each column
        column_analyses = []
        for i, column in enumerate(table.columns):
            analysis = self._analyze_column(table, i, str(column))
            column_analyses.append(analysis)
            logger.debug(f"Column {i} ({column}): confidence {analysis.confidence:.3f}")
        
        # Find best candidate
        best_column = max(column_analyses, key=lambda x: x.confidence)
        
        logger.info(f"Selected column {best_column.column_index} "
                   f"({best_column.column_name}) as description field "
                   f"with confidence {best_column.confidence:.3f}")
        
        return best_column
    
    def _analyze_column(self, table: pd.DataFrame, col_index: int, col_name: str) -> ColumnAnalysis:
        """Analyze a single column to determine if it's likely a description field"""
        column_data = table.iloc[:, col_index]
        
        # Get non-empty string values
        string_values = []
        for value in column_data:
            if pd.notna(value) and str(value).strip():
                string_values.append(str(value).strip())
        
        if not string_values:
            return ColumnAnalysis(
                column_index=col_index,
                column_name=col_name,
                avg_length=0,
                material_keywords=0,
                variability_score=0,
                confidence=0.0,
                sample_values=[]
            )
        
        # Calculate metrics
        avg_length = sum(len(val) for val in string_values) / len(string_values)
        
        # Count material keywords
        all_text = ' '.join(string_values).lower()
        material_keyword_count = sum(1 for keyword in self.material_keywords 
                                   if keyword in all_text)
        
        # Calculate variability (unique values ratio)
        unique_ratio = len(set(string_values)) / len(string_values)
        
        # Header analysis
        header_score = self._analyze_header(col_name)
        
        # Calculate overall confidence
        confidence = self._calculate_confidence(
            avg_length, material_keyword_count, unique_ratio, header_score, len(string_values)
        )
        
        return ColumnAnalysis(
            column_index=col_index,
            column_name=col_name,
            avg_length=avg_length,
            material_keywords=material_keyword_count,
            variability_score=unique_ratio,
            confidence=confidence,
            sample_values=string_values[:3]  # First 3 samples
        )
    
    def _analyze_header(self, header: str) -> float:
        """Analyze column header to determine likelihood of being description"""
        header_lower = header.lower().strip()
        
        # Check for description indicators
        desc_score = sum(1 for pattern in self.description_headers 
                        if re.search(pattern, header_lower))
        
        # Check for non-description indicators
        non_desc_score = sum(1 for pattern in self.non_description_headers 
                           if re.search(pattern, header_lower))
        
        # Normalize to 0-1 range
        if desc_score > 0:
            return min(desc_score / len(self.description_headers), 1.0)
        elif non_desc_score > 0:
            return 0.0  # Definitely not description
        else:
            return 0.5  # Neutral/unknown header
    
    def _calculate_confidence(self, avg_length: float, material_keywords: int, 
                            unique_ratio: float, header_score: float, total_values: int) -> float:
        """Calculate overall confidence that this column is the description field"""
        
        # Length score (longer text more likely to be description)
        # Typical descriptions are 20-200 characters
        if 20 <= avg_length <= 200:
            length_score = 1.0
        elif 10 <= avg_length <= 300:
            length_score = 0.7
        elif avg_length < 5:
            length_score = 0.1  # Too short (likely ID or quantity)
        else:
            length_score = 0.3  # Too long (might be notes)
        
        # Material keywords score
        keyword_score = min(material_keywords / 5.0, 1.0)  # Normalize to max 5 keywords
        
        # Variability score (descriptions should be mostly unique)
        variability_score = unique_ratio
        
        # Data volume score (need sufficient data to be confident)
        volume_score = min(total_values / 10.0, 1.0)  # Normalize to 10+ values
        
        # Combine all scores with weights
        confidence = (
            length_score * 0.3 +
            keyword_score * 0.25 +
            variability_score * 0.2 +
            header_score * 0.15 +
            volume_score * 0.1
        )
        
        return min(confidence, 1.0)
    
    def get_column_suggestions(self, table: pd.DataFrame, top_n: int = 3) -> List[ColumnAnalysis]:
        """Get top N column suggestions for description field"""
        if table.empty:
            return []
        
        analyses = []
        for i, column in enumerate(table.columns):
            analysis = self._analyze_column(table, i, str(column))
            analyses.append(analysis)
        
        # Sort by confidence and return top N
        analyses.sort(key=lambda x: x.confidence, reverse=True)
        return analyses[:top_n]