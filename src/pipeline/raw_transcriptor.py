"""
Raw Transcriptor - Stage 2: Direct transcription of ID, Description, and Quantity
"""
import pandas as pd
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from .table_detector import DetectedTable
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RawMaterial:
    """Raw material entry with transcribed data"""
    row_index: int
    id_value: str
    description: str
    quantity: Optional[str]  # Keep as string to preserve original format
    source_page: int
    source_table: int
    original_row: Dict[str, str]  # All original columns for reference
    material_info: Optional[str] = None  # Additional material/standard info
    size_info: Optional[str] = None      # Rough size/dimension info from separate columns


@dataclass
class ColumnMapping:
    """Mapping of table columns to material attributes"""
    id_column: int
    description_column: int
    quantity_column: Optional[int]
    material_column: Optional[int] = None   # Material/standard info column
    size_column: Optional[int] = None       # Rough size column
    confidence: float = 0.0
    reasoning: str = ""


@dataclass
class TranscriptionResult:
    """Results from transcription process"""
    materials: List[RawMaterial]
    column_mapping: ColumnMapping
    total_processed: int
    success_rate: float
    warnings: List[str]


class RawTranscriptor:
    """
    Stage 2: Direct transcription without interpretation
    Maps table columns to ID, Description, Quantity and transcribes exactly as-is
    """
    
    def __init__(self):
        # Enhanced column header patterns for automatic detection (German-Spanish-English)
        self.id_headers = [
            r'pos\.?', r'position', r'^id$', r'^item$', r'^no\.?$', r'^num\.?$',
            r'^part\s*no$', r'^elemento$', r'^\#$', r'^teil\s*nr',
            r'pos\s*nr', r'position\s*nr'
        ]

        self.description_headers = [
            r'desc', r'description', r'descripcion', r'material', r'component',
            r'elemento', r'detalle', r'item\s*desc', r'benennung', r'part[\-\s]*name',
            r'teil[\-\s]*name', r'bezeichnung', r'werkstoff', r'material.*description',
            r'din[\-\s]*normbez', r'standard.*description'
        ]

        self.quantity_headers = [
            r'qty', r'quantity', r'cantidad', r'cant', r'pcs', r'pieces',
            r'count', r'num', r'req', r'required', r'total', r'st[uü]ck',
            r'anzahl', r'menge', r'st\.?$'
        ]

        # Additional column types for enhanced detection
        self.material_headers = [
            r'werkstoff', r'material', r'din.*normbez', r'astm', r'standard'
        ]

        self.size_headers = [
            r'rohma[sß]', r'rough.*size', r'dimension', r'size', r'medida',
            r'tama[nñ]o', r'abmessung'
        ]
    
    def transcribe_tables(self, detected_tables: List[DetectedTable]) -> List[TranscriptionResult]:
        """
        Transcribe all detected tables to raw material data
        
        Args:
            detected_tables: List of tables from TableDetector
            
        Returns:
            List of TranscriptionResult objects
        """
        logger.info(f"Starting transcription of {len(detected_tables)} tables")
        
        results = []
        
        for table in detected_tables:
            try:
                logger.info(f"Transcribing table {table.table_index} from page {table.page_number}")
                result = self._transcribe_single_table(table)
                results.append(result)
                
                logger.info(f"Table {table.table_index}: Transcribed {len(result.materials)} materials "
                           f"(success rate: {result.success_rate:.1%})")
                
            except Exception as e:
                logger.error(f"Error transcribing table {table.table_index}: {e}")
                
                # Create empty result for failed table
                results.append(TranscriptionResult(
                    materials=[],
                    column_mapping=ColumnMapping(0, 1, None, 0.0, f"Error: {str(e)}"),
                    total_processed=0,
                    success_rate=0.0,
                    warnings=[f"Failed to process table: {str(e)}"]
                ))
        
        logger.info(f"Transcription completed: {len(results)} tables processed")
        return results
    
    def _transcribe_single_table(self, table: DetectedTable) -> TranscriptionResult:
        """Transcribe a single table to raw materials"""
        
        df = table.table_data
        if df.empty:
            return self._empty_result("Table is empty")
        
        # Step 1: Identify column mapping
        column_mapping = self._identify_columns(df)
        logger.debug(f"Column mapping: ID={column_mapping.id_column}, "
                    f"Desc={column_mapping.description_column}, "
                    f"Qty={column_mapping.quantity_column}")
        
        # Step 2: Transcribe each row
        materials = []
        warnings = []
        
        for row_idx, (_, row) in enumerate(df.iterrows()):
            try:
                material = self._transcribe_row(
                    row, row_idx, column_mapping, table.page_number, table.table_index
                )
                
                if material:
                    materials.append(material)
                else:
                    warnings.append(f"Row {row_idx + 1}: Could not extract valid material")
                    
            except Exception as e:
                warnings.append(f"Row {row_idx + 1}: Error processing - {str(e)}")
                logger.debug(f"Row processing error: {e}")
        
        # Calculate success rate
        success_rate = len(materials) / len(df) if len(df) > 0 else 0.0
        
        return TranscriptionResult(
            materials=materials,
            column_mapping=column_mapping,
            total_processed=len(df),
            success_rate=success_rate,
            warnings=warnings
        )
    
    def _identify_columns(self, df: pd.DataFrame) -> ColumnMapping:
        """Identify which columns correspond to ID, Description, and Quantity"""

        # Strategy 0: Check for malformed table structure and try to fix
        malformed_mapping = self._handle_malformed_table(df)
        if malformed_mapping:
            return malformed_mapping

        # Strategy 1: Try to match by column headers
        if hasattr(df, 'columns') and len(df.columns) > 0:
            header_mapping = self._match_by_headers(df.columns)
            if header_mapping and header_mapping.confidence > 0.5:
                return header_mapping

        # Strategy 2: Analyze content patterns
        content_mapping = self._match_by_content(df)
        if content_mapping and content_mapping.confidence > 0.3:
            return content_mapping

        # Strategy 3: Default assumption (ID=col0, Description=col1, Quantity=col2)
        return self._default_mapping(df)

    def _handle_malformed_table(self, df: pd.DataFrame) -> Optional[ColumnMapping]:
        """Handle tables with malformed structure, particularly Page 4 type issues"""

        if len(df) < 2 or len(df.columns) < 2:
            return None

        # Check if this looks like a malformed table from text extraction
        # Common signs: Very short tables with mixed data types in unexpected places

        # Look for numeric data in description columns and dimensional data mixed up
        potential_issues = 0

        for col_idx in range(min(3, len(df.columns))):  # Check first 3 columns
            col_data = df.iloc[:, col_idx].astype(str)

            # Check for mixed patterns that suggest malformed extraction
            numeric_only_rows = 0
            dimension_patterns = 0
            material_refs = 0

            for value in col_data:
                val_lower = str(value).lower().strip()

                # Count rows that are just numbers (likely wrong mapping)
                if val_lower.isdigit() and len(val_lower) <= 4:
                    numeric_only_rows += 1

                # Count dimensional patterns in wrong places
                if any(pattern in val_lower for pattern in ['x ', ' x', '"', 'astm', 'cal.']):
                    dimension_patterns += 1

                # Count material references
                if any(pattern in val_lower for pattern in ['placa', 'ptr', 'solera', 'tubo']):
                    material_refs += 1

            # If first column has lots of just numbers, might be malformed
            if col_idx == 0 and numeric_only_rows > len(col_data) * 0.5:
                potential_issues += 1

            # If non-first column has material references, might be misaligned
            if col_idx > 0 and material_refs > 0:
                potential_issues += 1

        # If table looks malformed, try alternate mapping strategies
        if potential_issues >= 2:
            logger.warning("Detected potentially malformed table structure, applying corrective mapping")

            # Strategy: Look for actual material descriptions and use those as basis
            best_desc_col = None
            best_desc_score = 0

            for col_idx in range(len(df.columns)):
                col_data = df.iloc[:, col_idx].astype(str)
                material_score = 0

                for value in col_data:
                    val_lower = str(value).lower().strip()
                    if any(pattern in val_lower for pattern in [
                        'placa', 'ptr', 'solera', 'tubo', 'angulo', 'lamina', 'remache'
                    ]):
                        material_score += 1

                if material_score > best_desc_score:
                    best_desc_score = material_score
                    best_desc_col = col_idx

            if best_desc_col is not None and best_desc_score > 0:
                # Use the column with material descriptions as description
                # Try to find ID column (usually before description)
                id_col = max(0, best_desc_col - 1) if best_desc_col > 0 else 0

                # Try to find quantity column (usually after description)
                qty_col = best_desc_col + 1 if best_desc_col + 1 < len(df.columns) else None

                return ColumnMapping(
                    id_column=id_col,
                    description_column=best_desc_col,
                    quantity_column=qty_col,
                    confidence=0.6,
                    reasoning=f"Malformed table correction: Found materials in col {best_desc_col}"
                )

        return None

    def _match_by_headers(self, columns) -> Optional[ColumnMapping]:
        """Match columns by header names with enhanced multi-line header support"""

        id_col = None
        desc_col = None
        qty_col = None
        matches = 0

        logger.debug(f"Analyzing {len(columns)} column headers for mapping")

        for i, col_name in enumerate(columns):
            # Clean up multi-line headers and normalize
            col_str = str(col_name).lower().strip()
            col_str = re.sub(r'\s+', ' ', col_str)  # Normalize whitespace
            col_str = col_str.replace('\n', ' ')  # Replace newlines with spaces

            logger.debug(f"Column {i}: '{col_str}'")

            # Check for ID patterns
            if id_col is None:
                for pattern in self.id_headers:
                    if re.search(pattern, col_str, re.IGNORECASE):
                        id_col = i
                        matches += 1
                        logger.debug(f"ID column found at {i}: '{col_str}' matched '{pattern}'")
                        break

            # Check for Description patterns
            if desc_col is None:
                for pattern in self.description_headers:
                    if re.search(pattern, col_str, re.IGNORECASE):
                        desc_col = i
                        matches += 1
                        logger.debug(f"Description column found at {i}: '{col_str}' matched '{pattern}'")
                        break

            # Check for Quantity patterns
            if qty_col is None:
                for pattern in self.quantity_headers:
                    if re.search(pattern, col_str, re.IGNORECASE):
                        qty_col = i
                        matches += 1
                        logger.debug(f"Quantity column found at {i}: '{col_str}' matched '{pattern}'")
                        break

        # Look for additional columns (material, size)
        material_col = None
        size_col = None

        for i, col_name in enumerate(columns):
            col_str = str(col_name).lower().strip().replace('\n', ' ')

            # Check for Material/Standard patterns
            if material_col is None:
                for pattern in self.material_headers:
                    if re.search(pattern, col_str, re.IGNORECASE):
                        material_col = i
                        logger.debug(f"Material column found at {i}: '{col_str}' matched '{pattern}'")
                        break

            # Check for Size patterns
            if size_col is None:
                for pattern in self.size_headers:
                    if re.search(pattern, col_str, re.IGNORECASE):
                        size_col = i
                        logger.debug(f"Size column found at {i}: '{col_str}' matched '{pattern}'")
                        break

        # Enhanced fallback: if we found ID but no description, look for the best description candidate
        if id_col is not None and desc_col is None:
            desc_candidates = []
            for i, col_name in enumerate(columns):
                if i == id_col:  # Skip ID column
                    continue
                col_str = str(col_name).lower().strip().replace('\n', ' ')

                # Score based on likely description content
                score = 0
                if 'name' in col_str:
                    score += 3
                if any(word in col_str for word in ['desc', 'material', 'part', 'component']):
                    score += 2
                if len(col_str) > 10:  # Longer names more likely to be descriptions
                    score += 1

                if score > 0:
                    desc_candidates.append((i, score, col_str))

            if desc_candidates:
                # Pick the highest scoring candidate
                desc_candidates.sort(key=lambda x: x[1], reverse=True)
                desc_col = desc_candidates[0][0]
                matches += 0.5  # Partial match
                logger.debug(f"Description column inferred at {desc_col}: '{desc_candidates[0][2]}'")

        # Need at least ID and Description
        if id_col is not None and desc_col is not None:
            confidence = min(matches / 5.0, 1.0)  # Max 5 possible matches now
            return ColumnMapping(
                id_column=id_col,
                description_column=desc_col,
                quantity_column=qty_col,
                material_column=material_col,
                size_column=size_col,
                confidence=confidence,
                reasoning=f"Header matching: {matches}/5 patterns matched (ID:{id_col}, Desc:{desc_col}, Qty:{qty_col}, Mat:{material_col}, Size:{size_col})"
            )

        logger.debug(f"Header matching failed: ID={id_col}, Desc={desc_col}, Qty={qty_col}")
        return None
    
    def _match_by_content(self, df: pd.DataFrame) -> Optional[ColumnMapping]:
        """Match columns by analyzing content patterns"""
        
        if len(df) < 2:
            return None
        
        column_scores = {}
        
        for col_idx in range(len(df.columns)):
            column_data = df.iloc[:, col_idx].astype(str)
            
            # Score for ID column (short alphanumeric, often starts with letter+number)
            id_score = self._score_id_column(column_data)
            
            # Score for description column (longer text, contains material keywords)
            desc_score = self._score_description_column(column_data)
            
            # Score for quantity column (numeric values)
            qty_score = self._score_quantity_column(column_data)
            
            column_scores[col_idx] = {
                'id': id_score,
                'description': desc_score,
                'quantity': qty_score
            }
        
        # Find best matches
        id_col = max(column_scores.keys(), key=lambda x: column_scores[x]['id'])
        desc_col = max(column_scores.keys(), key=lambda x: column_scores[x]['description'])
        
        # Find quantity column (excluding ID and description columns)
        qty_candidates = [col for col in column_scores.keys() if col != id_col and col != desc_col]
        qty_col = max(qty_candidates, key=lambda x: column_scores[x]['quantity']) if qty_candidates else None
        
        # Check minimum confidence thresholds
        id_confidence = column_scores[id_col]['id']
        desc_confidence = column_scores[desc_col]['description']
        
        if id_confidence > 0.3 and desc_confidence > 0.3:
            overall_confidence = (id_confidence + desc_confidence) / 2
            return ColumnMapping(
                id_column=id_col,
                description_column=desc_col,
                quantity_column=qty_col,
                confidence=overall_confidence,
                reasoning=f"Content analysis: ID={id_confidence:.2f}, Desc={desc_confidence:.2f}"
            )
        
        return None
    
    def _score_id_column(self, column_data: pd.Series) -> float:
        """Score how likely a column is to contain IDs"""
        score = 0.0
        valid_values = column_data.dropna()
        
        if len(valid_values) == 0:
            return 0.0
        
        # Check average length (IDs are typically short)
        avg_length = valid_values.str.len().mean()
        if 1 <= avg_length <= 10:
            score += 0.3
        elif avg_length <= 20:
            score += 0.1
        
        # Check for alphanumeric patterns (E1, A01, etc.)
        alphanumeric_count = valid_values.str.match(r'^[A-Z]?\d+[A-Z]?$', case=False).sum()
        if len(valid_values) > 0:
            score += (alphanumeric_count / len(valid_values)) * 0.4
        
        # Check for uniqueness (IDs should be mostly unique)
        uniqueness = len(valid_values.unique()) / len(valid_values)
        score += uniqueness * 0.3
        
        return score
    
    def _score_description_column(self, column_data: pd.Series) -> float:
        """Score how likely a column is to contain descriptions"""
        score = 0.0
        valid_values = column_data.dropna()
        
        if len(valid_values) == 0:
            return 0.0
        
        # Check average length (descriptions are typically longer)
        avg_length = valid_values.str.len().mean()
        if avg_length >= 20:
            score += 0.3
        elif avg_length >= 10:
            score += 0.1
        
        # Check for material keywords
        all_text = ' '.join(valid_values.values).lower()
        material_keywords = ['ptr', 'placa', 'tubo', 'steel', 'acero', 'material', 'plate', 'beam']
        keyword_matches = sum(1 for keyword in material_keywords if keyword in all_text)
        if keyword_matches > 0:
            score += min(keyword_matches / 5, 0.4)
        
        # Check for variability (descriptions should be diverse)
        uniqueness = len(valid_values.unique()) / len(valid_values)
        score += uniqueness * 0.3
        
        return score
    
    def _score_quantity_column(self, column_data: pd.Series) -> float:
        """Score how likely a column is to contain quantities"""
        score = 0.0
        valid_values = column_data.dropna()
        
        if len(valid_values) == 0:
            return 0.0
        
        # Check for numeric values
        numeric_count = 0
        for value in valid_values:
            try:
                float_val = float(str(value).strip())
                if 0 < float_val <= 1000:  # Reasonable quantity range
                    numeric_count += 1
            except:
                pass
        
        if len(valid_values) > 0:
            score = numeric_count / len(valid_values)
        
        return score
    
    def _default_mapping(self, df: pd.DataFrame) -> ColumnMapping:
        """Use default column mapping as fallback"""
        
        # Default assumption: ID=0, Description=1, Quantity=2 (if available)
        qty_col = 2 if len(df.columns) > 2 else None
        
        return ColumnMapping(
            id_column=0,
            description_column=1,
            quantity_column=qty_col,
            confidence=0.2,
            reasoning="Default mapping (fallback)"
        )
    
    def _transcribe_row(self, row: pd.Series, row_idx: int, mapping: ColumnMapping,
                       page_number: int, table_index: int) -> Optional[RawMaterial]:
        """Transcribe a single row to RawMaterial"""
        
        # Extract ID (required)
        if mapping.id_column >= len(row):
            return None
        
        id_value = str(row.iloc[mapping.id_column]).strip()
        if not id_value or id_value.lower() in ['nan', 'none', '']:
            return None
        
        # Skip header rows
        if self._is_header_row(id_value):
            return None
        
        # Extract Description (required)
        if mapping.description_column >= len(row):
            return None
        
        description = str(row.iloc[mapping.description_column]).strip()
        if not description or description.lower() in ['nan', 'none', '']:
            return None
        
        # Skip header rows based on description
        if self._is_header_row(description):
            return None

        # Enhanced filtering for invalid rows
        if self._is_invalid_material_row(id_value, description):
            return None
        
        # Extract Quantity (optional)
        quantity = None
        if mapping.quantity_column is not None and mapping.quantity_column < len(row):
            qty_value = str(row.iloc[mapping.quantity_column]).strip()
            if qty_value and qty_value.lower() not in ['nan', 'none', '']:
                # Clean quantity value
                qty_value = self._clean_quantity_value(qty_value)
                if qty_value:
                    quantity = qty_value

        # Extract Material Info (optional)
        material_info = None
        if mapping.material_column is not None and mapping.material_column < len(row):
            mat_value = str(row.iloc[mapping.material_column]).strip()
            if mat_value and mat_value.lower() not in ['nan', 'none', '']:
                material_info = mat_value

        # Extract Size Info (optional)
        size_info = None
        if mapping.size_column is not None and mapping.size_column < len(row):
            size_value = str(row.iloc[mapping.size_column]).strip()
            if size_value and size_value.lower() not in ['nan', 'none', '']:
                size_info = size_value

        # Create original row dictionary
        original_row = {}
        for i, value in enumerate(row):
            original_row[f"col_{i}"] = str(value).strip()

        return RawMaterial(
            row_index=row_idx,
            id_value=id_value,
            description=description,
            quantity=quantity,
            source_page=page_number,
            source_table=table_index,
            original_row=original_row,
            material_info=material_info,
            size_info=size_info
        )
    
    def _is_header_row(self, value: str) -> bool:
        """Check if a value appears to be a header rather than material data (enhanced)"""

        value_lower = value.lower().strip()

        # Pure header patterns (exact matches or very close)
        exact_header_patterns = [
            'id', 'item', 'pos', 'position', 'elemento', 'no.', 'num', 'number',
            'description', 'descripcion', 'material', 'desc',
            'quantity', 'cantidad', 'qty', 'cant', 'pcs', 'pieces',
            'scale', 'date', 'rev', 'revision',
            'project', 'drawing', 'sheet', 'size'
        ]

        # Only flag if value is exactly a header pattern OR very short and header-like
        if value_lower in exact_header_patterns:
            return True

        # Enhanced patterns for BMW-style headers (only very clear header text)
        bmw_header_patterns = [
            'part-name\nwerkstoff', 'standard description\nnorm-kurzbezeichnung',
            'short descr.standard', 'rough size(mm)\nbestellbez',
            'order descr.\nbemerkung', 'company\nersatz'
        ]

        # Check for BMW-style header patterns (only multi-line header combinations)
        if any(pattern in value_lower for pattern in bmw_header_patterns):
            return True

        # Flag multi-line header text that contains multiple header keywords
        if '\n' in value_lower:
            header_keyword_count = sum(1 for pattern in exact_header_patterns + bmw_header_patterns
                                     if pattern in value_lower)
            if header_keyword_count >= 2:  # Multiple header keywords = likely header
                return True

        # Flag obviously non-material content (enhanced)
        non_material_phrases = [
            'stuck\nquantity', 'drawn\nby', 'checked\nby', 'approved\nby',
            'revision\ndate', 'drawing\nnumber', 'catia v5', 'dolly-b',
            'otation\nny', 'ersatz\nspare', 'name\nwerkstoff'
        ]

        if any(phrase in value_lower for phrase in non_material_phrases):
            return True

        # Flag rows that are mostly formatting characters or separators
        if len(value_lower.replace('-', '').replace('_', '').replace(' ', '').replace('\n', '')) <= 2:
            return True

        # Flag header-like text with specific BMW patterns
        if any(pattern in value_lower for pattern in [
            'quantity\ngez.\ndrawn', 'mirror\nbenennung', 'standard\ndescription'
        ]):
            return True

        return False

    def _is_invalid_material_row(self, id_value: str, description: str) -> bool:
        """Check if a row is invalid and should be filtered out (less aggressive)"""

        id_lower = id_value.lower().strip()
        desc_lower = description.lower().strip()

        # Only filter if BOTH ID and description are problematic
        # Filter rows with only dashes or separators IN BOTH FIELDS
        if (all(c in '-_= \n\t' for c in id_lower) and all(c in '-_= \n\t' for c in desc_lower)):
            return True

        # Filter rows where BOTH fields are mostly separators (more lenient)
        if (len(id_lower.replace('-', '').replace('_', '').replace(' ', '').replace('\n', '')) <= 1 and
            len(desc_lower.replace('-', '').replace('_', '').replace(' ', '').replace('\n', '')) <= 1):
            return True

        # Filter specific BMW document artifacts (be more specific)
        if (id_lower in ['catia v5', 'dolly-b'] or
            desc_lower in ['catia v5 r24', 'dolly-b']):
            return True

        # Only filter completely malformed entries, not partial ones
        if (id_lower.startswith('otation\nny') or
            desc_lower.startswith('name\nwerkstoff')):
            return True

        return False

    def _clean_quantity_value(self, qty_value: str) -> Optional[str]:
        """Clean and validate quantity value (enhanced)"""

        if not qty_value or pd.isna(qty_value):
            return None

        qty_str = str(qty_value).strip()
        qty_clean = qty_str.lower()

        # Filter out header-related text (enhanced)
        header_keywords = [
            'stuck', 'drawn', 'quantity', 'scale', 'date', 'rev', 'revision',
            'gez', 'spb', 'mirror', 'part-name', 'werkstoff', 'material',
            'standard', 'description', 'rough', 'size', 'order', 'notation',
            'company', 'spare', 'ersatz', 'catia', 'dolly'
        ]

        if any(keyword in qty_clean for keyword in header_keywords):
            return None

        # Filter out obviously non-quantity values
        if any(pattern in qty_clean for pattern in [
            '---', '--', 'x ', ' x', 'astm', 'a-36', 'epdm', 'allen', 'hex',
            'plana', 'giratoria', 'caster', 'colson', 'antiestatica',
            'taladrante', 'ial', 'ation', 'especial'
        ]):
            return None

        # Try to extract numeric value (enhanced pattern)
        import re

        # Look for pure numbers first
        number_match = re.search(r'^\s*(\d+(?:\.\d+)?)\s*$', qty_str)
        if number_match:
            return number_match.group(1)

        # Look for numbers at the beginning
        number_match = re.search(r'^(\d+(?:\.\d+)?)', qty_str)
        if number_match:
            # Check if the rest contains non-quantity text
            remaining = qty_str[number_match.end():].lower().strip()
            if not any(bad in remaining for bad in ['x', '"', "'", 'cal', 'astm', 'epdm']):
                return number_match.group(1)

        # If original value looks numeric, return it
        try:
            float(qty_str)
            return qty_str
        except ValueError:
            return None
    
    def _empty_result(self, reason: str) -> TranscriptionResult:
        """Create empty result with reason"""
        return TranscriptionResult(
            materials=[],
            column_mapping=ColumnMapping(0, 1, None, 0.0, reason),
            total_processed=0,
            success_rate=0.0,
            warnings=[reason]
        )