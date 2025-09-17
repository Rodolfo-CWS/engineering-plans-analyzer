"""
PDF Analyzer - Core component for analyzing engineering drawings
"""
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

import fitz  # PyMuPDF
import pandas as pd
from PIL import Image

from ..utils.logger import get_logger
from ..utils.material_table_detector import MaterialTableDetector

logger = get_logger(__name__)


@dataclass
class PageAnalysis:
    """Results from analyzing a single page"""
    page_number: int
    has_tables: bool
    table_count: int
    confidence_score: float
    extracted_text: str
    tables: List[pd.DataFrame]
    metadata: Dict


class PDFAnalyzer:
    """
    Main PDF analysis component
    Handles page-by-page extraction with confidence scoring
    """
    
    def __init__(self, confidence_threshold: float = 0.7):
        self.confidence_threshold = confidence_threshold
        self.doc = None
        self.total_pages = 0
        self.table_detector = MaterialTableDetector()
        
    def load_pdf(self, pdf_path: str) -> bool:
        """Load PDF file for analysis"""
        try:
            self.doc = fitz.open(pdf_path)
            self.total_pages = len(self.doc)
            logger.info(f"Loaded PDF: {pdf_path} ({self.total_pages} pages)")
            return True
        except Exception as e:
            logger.error(f"Failed to load PDF {pdf_path}: {e}")
            return False
    
    def detect_table_pages(self) -> List[int]:
        """
        Detect which pages contain tables/material lists
        Uses text patterns and layout analysis
        """
        table_pages = []
        
        # Common patterns in material list tables
        table_indicators = [
            "qty", "quantity", "description", "material", "size", "length",
            "part", "item", "no.", "spec", "dimension", "peso", "weight",
            "lista", "materiales", "bill of materials", "BOM"
        ]
        
        for page_num in range(self.total_pages):
            page = self.doc[page_num]
            text = page.get_text().lower()
            
            # Count table indicators
            indicator_count = sum(1 for indicator in table_indicators if indicator in text)
            
            # Detect table-like structures (lots of numbers and structured text)
            lines = text.split('\n')
            structured_lines = sum(1 for line in lines if self._is_structured_line(line))
            
            # Calculate confidence
            confidence = (indicator_count * 0.3) + (structured_lines / len(lines) * 0.7)
            
            if confidence > 0.3:  # Threshold for table detection
                table_pages.append(page_num)
                logger.debug(f"Page {page_num + 1}: Table detected (confidence: {confidence:.2f})")
        
        logger.info(f"Detected {len(table_pages)} pages with potential tables")
        return table_pages
    
    def analyze_page(self, page_num: int) -> PageAnalysis:
        """
        Analyze a single page for material data
        Returns structured analysis with confidence scoring
        """
        if not self.doc:
            raise ValueError("No PDF loaded")
            
        page = self.doc[page_num]
        
        # Extract text
        text = page.get_text()
        
        # Try to extract tables using different methods
        tables = self._extract_tables_from_page(page, page_num)
        
        # Calculate confidence based on extraction success
        confidence = self._calculate_page_confidence(text, tables)
        
        # Detect if page has tables
        has_tables = len(tables) > 0 or self._text_has_table_structure(text)
        
        return PageAnalysis(
            page_number=page_num + 1,  # 1-indexed for user display
            has_tables=has_tables,
            table_count=len(tables),
            confidence_score=confidence,
            extracted_text=text,
            tables=tables,
            metadata={
                'extraction_method': 'pymupdf',
                'page_size': page.rect,
                'word_count': len(text.split()),
                'line_count': len(text.split('\n'))
            }
        )
    
    def analyze_all_pages(self) -> List[PageAnalysis]:
        """Analyze all pages in the PDF"""
        if not self.doc:
            raise ValueError("No PDF loaded")
            
        results = []
        table_pages = self.detect_table_pages()
        
        for page_num in range(self.total_pages):
            try:
                if page_num in table_pages:
                    analysis = self.analyze_page(page_num)
                    results.append(analysis)
                    logger.info(f"Page {page_num + 1}: Analyzed (confidence: {analysis.confidence_score:.2f})")
                else:
                    logger.debug(f"Page {page_num + 1}: Skipped (no tables detected)")
            except Exception as e:
                logger.error(f"Error analyzing page {page_num + 1}: {e}")
                continue
                
        return results
    
    def _extract_tables_from_page(self, page, page_num: int) -> List[pd.DataFrame]:
        """Extract tables from a page using multiple methods with intelligent filtering"""
        all_tables = []
        
        try:
            # Method 1: PyMuPDF table detection
            tab_tables = page.find_tables()
            for table in tab_tables:
                try:
                    # Extract table data more safely
                    table_data = table.extract()
                    if table_data and len(table_data) > 0:
                        # Filter out empty rows
                        non_empty_rows = [row for row in table_data if any(cell.strip() for cell in row if cell)]
                        if non_empty_rows:
                            df = pd.DataFrame(non_empty_rows)
                            all_tables.append(df)
                            logger.debug(f"Page {page_num + 1}: Extracted table with {len(df)} rows")
                except Exception as table_error:
                    logger.debug(f"Failed to extract individual table on page {page_num + 1}: {table_error}")
                    continue
        
        except Exception as e:
            logger.warning(f"PyMuPDF table extraction failed on page {page_num + 1}: {e}")
        
        # Method 2: Text-based table detection (fallback)
        if not all_tables:
            text_table = self._extract_table_from_text(page.get_text())
            if text_table is not None and not text_table.empty:
                all_tables.append(text_table)
        
        # Apply intelligent filtering to keep only material tables
        if all_tables:
            material_tables = self.table_detector.filter_material_tables(all_tables, page_num)
            filtered_tables = [table for table, score in material_tables]
            
            logger.info(f"Page {page_num + 1}: Filtered {len(all_tables)} tables -> {len(filtered_tables)} material tables")
            
            # Log filtering results - show what was filtered out
            all_scores = [self.table_detector.analyze_table(table, page_num) for table in all_tables]
            for i, score in enumerate(all_scores):
                status = "✅ KEPT" if score.is_material_table else "❌ FILTERED"
                logger.info(f"Table {i+1}: {status} - {score.table_type} (score: {score.score:.2f}) - {score.reasons[0] if score.reasons else 'No reason'}")
            
            return filtered_tables
        
        return []
    
    def _extract_table_from_text(self, text: str) -> Optional[pd.DataFrame]:
        """Extract table data from raw text (fallback method)"""
        lines = text.split('\n')
        
        # Look for lines that might be table rows
        potential_rows = []
        import re
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Look for material keywords and structured data
            if self._is_material_line(line):
                # Try different splitting strategies
                parts = []
                
                # Strategy 1: Split on multiple spaces or tabs
                parts = re.split(r'\s{2,}|\t', line)
                
                # Strategy 2: If that doesn't work, try pipe-separated
                if len(parts) < 3 and '|' in line:
                    parts = [p.strip() for p in line.split('|') if p.strip()]
                
                # Strategy 3: Try comma-separated
                if len(parts) < 3 and ',' in line:
                    parts = [p.strip() for p in line.split(',') if p.strip()]
                
                # Strategy 4: Look for quantity patterns
                if len(parts) < 3:
                    qty_match = re.match(r'(\d+)\s+(.+)', line)
                    if qty_match:
                        qty = qty_match.group(1)
                        description = qty_match.group(2)
                        parts = [qty, description, 'Steel']  # Default material
                
                if len(parts) >= 2:  # At least quantity and description
                    # Ensure we have at least 3 columns
                    while len(parts) < 3:
                        parts.append('Steel')  # Default material
                    potential_rows.append(parts[:5])  # Limit to 5 columns max
        
        if potential_rows:
            try:
                # Create DataFrame with detected rows
                max_cols = max(len(row) for row in potential_rows)
                normalized_rows = [row + [''] * (max_cols - len(row)) for row in potential_rows]
                
                df = pd.DataFrame(normalized_rows)
                logger.debug(f"Text-based table extraction: {len(df)} rows, {len(df.columns)} columns")
                logger.debug(f"Sample rows: {df.head(2).values.tolist()}")
                return df
            except Exception as e:
                logger.warning(f"Failed to create DataFrame from text: {e}")
        
        return None
    
    def _is_material_line(self, line: str) -> bool:
        """Check if a line contains material information"""
        line = line.strip()
        original_line = line
        line = line.lower()
        
        # Exclude drawing header and administrative elements
        exclude_keywords = [
            'part no', 'drawing no', 'sheet', 'checked by', 'des. by', 'det. by',
            'title', 'date', 'scale', 'revision', 'approved', 'disc level',
            'lucid motors', 'campo', 'mexico', 'floor carpet', 'tolerancias',
            'dimensiones en pulgadas', 'fraccional', 'perforacion', 'angulo',
            'dimension critica', 'rack size', 'front view', 'right view', 'top view',
            'do not scale', 'req\'d', 'descripcion', 'cnt.', 'detalle'
        ]
        
        # Skip if contains excluded keywords
        if any(keyword in line for keyword in exclude_keywords):
            return False
        
        # Skip if line is too short or just numbers/symbols
        if len(original_line.strip()) < 5:
            return False
            
        # Skip lines that are just dimensions or coordinates
        import re
        if re.match(r'^[\d\.\s\-\+\/\"\'\(\)]+$', original_line.strip()):
            return False
        
        # Material keywords - specific material types
        material_keywords = [
            'ptr', 'hss', 'pipe', 'placa', 'plate', 'angle', 'angular',
            'tubo', 'viga', 'lamina', 'perfil', 'steel', 'acero', 
            'ipe', 'beam', 'round bar', 'flat bar', 'square', 'rectangular',
            'h.r.s', 'black pipe', 'seamless'
        ]
        
        # Material abbreviations that indicate real parts
        material_abbrevs = ['pl ', 'fb ', 'dia.', '.50 dia', '.38 ', '.25 ', '.125 ', '.06 ']
        
        # Look for part number patterns like A01, B06, C12, F03
        part_number_pattern = r'^[a-z]\d+[a-z]*\s+\d+\s+'
        
        # Check for material keywords
        has_material = any(keyword in line for keyword in material_keywords)
        
        # Check for material abbreviations
        has_abbrev = any(abbrev in line for abbrev in material_abbrevs)
        
        # Check for part number + quantity + description pattern
        has_part_pattern = re.match(part_number_pattern, line)
        
        # Must have either:
        # 1. Material keyword + abbreviation/dimensions
        # 2. Part number pattern (A01 2 PL .250 X...)
        return (has_material and has_abbrev) or bool(has_part_pattern)
    
    def _is_structured_line(self, line: str) -> bool:
        """Check if a line looks like it belongs to a table"""
        line = line.strip()
        if len(line) < 10:
            return False
            
        # Look for patterns indicating table structure
        import re
        
        # Has numbers and text mixed
        has_numbers = bool(re.search(r'\d', line))
        has_separators = len(re.findall(r'\s{2,}|\t', line)) >= 2
        has_quotes = '"' in line or "'" in line
        has_dimensions = bool(re.search(r'\d+["\']?\s*x\s*\d+', line))
        
        return (has_numbers and has_separators) or has_dimensions or has_quotes
    
    def _text_has_table_structure(self, text: str) -> bool:
        """Determine if text contains table-like structures"""
        lines = text.split('\n')
        structured_lines = sum(1 for line in lines if self._is_structured_line(line))
        return structured_lines > 3  # At least 3 structured lines
    
    def _calculate_page_confidence(self, text: str, tables: List[pd.DataFrame]) -> float:
        """Calculate confidence score for page analysis"""
        confidence = 0.0
        
        # Base confidence from successful table extraction
        if tables:
            confidence += 0.4
            # Bonus for non-empty tables
            total_rows = sum(len(table) for table in tables)
            if total_rows > 0:
                confidence += min(0.3, total_rows * 0.05)
        
        # Text-based confidence
        text_lower = text.lower()
        material_keywords = [
            'material', 'qty', 'quantity', 'description', 'size', 'length',
            'steel', 'aluminum', 'pipe', 'tube', 'beam', 'plate', 'angle',
            'ptr', 'hss', 'ipe'
        ]
        
        keyword_count = sum(1 for keyword in material_keywords if keyword in text_lower)
        confidence += min(0.3, keyword_count * 0.03)
        
        return min(1.0, confidence)
    
    def close(self):
        """Close the PDF document"""
        if self.doc:
            self.doc.close()
            self.doc = None