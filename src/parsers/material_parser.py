"""
Material Parser - Main component for semantic material parsing
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import re
# from fuzzywuzzy import fuzz  # Optional dependency

from .material_database import MaterialDatabase
from .dimension_parser import DimensionParser, ParsedDimensions
from .specialized_parsers import SpecializedParsers, MaterialDimensions
from ..utils.logger import get_logger
from ..utils.dimension_classifier import DimensionClassifier
from ..utils.gauge_converter import GaugeConverter

logger = get_logger(__name__)


@dataclass
class ParsedMaterial:
    """Complete parsed material with all information"""
    original_text: str
    normalized_type: str
    dimensions: Dict[str, float]
    quantity: int
    units: str
    confidence: float
    material_key: str  # Unique identifier for grouping
    parsing_metadata: Dict
    measurement_type: str = 'piece'  # 'linear', 'area', 'volume', 'piece'
    measurement_value: float = 0.0  # Calculated measurement (length, area, etc.)
    measurement_description: str = ""  # Human readable measurement


class MaterialParser:
    """
    Main material parsing component with semantic understanding
    Handles complex material descriptions and normalizes them
    """
    
    def __init__(self):
        self.material_db = MaterialDatabase()
        self.dimension_parser = DimensionParser()
        self.specialized_parsers = SpecializedParsers()
        self.dimension_classifier = DimensionClassifier()
        self.gauge_converter = GaugeConverter()
    
    def parse_material_entry(self, text: str, quantity: int = 1) -> Optional[ParsedMaterial]:
        """
        Parse a single material entry with full semantic analysis
        
        Args:
            text: Raw material description text
            quantity: Quantity from table (default 1)
        
        Returns:
            ParsedMaterial object or None if parsing failed
        """
        try:
            # Clean and normalize text
            cleaned_text = self._clean_text(text)
            
            # Step 1: Identify material type
            material_type = self.material_db.identify_material_type(cleaned_text)
            if not material_type:
                logger.warning(f"Could not identify material type: {text}")
                return self._create_fallback_material(text, quantity)
            
            # Step 2: Try specialized parser first, then fallback to generic
            specialized_result = self.specialized_parsers.parse_material(cleaned_text, material_type)
            
            if specialized_result:
                # Use specialized parser result
                dimensions_result = ParsedDimensions(
                    material_type=specialized_result.material_type,
                    dimensions=specialized_result.dimensions,
                    units='inches',  # Default to inches for now
                    confidence=specialized_result.confidence,
                    original_text=specialized_result.original_text,
                    normalized_text=cleaned_text
                )
            else:
                # Fallback to generic dimension parser
                dimensions_result = self.dimension_parser.parse_dimensions(cleaned_text, material_type)
                if not dimensions_result:
                    logger.warning(f"Could not parse dimensions for {material_type}: {text}")
                    return self._create_fallback_material(text, quantity, material_type)
            
            # Step 3: Extract additional quantity info from text if present
            extracted_qty = self._extract_quantity_from_text(cleaned_text)
            if extracted_qty > 1:
                quantity = extracted_qty
            
            # Step 4: Classify material measurement type
            dimension_classification = self.dimension_classifier.classify_material(
                material_type, dimensions_result.dimensions, cleaned_text
            )
            
            # Step 5: Calculate measurement value
            measurement_value, measurement_description = self.dimension_classifier.calculate_measurement_value(
                material_type, dimensions_result.dimensions, quantity, dimension_classification
            )
            
            # Step 6: Create material key for grouping (considering measurement type)
            material_key = self.dimension_classifier.get_aggregation_key(
                material_type, self._extract_base_dimensions(dimensions_result.dimensions), dimension_classification
            )
            
            # Step 7: Calculate overall confidence
            confidence = self._calculate_confidence(material_type, dimensions_result, text)
            
            return ParsedMaterial(
                original_text=text,
                normalized_type=material_type,
                dimensions=dimensions_result.dimensions,
                quantity=quantity,
                units=dimensions_result.units,
                confidence=confidence,
                material_key=material_key,
                measurement_type=dimension_classification.measurement_type,
                measurement_value=measurement_value,
                measurement_description=measurement_description,
                parsing_metadata={
                    'dimension_confidence': dimensions_result.confidence,
                    'normalized_text': dimensions_result.normalized_text,
                    'cleaning_applied': cleaned_text != text,
                    'quantity_from_text': extracted_qty > 1,
                    'dimension_classification': dimension_classification,
                    'gauge_info': self.gauge_converter.detect_gauge_in_text(cleaned_text)
                }
            )
            
        except Exception as e:
            logger.error(f"Error parsing material entry '{text}': {e}")
            return None
    
    def parse_table_row(self, row_data: List[str]) -> Optional[ParsedMaterial]:
        """
        Parse a table row to extract material information
        Enhanced to handle carpet rack format: NO., CNT., DESCRIPCION
        
        Args:
            row_data: List of cell values from table row
        
        Returns:
            ParsedMaterial or None if parsing failed
        """
        if not row_data or len(row_data) < 2:
            return None
        
        # Try to find quantity and description columns
        quantity = 1
        description = ""
        
        # Enhanced parsing for carpet rack format
        for i, cell in enumerate(row_data):
            cell_str = str(cell).strip()
            
            # Try to extract quantity (usually first few columns)
            if i < 3 and self._looks_like_quantity(cell_str):
                try:
                    quantity = int(float(cell_str))
                except ValueError:
                    pass
            
            # Enhanced description detection for carpet rack format
            if self._looks_like_material_description(cell_str):
                # Check if it's longer than current or has better material indicators
                if (len(cell_str) > len(description) or 
                    self._has_strong_material_indicators(cell_str)):
                    description = cell_str
        
        # If we found a description, try to clean it up for carpet rack format
        if description:
            cleaned_description = self._clean_carpet_rack_description(description)
            return self.parse_material_entry(cleaned_description, quantity)
        
        # Fallback: concatenate all cells
        combined_text = " ".join(str(cell) for cell in row_data if str(cell).strip())
        if combined_text:
            cleaned_combined = self._clean_carpet_rack_description(combined_text)
            return self.parse_material_entry(cleaned_combined, quantity)
        
        return None
    
    def _has_strong_material_indicators(self, text: str) -> bool:
        """Check if text has strong material type indicators"""
        text_lower = text.lower()
        strong_indicators = [
            'pl ', 'fb ', 'hss ', 'stl tubing', 'round bar', 'flat bar',
            'stamp stacking cap', 'tubing', 'placa'
        ]
        return any(indicator in text_lower for indicator in strong_indicators)
    
    def _clean_carpet_rack_description(self, description: str) -> str:
        """
        Clean carpet rack format descriptions to extract meaningful material info
        Example: "22-4779-FLOOR-CARPET-A01" + "PL .250 X 9.20 X 16.88 LG - H R S"
        """
        # Remove part numbers and project codes
        cleaned = re.sub(r'^\d{2}-\d{4}-[A-Z-]+-[A-Z]\d+[A-Z]*\s*', '', description)
        
        # Remove common prefixes that don't help with material identification
        prefixes_to_remove = [
            r'FLOOR\s+CARPET\s*',
            r'CARPET\s*',
            r'RACK\s*',
            r'LOADED\s*',
            r'UNLOADED\s*',
            r'COMPLETE\s*',
            r'ASSY\s*'
        ]
        
        for prefix in prefixes_to_remove:
            cleaned = re.sub(prefix, '', cleaned, flags=re.IGNORECASE)
        
        # Clean up extra whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # If we still have meaningful content, return it, otherwise return original
        if len(cleaned) > 5:
            return cleaned
        return description
    
    def find_similar_materials(self, material: ParsedMaterial, 
                             existing_materials: List[ParsedMaterial],
                             similarity_threshold: float = 0.85) -> List[ParsedMaterial]:
        """
        Find materials similar to the given material for aggregation
        
        Args:
            material: Material to find matches for
            existing_materials: List of existing materials
            similarity_threshold: Minimum similarity score (0-1)
        
        Returns:
            List of similar materials
        """
        similar = []
        
        for existing in existing_materials:
            # Quick check: same material key means exact match
            if material.material_key == existing.material_key:
                similar.append(existing)
                continue
            
            # Simple similarity check (fallback without fuzzywuzzy)
            try:
                # Try to use fuzzywuzzy if available
                from fuzzywuzzy import fuzz
                similarity = fuzz.ratio(
                    material.parsing_metadata.get('normalized_text', '').lower(),
                    existing.parsing_metadata.get('normalized_text', '').lower()
                ) / 100.0
            except ImportError:
                # Fallback to simple string comparison
                text1 = material.parsing_metadata.get('normalized_text', '').lower()
                text2 = existing.parsing_metadata.get('normalized_text', '').lower()
                similarity = 1.0 if text1 == text2 else 0.0
            
            if similarity >= similarity_threshold:
                similar.append(existing)
                logger.debug(f"Found similar material: {similarity:.2f} - {existing.original_text}")
        
        return similar
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text for parsing"""
        if not text:
            return ""
        
        # Convert to string and strip
        text = str(text).strip()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Normalize common symbols
        text = text.replace('×', 'x').replace('X', 'x')
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        
        # Remove common prefixes/suffixes that don't help
        prefixes_to_remove = ['item', 'part', 'material', 'qty', 'description']
        for prefix in prefixes_to_remove:
            pattern = f'^{prefix}[:\\s]+(.+)$'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                text = match.group(1).strip()
        
        return text
    
    def _extract_quantity_from_text(self, text: str) -> int:
        """Extract quantity information from text if present"""
        # Look for patterns like "2 pieces", "3 ea", "5 pcs"
        patterns = [
            r'(\d+)\s*(?:pieces?|pcs?|ea(?:ch)?|units?|piezas?)',
            r'(\d+)\s*(?:de|of)\s+',
            r'^(\d+)\s+'  # Number at start
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue
        
        return 1
    
    def _create_material_key(self, material_type: str, dimensions: Dict[str, float]) -> str:
        """
        Create unique key for material grouping
        Groups materials by type and base dimensions (excluding length)
        """
        # Sort dimensions for consistent keys
        dim_parts = []
        
        # Exclude length for grouping (will be summed)
        key_dimensions = {k: v for k, v in dimensions.items() if k != 'length'}
        
        for key in sorted(key_dimensions.keys()):
            value = key_dimensions[key]
            dim_parts.append(f"{key}:{value:.3f}")
        
        return f"{material_type}_{'_'.join(dim_parts)}"
    
    def _extract_base_dimensions(self, dimensions: Dict[str, float]) -> Dict[str, float]:
        """Extract base dimensions (excluding length) for grouping"""
        return {k: v for k, v in dimensions.items() if k != 'length'}
    
    def _calculate_confidence(self, material_type: str, dimensions_result: ParsedDimensions, 
                            original_text: str) -> float:
        """Calculate overall confidence for the parsing"""
        confidence = 0.0
        
        # Base confidence from material type identification
        confidence += 0.3
        
        # Confidence from dimension parsing
        if dimensions_result:
            confidence += dimensions_result.confidence * 0.5
        
        # Confidence from text quality
        text_quality = self._assess_text_quality(original_text)
        confidence += text_quality * 0.2
        
        return min(1.0, confidence)
    
    def _assess_text_quality(self, text: str) -> float:
        """Assess quality of input text for parsing"""
        if not text:
            return 0.0
        
        quality = 0.0
        
        # Length check (not too short, not too long)
        if 10 <= len(text) <= 100:
            quality += 0.3
        
        # Has dimensions
        if re.search(r'\d+\.?\d*\s*["\']?\s*x', text, re.IGNORECASE):
            quality += 0.4
        
        # Has material keywords
        material_keywords = ['steel', 'aluminum', 'iron', 'metal', 'acero']
        if any(keyword in text.lower() for keyword in material_keywords):
            quality += 0.2
        
        # Clean formatting
        if not re.search(r'[^\w\s\-\.\/"\'x×]', text):
            quality += 0.1
        
        return min(1.0, quality)
    
    def _looks_like_quantity(self, text: str) -> bool:
        """Check if text looks like a quantity value"""
        try:
            float(text)
            return True
        except ValueError:
            return False
    
    def _looks_like_material_description(self, text: str) -> bool:
        """Check if text looks like a material description"""
        if len(text) < 5:
            return False
        
        text_lower = text.lower()
        
        # Exclude drawing headers and administrative elements
        exclude_patterns = [
            # Headers and drawing info
            'part no', 'drawing no', 'sheet', 'sheets', 'checked by', 'des. by', 'det. by',
            'title', 'date', 'scale', 'revision', 'approved', 'disc level', 'req\'d',
            
            # Company/project specific
            'lucid motors', 'campo', 'mexico', 'floor carpet', 'rack',
            
            # Technical drawing elements
            'tolerancias', 'dimensiones en pulgadas', 'fraccional', 'perforacion', 
            'angulo', 'dimension critica', 'front view', 'right view', 'top view',
            'do not scale', 'descripcion', 'cnt.', 'detalle', 'density info',
            
            # View and detail indicators
            'detail', 'view', 'assy', 'complete', 'base', 'sub assy',
            
            # File info and stamps
            'chih', 'cuauhtemoc', 'chk date', 'ach', 'ac', 'loaded', 'unloaded'
        ]
        
        # Skip if contains excluded patterns
        if any(pattern in text_lower for pattern in exclude_patterns):
            return False
        
        # Skip if it's just numbers, coordinates, or dimension callouts
        if re.match(r'^[\d\.\s\-\+\/\"\'\(\)x]+$', text.strip()):
            return False
        
        # Skip if it's just a part number without material description
        if re.match(r'^[a-z]\d+[a-z]*\s*$', text_lower.strip()):
            return False
        
        # Must have letters and numbers
        has_letters = bool(re.search(r'[a-zA-Z]', text))
        has_numbers = bool(re.search(r'\d', text))
        
        if not (has_letters and has_numbers):
            return False
        
        # Contains material-related keywords or abbreviations
        material_indicators = [
            # Material types
            'tube', 'tubo', 'pipe', 'beam', 'viga', 'plate', 'placa', 'pl ',
            'angle', 'angular', 'steel', 'acero', 'aluminum', 'h.r.s',
            'ptr', 'hss', 'ipe', 'channel', 'rebar', 'round bar', 'flat bar',
            
            # Material abbreviations
            'fb ', 'dia.', 'lg.', 'seamless', 'black pipe', 'stamp', 'stacking',
            
            # Thickness indicators
            '.250 ', '.125 ', '.06 ', '.38 ', '.25 ', '.18 ', '.19 ', '.50 '
        ]
        
        has_material_keyword = any(keyword in text_lower for keyword in material_indicators)
        
        # Has dimension pattern (like "X 2.00 X" or "DIA. SCH")
        has_dimensions = bool(re.search(r'\d+\.?\d*\s*["\']?\s*x|\bdia\.?\s|\bsch\s', text_lower))
        
        # Must have material keyword AND dimensions for high confidence
        return has_material_keyword and has_dimensions
    
    def _create_fallback_material(self, text: str, quantity: int = 1, 
                                material_type: Optional[str] = None) -> ParsedMaterial:
        """Create a basic material entry when parsing fails"""
        return ParsedMaterial(
            original_text=text,
            normalized_type=material_type or 'UNKNOWN',
            dimensions={},
            quantity=quantity,
            units='unknown',
            confidence=0.1,
            material_key=f"UNKNOWN_{hash(text) % 10000}",
            parsing_metadata={
                'fallback_created': True,
                'parsing_failed': True
            }
        )