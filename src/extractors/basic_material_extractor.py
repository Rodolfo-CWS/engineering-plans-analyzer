"""
Basic Material Extractor - Extracts ID, Description, and Quantity from material tables
"""
import pandas as pd
from typing import List, Dict, Optional, Tuple, Set
import re
from dataclasses import dataclass

from ..analyzers.description_detector import DescriptionFieldDetector, ColumnAnalysis
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MaterialEntry:
    """Single material entry with basic extracted information"""
    row_index: int
    id_value: str
    description: str
    quantity: Optional[float]
    original_row: Dict  # Original table row data for reference


@dataclass
class ExtractionResult:
    """Results from basic material extraction"""
    entries: List[MaterialEntry]
    description_column: ColumnAnalysis
    quantity_column_index: Optional[int]
    duplicate_descriptions: List[Tuple[str, List[int]]]  # (description, list of row indices)
    extraction_metadata: Dict


class BasicMaterialExtractor:
    """
    Extracts basic material information (ID, Description, Quantity) from tables
    Implements steps 2-4 of the refined pipeline:
    - Detect description field
    - Extract ID from first column
    - Transcribe descriptions exactly as-is
    - Extract quantity values
    """
    
    def __init__(self):
        self.description_detector = DescriptionFieldDetector()
        
        # Patterns for quantity column detection
        self.quantity_headers = [
            r'qty', r'cantidad', r'cant', r'qtt',
            r'pcs', r'pieces', r'piezas', r'pc',
            r'count', r'num', r'number', r'req',
            r'required', r'requerido', r'total'
        ]
        
        # Patterns for ID validation - based on actual PDF patterns observed
        self.id_patterns = [
            r'^[a-z]\d+[a-z]*$',      # A01, B06, C12A  
            r'^\d+$',                 # 1, 2, 3
            r'^[a-z]+\d+$',           # ITEM1, POS2
            r'^\d+[a-z]$',            # 1A, 2B
            r'^[a-z]\d+[-_][a-z]+$',  # E1-BASE, E2-FRAME patterns from PDF
            r'^[a-z]+\d*$',           # E1, E2, etc.
        ]
    
    def extract_basic_materials(self, table: pd.DataFrame, 
                               user_description_column: Optional[int] = None) -> ExtractionResult:
        """
        Extract basic material information from a table
        
        Args:
            table: pandas DataFrame of the material table
            user_description_column: Optional user-specified description column index
            
        Returns:
            ExtractionResult with extracted material entries
        """
        if table.empty:
            raise ValueError("Cannot extract from empty table")
        
        logger.info(f"Starting basic extraction from table: {len(table)} rows × {len(table.columns)} columns")
        
        # Step 2: Identify description column
        if user_description_column is not None:
            # Use user-specified column
            if user_description_column >= len(table.columns):
                raise ValueError(f"User-specified column {user_description_column} out of range")
            
            description_column = ColumnAnalysis(
                column_index=user_description_column,
                column_name=str(table.columns[user_description_column]),
                avg_length=0,
                material_keywords=0,
                variability_score=0,
                confidence=1.0,  # User-specified = full confidence
                sample_values=[]
            )
            logger.info(f"Using user-specified description column: {user_description_column}")
        else:
            # Auto-detect description column
            description_column = self.description_detector.detect_description_column(table)
            logger.info(f"Auto-detected description column: {description_column.column_index}")
        
        # Detect quantity column
        quantity_column_index = self._detect_quantity_column(table)
        if quantity_column_index is not None:
            logger.info(f"Detected quantity column: {quantity_column_index}")
        else:
            logger.warning("No quantity column detected")
        
        # Extract material entries
        entries = []
        extraction_issues = []
        
        for row_idx, row in table.iterrows():
            entry, issue = self._extract_single_entry_with_debug(
                row_idx, row, description_column.column_index, quantity_column_index
            )
            if entry:
                entries.append(entry)
            elif issue:
                extraction_issues.append(issue)
        
        # Step 4: Detect duplicate descriptions
        duplicate_descriptions = self._detect_duplicate_descriptions(entries)
        
        # Log results
        logger.info(f"Extracted {len(entries)} material entries")
        if duplicate_descriptions:
            logger.warning(f"Found {len(duplicate_descriptions)} sets of duplicate descriptions")
            for desc, indices in duplicate_descriptions:
                logger.warning(f"  Duplicate: '{desc}' at rows {indices}")
        
        return ExtractionResult(
            entries=entries,
            description_column=description_column,
            quantity_column_index=quantity_column_index,
            duplicate_descriptions=duplicate_descriptions,
            extraction_metadata={
                'total_rows': len(table),
                'extracted_entries': len(entries),
                'success_rate': len(entries) / len(table) if len(table) > 0 else 0,
                'extraction_issues': extraction_issues  # Add debug info
            }
        )
    
    def _detect_quantity_column(self, table: pd.DataFrame) -> Optional[int]:
        """Detect which column contains quantity information"""
        best_score = 0
        best_column = None
        
        for i, column in enumerate(table.columns):
            score = self._score_quantity_column(table, i, str(column))
            if score > best_score:
                best_score = score
                best_column = i
        
        # Only return if score is reasonable
        return best_column if best_score > 0.3 else None
    
    def _score_quantity_column(self, table: pd.DataFrame, col_index: int, col_name: str) -> float:
        """Score a column's likelihood of containing quantities"""
        score = 0.0
        
        # Check header name
        col_name_lower = col_name.lower().strip()
        header_score = sum(1 for pattern in self.quantity_headers 
                          if re.search(pattern, col_name_lower))
        if header_score > 0:
            score += 0.5
        
        # Check content - should be mostly numeric
        column_data = table.iloc[:, col_index]
        numeric_values = 0
        valid_values = 0
        
        for value in column_data:
            if pd.notna(value) and str(value).strip():
                valid_values += 1
                # Check if it's a number (int or float)
                try:
                    float_val = float(str(value).strip())
                    if 0 < float_val <= 10000:  # Reasonable quantity range
                        numeric_values += 1
                except (ValueError, TypeError):
                    pass
        
        if valid_values > 0:
            numeric_ratio = numeric_values / valid_values
            score += numeric_ratio * 0.5
        
        return score
    
    def _extract_single_entry_with_debug(self, row_idx: int, row: pd.Series, 
                             desc_col_index: int, qty_col_index: Optional[int]) -> Tuple[Optional[MaterialEntry], Optional[str]]:
        """Extract a single material entry with debug info"""
        
        # Step 3: Extract ID from first column
        id_value = self._extract_id_value(row.iloc[0] if len(row) > 0 else None)
        if not id_value:
            issue = f"Row {row_idx}: No valid ID found (value: '{row.iloc[0] if len(row) > 0 else 'empty'}')"
            logger.debug(issue)
            return None, issue
        
        # Extract description (transcribe exactly as-is)
        if desc_col_index >= len(row):
            issue = f"Row {row_idx}: Description column index {desc_col_index} out of range"
            logger.warning(issue)
            return None, issue
        
        description = self._extract_description(row.iloc[desc_col_index])
        if not description:
            issue = f"Row {row_idx}: Empty description (value: '{row.iloc[desc_col_index] if desc_col_index < len(row) else 'out of range'}')"
            logger.debug(issue)
            return None, issue
        
        # Extract quantity if available
        quantity = None
        if qty_col_index is not None and qty_col_index < len(row):
            quantity = self._extract_quantity(row.iloc[qty_col_index])
        
        # Create original row dict for reference
        original_row = {str(col): row.iloc[i] for i, col in enumerate(row.index)}
        
        entry = MaterialEntry(
            row_index=row_idx,
            id_value=id_value,
            description=description,
            quantity=quantity,
            original_row=original_row
        )
        
        logger.debug(f"Row {row_idx}: Extracted - ID: '{id_value}', Desc: '{description[:50]}...', Qty: {quantity}")
        return entry, None

    def _extract_single_entry(self, row_idx: int, row: pd.Series, 
                             desc_col_index: int, qty_col_index: Optional[int]) -> Optional[MaterialEntry]:
        """Extract a single material entry from a table row"""
        
        # Step 3: Extract ID from first column
        id_value = self._extract_id_value(row.iloc[0] if len(row) > 0 else None)
        if not id_value:
            logger.debug(f"Row {row_idx}: No valid ID found, skipping")
            return None
        
        # Extract description (transcribe exactly as-is)
        if desc_col_index >= len(row):
            logger.warning(f"Row {row_idx}: Description column index {desc_col_index} out of range")
            return None
        
        description = self._extract_description(row.iloc[desc_col_index])
        if not description:
            logger.debug(f"Row {row_idx}: Empty description, skipping")
            return None
        
        # Extract quantity if available
        quantity = None
        if qty_col_index is not None and qty_col_index < len(row):
            quantity = self._extract_quantity(row.iloc[qty_col_index])
        
        # Create original row dict for reference
        original_row = {str(col): row.iloc[i] for i, col in enumerate(row.index)}
        
        entry = MaterialEntry(
            row_index=row_idx,
            id_value=id_value,
            description=description,
            quantity=quantity,
            original_row=original_row
        )
        
        logger.debug(f"Row {row_idx}: Extracted - ID: '{id_value}', Desc: '{description[:50]}...', Qty: {quantity}")
        return entry
    
    def _extract_id_value(self, id_cell) -> Optional[str]:
        """Extract ID value from first column, handling various formats"""
        if pd.isna(id_cell):
            return None
        
        id_str = str(id_cell).strip()
        if not id_str:
            return None
        
        # Check if it matches expected ID patterns
        for pattern in self.id_patterns:
            if re.match(pattern, id_str.lower()):
                return id_str
        
        # If no pattern matches, still accept non-empty strings
        # (user may have custom ID formats)
        # Be more permissive - accept anything that looks like an identifier
        if 1 <= len(id_str) <= 30:  # Very permissive length limit
            # Skip obvious non-ID values
            if id_str.lower() not in ['total', 'sum', 'subtotal', 'qty', 'description', 'item']:
                return id_str
        
        return None
    
    def _extract_description(self, desc_cell) -> Optional[str]:
        """Extract description exactly as-is, preserving original formatting"""
        if pd.isna(desc_cell):
            return None
        
        description = str(desc_cell).strip()
        
        # Only filter out completely empty descriptions
        if not description:
            return None
        
        # Return exactly as-is, preserving all formatting and special characters
        return description
    
    def _extract_quantity(self, qty_cell) -> Optional[float]:
        """Extract quantity value from cell"""
        if pd.isna(qty_cell):
            return None
        
        qty_str = str(qty_cell).strip()
        if not qty_str:
            return None
        
        # Try to convert to number
        try:
            quantity = float(qty_str)
            # Validate reasonable range
            if 0 < quantity <= 10000:
                return quantity
            else:
                logger.debug(f"Quantity {quantity} outside reasonable range")
                return None
        except (ValueError, TypeError):
            logger.debug(f"Could not convert '{qty_str}' to quantity")
            return None
    
    def _detect_duplicate_descriptions(self, entries: List[MaterialEntry]) -> List[Tuple[str, List[int]]]:
        """Detect descriptions that appear multiple times"""
        description_map = {}
        
        # Group entries by description
        for entry in entries:
            desc = entry.description.strip().lower()
            if desc not in description_map:
                description_map[desc] = []
            description_map[desc].append(entry.row_index)
        
        # Find duplicates
        duplicates = []
        for original_desc, row_indices in description_map.items():
            if len(row_indices) > 1:
                # Find the original case description from first occurrence
                original_case = next(e.description for e in entries if e.description.strip().lower() == original_desc)
                duplicates.append((original_case, row_indices))
        
        return duplicates
    
    def create_structured_table(self, extraction_result: ExtractionResult) -> pd.DataFrame:
        """
        Create the pre-made structured table with extracted data
        Columns: ID | Descripción | Cantidad | Largo | Ancho | Espesor
        """
        structured_data = []
        
        for entry in extraction_result.entries:
            structured_data.append({
                'ID': entry.id_value,
                'Descripción': entry.description,  # Transcribed exactly as-is
                'Cantidad': entry.quantity if entry.quantity is not None else '',
                'Largo': '',  # Empty for now - will be filled by AI estimation
                'Ancho': '',  # Empty for now - will be filled by AI estimation
                'Espesor': ''  # Empty for now - will be filled by AI estimation
            })
        
        return pd.DataFrame(structured_data)