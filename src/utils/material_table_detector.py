"""
Material Table Detector - Smart table filtering for material lists
"""
import pandas as pd
from typing import List, Dict, Optional, Tuple
import re
from dataclasses import dataclass

from .logger import get_logger

logger = get_logger(__name__)


@dataclass
class TableRelevanceScore:
    """Score and analysis of a table's relevance for material extraction"""
    score: float
    is_material_table: bool
    reasons: List[str]
    table_type: str  # 'material_list', 'administrative', 'drawing_info', 'unknown'


class MaterialTableDetector:
    """
    Intelligent detector to identify which tables contain material lists
    vs. administrative/drawing information
    """
    
    def __init__(self):
        # Administrative/drawing info patterns to EXCLUDE
        self.exclusion_patterns = [
            # Drawing administration
            r'checked\s+by', r'des\.\s+by', r'det\.\s+by', r'approved\s+by',
            r'chk\s+date', r'date', r'revision', r'rev\s*\d+', r'sheet\s+\d+',
            r'drawing\s+no', r'dwg\s+no', r'part\s+no', r'project\s+no',
            
            # Project/company info
            r'lucid\s+motors', r'company', r'address', r'phone', r'fax',
            r'campo\s+\d+', r'cuauht[eé]moc', r'chih', r'm[eé]xico',
            
            # Scale and technical drawing info
            r'do\s+not\s+scale', r'scale\s*:', r'disc\s+level', r'tolerance',
            r'dimensiones\s+en\s+pulgadas', r'fraccional', r'unless\s+noted',
            
            # View and detail labels
            r'front\s+view', r'side\s+view', r'top\s+view', r'section\s+[a-z]',
            r'detail\s+[a-z]', r'view\s+[a-z]', r'assembly', r'exploded',
            
            # Notes and specifications
            r'general\s+notes', r'specifications', r'finish', r'material\s+spec',
            r'heat\s+treatment', r'surface\s+finish'
        ]
        
        # Material specification patterns to INCLUDE
        self.inclusion_patterns = [
            # Material types from PDF reference
            r'ptr\s+\d', r'lamina\s+cal', r'placa\s+\d', r'canal\s+\d',
            r'tubo\s+\d', r'solera\s+\d', r'angulo\s+\d', r'viga\s+ip',
            
            # Common material indicators
            r'cal\s+\d+', r'esp\s+\d', r'dia\.?\s+\d', r'c[eé]dula\s+\d+',
            r'\d+\s*"\s*x\s*\d+', r'\d+/\d+\s*x\s*\d+', r'\d+\.\d+\s*x\s*\d+',
            
            # Material properties
            r'steel', r'acero', r'aluminum', r'galvanized', r'stainless',
            r'hot\s+rolled', r'cold\s+rolled', r'structural',
            
            # Measurement units
            r'peso\s+x\s+metro', r'kg/m', r'lbs/ft', r'weight\s+per',
            
            # Gauge and schedule indicators
            r'gauge\s+\d+', r'ga\s+\d+', r'sch\s+\d+', r'schedule\s+\d+'
        ]
        
        # Column headers that indicate material tables
        self.material_column_headers = [
            'descripcion', 'description', 'material', 'item', 'part',
            'cnt', 'cantidad', 'qty', 'quantity', 'pcs', 'pieces',
            'no', 'number', 'item\s+no', 'part\s+no', 'pos',
            'type', 'tipo', 'size', 'dimension', 'length', 'largo'
        ]
        
        # Column headers that indicate administrative tables
        self.admin_column_headers = [
            'checked\s+by', 'designed\s+by', 'approved\s+by', 'date',
            'revision', 'scale', 'sheet', 'drawing', 'project',
            'title', 'client', 'job\s+no', 'contract'
        ]
    
    def analyze_table(self, table: pd.DataFrame, page_number: int = 0) -> TableRelevanceScore:
        """
        Analyze a table to determine if it contains material specifications
        
        Args:
            table: pandas DataFrame of the table
            page_number: Page number for context
        
        Returns:
            TableRelevanceScore with analysis results
        """
        try:
            if table.empty or len(table) < 1:
                return TableRelevanceScore(0.0, False, ["Empty table"], "unknown")
            
            # Convert table to text for analysis
            table_text = self._table_to_text(table)
            
            # Calculate scores
            exclusion_score = self._calculate_exclusion_score(table_text)
            inclusion_score = self._calculate_inclusion_score(table_text)
            column_score = self._calculate_column_score(table)
            content_score = self._calculate_content_score(table)
            
            # Combine scores with weights
            total_score = (
                inclusion_score * 0.4 +
                column_score * 0.3 +
                content_score * 0.2 +
                (1 - exclusion_score) * 0.1  # Subtract exclusion impact
            )
            
            # Determine if it's a material table (very permissive filtering for testing)
            is_material_table = total_score > 0.2 and exclusion_score < 0.9
            
            # Determine table type
            table_type = self._determine_table_type(
                exclusion_score, inclusion_score, column_score, content_score
            )
            
            # Collect reasons
            reasons = self._generate_reasons(
                exclusion_score, inclusion_score, column_score, content_score
            )
            
            logger.debug(f"Table analysis - Score: {total_score:.2f}, Type: {table_type}, "
                        f"Exclusion: {exclusion_score:.2f}, Inclusion: {inclusion_score:.2f}")
            
            return TableRelevanceScore(total_score, is_material_table, reasons, table_type)
            
        except Exception as e:
            logger.error(f"Error analyzing table: {e}")
            return TableRelevanceScore(0.0, False, [f"Analysis error: {str(e)}"], "unknown")
    
    def filter_material_tables(self, tables: List[pd.DataFrame], 
                             page_number: int = 0) -> List[Tuple[pd.DataFrame, TableRelevanceScore]]:
        """
        Filter list of tables to return only those likely to contain materials
        
        Args:
            tables: List of pandas DataFrames
            page_number: Page number for context
        
        Returns:
            List of tuples (table, score) for material tables only
        """
        material_tables = []
        
        for table in tables:
            score = self.analyze_table(table, page_number)
            
            if score.is_material_table:
                material_tables.append((table, score))
                logger.info(f"Material table identified: {score.table_type} "
                           f"(score: {score.score:.2f})")
            else:
                logger.debug(f"Table excluded: {score.table_type} "
                            f"(score: {score.score:.2f}) - {', '.join(score.reasons[:2])}")
        
        return material_tables
    
    def _table_to_text(self, table: pd.DataFrame) -> str:
        """Convert table to lowercase text for pattern matching"""
        text_parts = []
        
        # Include column headers
        if hasattr(table, 'columns'):
            text_parts.extend([str(col).lower() for col in table.columns])
        
        # Include cell values
        for _, row in table.iterrows():
            for cell in row.values:
                if pd.notna(cell):
                    text_parts.append(str(cell).lower())
        
        return ' '.join(text_parts)
    
    def _calculate_exclusion_score(self, text: str) -> float:
        """Calculate exclusion score (0-1, higher means more administrative)"""
        matches = 0
        for pattern in self.exclusion_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                matches += 1
        
        # Normalize by number of patterns
        return min(matches / len(self.exclusion_patterns), 1.0)
    
    def _calculate_inclusion_score(self, text: str) -> float:
        """Calculate inclusion score (0-1, higher means more material-like)"""
        matches = 0
        for pattern in self.inclusion_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                matches += 1
        
        # Normalize by number of patterns
        return min(matches / len(self.inclusion_patterns), 1.0)
    
    def _calculate_column_score(self, table: pd.DataFrame) -> float:
        """Calculate column header score based on expected material table headers"""
        if not hasattr(table, 'columns') or len(table.columns) == 0:
            return 0.0
        
        column_text = ' '.join([str(col).lower() for col in table.columns])
        
        material_matches = sum(1 for pattern in self.material_column_headers 
                             if re.search(pattern, column_text, re.IGNORECASE))
        
        admin_matches = sum(1 for pattern in self.admin_column_headers 
                          if re.search(pattern, column_text, re.IGNORECASE))
        
        # Score based on material matches minus admin matches
        raw_score = material_matches - admin_matches
        return max(0, min(raw_score / len(self.material_column_headers), 1.0))
    
    def _calculate_content_score(self, table: pd.DataFrame) -> float:
        """Calculate content quality score based on table structure"""
        if table.empty:
            return 0.0
        
        score = 0.0
        
        # Has reasonable number of rows (2-1000)
        if 2 <= len(table) <= 1000:
            score += 0.3
        
        # Has reasonable number of columns (2-20)
        if 2 <= len(table.columns) <= 20:
            score += 0.2
        
        # Most cells contain data (not empty)
        non_empty_ratio = table.count().sum() / (len(table) * len(table.columns))
        score += non_empty_ratio * 0.3
        
        # Contains numeric data (quantities, dimensions)
        numeric_cells = 0
        total_cells = 0
        for _, row in table.iterrows():
            for cell in row.values:
                total_cells += 1
                if pd.notna(cell):
                    cell_str = str(cell)
                    if re.search(r'\d+', cell_str):
                        numeric_cells += 1
        
        if total_cells > 0:
            numeric_ratio = numeric_cells / total_cells
            score += numeric_ratio * 0.2
        
        return min(score, 1.0)
    
    def _determine_table_type(self, exclusion: float, inclusion: float, 
                            column: float, content: float) -> str:
        """Determine the most likely table type"""
        if exclusion > 0.3:
            return 'administrative'
        elif inclusion > 0.2 or column > 0.3:
            return 'material_list'
        elif content < 0.3:
            return 'drawing_info'
        else:
            return 'unknown'
    
    def _generate_reasons(self, exclusion: float, inclusion: float,
                        column: float, content: float) -> List[str]:
        """Generate human-readable reasons for the classification"""
        reasons = []
        
        if exclusion > 0.3:
            reasons.append(f"Contains administrative content (exclusion: {exclusion:.2f})")
        if inclusion > 0.2:
            reasons.append(f"Contains material specifications (inclusion: {inclusion:.2f})")
        if column > 0.3:
            reasons.append(f"Has material-like column headers (column: {column:.2f})")
        if content > 0.6:
            reasons.append(f"Good table structure and content (content: {content:.2f})")
        if content < 0.3:
            reasons.append(f"Poor table structure (content: {content:.2f})")
        
        return reasons or ["No specific indicators found"]