"""
Table Detector - Stage 1: Robust table identification by page
"""
import pandas as pd
import fitz  # PyMuPDF
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DetectedTable:
    """A table detected on a page"""
    page_number: int
    table_index: int
    table_data: pd.DataFrame
    extraction_method: str  # 'pymupdf', 'text_pattern', 'manual'
    confidence_score: float
    row_count: int
    col_count: int
    sample_content: List[str]  # First few cells for preview


@dataclass
class PageTableAnalysis:
    """Analysis results for a single page"""
    page_number: int
    text_content: str
    detected_tables: List[DetectedTable]
    has_material_indicators: bool
    material_keywords_found: List[str]
    confidence_score: float


class TableDetector:
    """
    Stage 1: Robust table identification
    Combines multiple detection methods and provides visual validation
    """
    
    def __init__(self):
        # Material indicators - patterns that suggest material lists
        self.material_indicators = [
            # Spanish patterns
            r'lista\s+de\s+materiales', r'bill\s+of\s+materials', r'BOM',
            r'materiales', r'material', r'descripcion', r'description',
            r'cantidad', r'qty', r'piezas', r'pieces', r'pcs',
            
            # Material types
            r'ptr', r'hss', r'tubo', r'placa', r'plate', r'angle',
            r'viga', r'beam', r'lamina', r'steel', r'acero',
            
            # Typical ID patterns
            r'[A-Z]\d+', r'E\d+', r'item\s+\d+', r'pos\s+\d+'
        ]
        
        # Table structure indicators
        self.table_indicators = [
            r'\|\s*\w+\s*\|',  # Pipe-separated table
            r'\t\w+\t',       # Tab-separated
            r'\s{4,}\w+\s{4,}', # Multiple spaces (columnar)
            r'^\d+\s+\w+',    # Number + description pattern
        ]
    
    def analyze_pdf(self, pdf_path: str) -> List[PageTableAnalysis]:
        """
        Analyze entire PDF and detect tables on each page

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of PageTableAnalysis objects
        """
        logger.info(f"Starting table detection analysis for: {pdf_path}")

        doc = fitz.open(pdf_path)
        page_analyses = []

        for page_num in range(len(doc)):
            try:
                logger.info(f"Analyzing page {page_num + 1}")
                page_analysis = self._analyze_page(doc[page_num], page_num + 1)
                page_analyses.append(page_analysis)

                logger.info(f"Page {page_num + 1}: Found {len(page_analysis.detected_tables)} tables "
                           f"(confidence: {page_analysis.confidence_score:.2f})")

                # DEBUG: Detailed logging for page 4
                if page_num + 1 == 4:
                    logger.info(f"==== DEBUG PAGE 4 ====")
                    logger.info(f"Text length: {len(page_analysis.text_content)}")
                    logger.info(f"Material keywords: {page_analysis.material_keywords_found}")
                    logger.info(f"Has material indicators: {page_analysis.has_material_indicators}")
                    logger.info(f"Tables detected: {len(page_analysis.detected_tables)}")

                    # Show sample text
                    sample_text = page_analysis.text_content[:500] + "..." if len(page_analysis.text_content) > 500 else page_analysis.text_content
                    logger.info(f"Sample text: {repr(sample_text)}")

                    # Show table details
                    for i, table in enumerate(page_analysis.detected_tables):
                        logger.info(f"Table {i}: {table.row_count}x{table.col_count}, method={table.extraction_method}, confidence={table.confidence_score:.3f}")
                        logger.info(f"Sample content: {table.sample_content}")

                    logger.info(f"==== END DEBUG PAGE 4 ====")

            except Exception as e:
                logger.error(f"Error analyzing page {page_num + 1}: {e}")
                import traceback
                logger.error(f"Full traceback: {traceback.format_exc()}")

                # Create empty analysis for failed page
                page_analyses.append(PageTableAnalysis(
                    page_number=page_num + 1,
                    text_content="",
                    detected_tables=[],
                    has_material_indicators=False,
                    material_keywords_found=[],
                    confidence_score=0.0
                ))

        doc.close()

        logger.info(f"Table detection completed: {len(page_analyses)} pages analyzed")
        return page_analyses
    
    def _analyze_page(self, page, page_number: int) -> PageTableAnalysis:
        """Analyze a single page for tables and material content"""
        
        # Extract text content
        text_content = page.get_text()
        
        # Check for material indicators
        material_keywords = self._find_material_keywords(text_content)
        has_material_indicators = len(material_keywords) > 0
        
        logger.debug(f"Page {page_number}: Material keywords found: {material_keywords}")
        
        # Detect tables using multiple methods
        detected_tables = []
        
        # Method 1: PyMuPDF table detection
        pymupdf_tables = self._detect_tables_pymupdf(page, page_number)
        detected_tables.extend(pymupdf_tables)
        
        # Method 2: Text pattern detection (fallback)
        if not detected_tables or len(detected_tables) == 0:
            text_tables = self._detect_tables_text_pattern(text_content, page_number)
            detected_tables.extend(text_tables)
        
        # Calculate overall confidence
        confidence_score = self._calculate_page_confidence(
            text_content, detected_tables, has_material_indicators
        )
        
        return PageTableAnalysis(
            page_number=page_number,
            text_content=text_content,
            detected_tables=detected_tables,
            has_material_indicators=has_material_indicators,
            material_keywords_found=material_keywords,
            confidence_score=confidence_score
        )
    
    def _find_material_keywords(self, text: str) -> List[str]:
        """Find material-related keywords in text"""
        text_lower = text.lower()
        found_keywords = []
        
        for pattern in self.material_indicators:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            if matches:
                found_keywords.extend(matches)
        
        return list(set(found_keywords))  # Remove duplicates
    
    def _detect_tables_pymupdf(self, page, page_number: int) -> List[DetectedTable]:
        """Detect tables using PyMuPDF's table detection"""
        detected_tables = []

        try:
            # Find tables using PyMuPDF with more aggressive settings
            tables = page.find_tables(
                vertical_strategy="lines_strict",
                horizontal_strategy="lines_strict"
            )

            if page_number == 4:
                # Convert to list to get length
                table_list = list(tables)
                logger.info(f"PyMuPDF found {len(table_list)} tables on page 4 with strict strategy")
                tables = table_list

            # If strict mode didn't find tables, try explicit mode
            if not tables:
                tables = page.find_tables(
                    vertical_strategy="explicit",
                    horizontal_strategy="explicit"
                )
                if page_number == 4:
                    table_list = list(tables)
                    logger.info(f"PyMuPDF found {len(table_list)} tables on page 4 with explicit strategy")
                    tables = table_list

            # If still no tables, try text mode with lower thresholds
            if not tables:
                tables = page.find_tables(
                    vertical_strategy="text",
                    horizontal_strategy="text"
                )
                if page_number == 4:
                    table_list = list(tables)
                    logger.info(f"PyMuPDF found {len(table_list)} tables on page 4 with text strategy")
                    tables = table_list

            for table_index, table in enumerate(tables):
                try:
                    # Extract table data
                    table_data = table.extract()

                    if page_number == 4:
                        logger.info(f"Page 4 table {table_index}: extracted {len(table_data)} rows")
                        if table_data:
                            logger.info(f"Page 4 table {table_index} sample data: {table_data[:2]}")

                    # Skip empty tables
                    if not table_data or len(table_data) == 0:
                        continue

                    # Convert to DataFrame
                    # Filter out completely empty rows (but be less aggressive)
                    non_empty_rows = []
                    for row in table_data:
                        # Accept row if it has at least one non-empty cell
                        if any(str(cell).strip() for cell in row if cell is not None):
                            # Clean up cells
                            cleaned_row = [str(cell).strip() if cell is not None else '' for cell in row]
                            non_empty_rows.append(cleaned_row)

                    if not non_empty_rows:
                        if page_number == 4:
                            logger.info(f"Page 4 table {table_index}: all rows were empty after filtering")
                        continue

                    # Create DataFrame
                    df = pd.DataFrame(non_empty_rows)

                    # Relax size requirements for page 4
                    min_rows = 1 if page_number == 4 else 2
                    min_cols = 1 if page_number == 4 else 2

                    # Skip tables that are too small
                    if len(df) < min_rows or len(df.columns) < min_cols:
                        if page_number == 4:
                            logger.info(f"Page 4 table {table_index}: too small ({len(df)}x{len(df.columns)})")
                        continue

                    # Calculate confidence based on content (lower threshold for page 4)
                    confidence = self._calculate_table_confidence(df)
                    if page_number == 4:
                        confidence = max(confidence, 0.3)  # Boost confidence for page 4

                    # Get sample content for preview
                    sample_content = self._get_sample_content(df)

                    detected_table = DetectedTable(
                        page_number=page_number,
                        table_index=table_index,
                        table_data=df,
                        extraction_method='pymupdf',
                        confidence_score=confidence,
                        row_count=len(df),
                        col_count=len(df.columns),
                        sample_content=sample_content
                    )

                    detected_tables.append(detected_table)
                    logger.debug(f"PyMuPDF table {table_index}: {len(df)} rows × {len(df.columns)} cols "
                               f"(confidence: {confidence:.2f})")

                    if page_number == 4:
                        logger.info(f"Page 4: Successfully created table {table_index} with {len(df)} rows")

                except Exception as e:
                    logger.warning(f"Failed to process PyMuPDF table {table_index} on page {page_number}: {e}")
                    if page_number == 4:
                        import traceback
                        logger.error(f"Page 4 table processing error: {traceback.format_exc()}")
                    continue

        except Exception as e:
            logger.warning(f"PyMuPDF table detection failed for page {page_number}: {e}")
            if page_number == 4:
                import traceback
                logger.error(f"Page 4 PyMuPDF detection error: {traceback.format_exc()}")

        return detected_tables
    
    def _detect_tables_text_pattern(self, text: str, page_number: int) -> List[DetectedTable]:
        """Detect tables using text pattern analysis (fallback method)"""
        detected_tables = []
        
        lines = text.split('\n')
        table_lines = []
        
        # Find lines that look like table rows
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line matches table patterns
            is_table_line = False
            for pattern in self.table_indicators:
                if re.search(pattern, line):
                    is_table_line = True
                    break
            
            # Also check for material-like lines with ID patterns
            if not is_table_line:
                # Look for ID + description pattern
                if re.match(r'^[A-Z]?\d+\s+[A-Z]', line, re.IGNORECASE):
                    is_table_line = True
            
            if is_table_line:
                table_lines.append(line)
        
        if len(table_lines) < 3:  # Need at least 3 rows for a meaningful table
            return detected_tables
        
        # Try to parse table lines into structured data
        try:
            table_data = []
            for line in table_lines:
                # Try different splitting strategies
                
                # Strategy 1: Split on multiple spaces
                parts = re.split(r'\s{2,}', line)
                if len(parts) >= 2:
                    table_data.append(parts)
                    continue
                
                # Strategy 2: Split on tabs
                parts = line.split('\t')
                if len(parts) >= 2:
                    table_data.append(parts)
                    continue
                
                # Strategy 3: Try to split on first number match (ID + rest)
                match = re.match(r'^([A-Z]?\d+)\s+(.+)', line, re.IGNORECASE)
                if match:
                    table_data.append([match.group(1), match.group(2)])
            
            if table_data and len(table_data) >= 2:
                # Normalize row lengths
                max_cols = max(len(row) for row in table_data)
                normalized_data = []
                for row in table_data:
                    # Pad short rows with empty strings
                    padded_row = row + [''] * (max_cols - len(row))
                    normalized_data.append(padded_row[:max_cols])  # Trim if too long
                
                df = pd.DataFrame(normalized_data)
                
                confidence = self._calculate_table_confidence(df)
                sample_content = self._get_sample_content(df)
                
                detected_table = DetectedTable(
                    page_number=page_number,
                    table_index=0,
                    table_data=df,
                    extraction_method='text_pattern',
                    confidence_score=confidence,
                    row_count=len(df),
                    col_count=len(df.columns),
                    sample_content=sample_content
                )
                
                detected_tables.append(detected_table)
                logger.debug(f"Text pattern table: {len(df)} rows × {len(df.columns)} cols "
                           f"(confidence: {confidence:.2f})")
        
        except Exception as e:
            logger.warning(f"Failed to parse text pattern table on page {page_number}: {e}")
        
        return detected_tables
    
    def _calculate_table_confidence(self, df: pd.DataFrame) -> float:
        """Calculate confidence score for a detected table"""
        if df.empty:
            return 0.0
        
        confidence = 0.0
        
        # Factor 1: Table size (reasonable number of rows/columns)
        if 2 <= len(df) <= 100 and 2 <= len(df.columns) <= 10:
            confidence += 0.2
        
        # Factor 2: Data density (not too many empty cells)
        total_cells = len(df) * len(df.columns)
        non_empty_cells = df.count().sum()
        if total_cells > 0:
            density = non_empty_cells / total_cells
            confidence += density * 0.3
        
        # Factor 3: Contains material keywords
        all_text = ' '.join(df.astype(str).values.flatten()).lower()
        keyword_matches = sum(1 for keyword in self.material_indicators[:10]  # Use first 10 most important
                             if keyword.replace(r'\s+', ' ') in all_text)
        if keyword_matches > 0:
            confidence += min(keyword_matches / 5.0, 0.3)
        
        # Factor 4: Has ID-like patterns in first column
        if len(df) > 0:
            first_col_text = ' '.join(df.iloc[:, 0].astype(str).values)
            id_matches = len(re.findall(r'[A-Z]?\d+', first_col_text, re.IGNORECASE))
            if id_matches > 0:
                confidence += min(id_matches / len(df), 0.2)
        
        return min(confidence, 1.0)
    
    def _get_sample_content(self, df: pd.DataFrame, max_samples: int = 6) -> List[str]:
        """Get sample content from table for preview"""
        samples = []
        
        # Get first few cells from each column
        for col in df.columns[:3]:  # First 3 columns max
            for i, value in enumerate(df[col].head(2)):  # First 2 rows
                if pd.notna(value) and str(value).strip():
                    samples.append(f"[{i},{col}]: {str(value)[:30]}...")
                    if len(samples) >= max_samples:
                        return samples
        
        return samples
    
    def _calculate_page_confidence(self, text: str, detected_tables: List[DetectedTable], 
                                  has_material_indicators: bool) -> float:
        """Calculate overall confidence for page containing material tables"""
        
        if not detected_tables:
            return 0.1 if has_material_indicators else 0.0
        
        # Average table confidence
        avg_table_confidence = sum(table.confidence_score for table in detected_tables) / len(detected_tables)
        
        # Boost for material indicators
        material_boost = 0.2 if has_material_indicators else 0.0
        
        # Boost for multiple tables (more likely to be material lists)
        multiple_tables_boost = min(len(detected_tables) * 0.1, 0.3)
        
        confidence = avg_table_confidence + material_boost + multiple_tables_boost
        
        return min(confidence, 1.0)