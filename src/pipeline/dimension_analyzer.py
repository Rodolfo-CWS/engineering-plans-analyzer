"""
Dimension Analyzer - Stage 3: Analysis of descriptions to extract dimensions
"""
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from .raw_transcriptor import RawMaterial, TranscriptionResult
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ExtractedDimensions:
    """Dimensions extracted from description text"""
    espesor: Optional[float] = None  # Thickness
    largo: Optional[float] = None    # Length  
    ancho: Optional[float] = None    # Width
    diameter: Optional[float] = None # Diameter (for round materials)
    confidence: float = 0.0
    extraction_method: str = ""
    original_text: str = ""


@dataclass
class AnalyzedMaterial:
    """Material with analyzed dimensions"""
    raw_material: RawMaterial
    dimensions: ExtractedDimensions
    material_type: str  # PTR, PLACA, HSS, etc.
    material_confidence: float
    needs_review: bool = False


@dataclass
class DimensionAnalysisResult:
    """Results from dimension analysis"""
    analyzed_materials: List[AnalyzedMaterial]
    total_processed: int
    successful_extractions: int
    extraction_rate: float
    warnings: List[str]


class DimensionAnalyzer:
    """
    Stage 3: Analyze material descriptions to extract dimensions
    Identifies material types and extracts espesor, largo, ancho values
    """
    
    def __init__(self):
        # Enhanced material type patterns (based on BMW PDF analysis)
        self.material_patterns = {
            'PTR': [r'\bptr\b', r'tubo\s+cuadrado', r'tube?\s+carr[eé]', r'square\s+tube', r'ptr\s+\d'],
            'PLACA': [r'\bplaca\b', r'\bplate\b', r'chapa', r'l[aá]mina', r'lamina\s+cal'],
            'HSS': [r'\bhss\b', r'hollow\s+structural'],
            'ANGULO': [r'\b[aá]ngulo\b', r'\bangle\b', r'corniere', r'angulo\s+\d'],
            'VIGA': [r'\bviga\b', r'beam', r'ipn', r'ipe', r'heb', r'hea'],
            'TUBO': [r'\btubo\b', r'tubo\s+redondo', r'tubo\s+circular', r'pipe', r'round\s+tube', r'tubo\s+\d'],
            'BARRA': [r'\bbarra\b', r'varilla', r'rod', r'bar'],
            'SOLERA': [r'\bsolera\b', r'flat\s+bar', r'strip', r'solera\s+epdm', r'solera\s+\d'],
            'FB': [r'\bfb\b', r'flat\s*bar'],
            'PL': [r'\bpl\b', r'plate'],
            'RB': [r'\brb\b', r'round\s+bar'],
            'HRS': [r'\bhrs\b', r'hot\s+rolled\s+steel'],
            # New BMW-specific types
            'REMACHE': [r'\bremache\b', r'rivet'],
            'TORNILLO': [r'\btornillo\b', r'screw', r'bolt'],
            'TUERCA': [r'\btuerca\b', r'nut'],
            'RONDANA': [r'\brondana\b', r'washer'],
            'RODAJA': [r'\brodaja\b', r'caster', r'wheel'],
            'BANDA': [r'\bbanda\b', r'strip', r'band'],
            'PIJA': [r'\bpija\b', r'screw']
        }
        
        # Enhanced dimension extraction patterns (BMW PDF format specific)
        self.dimension_patterns = [
            # BMW specific patterns first (higher priority)
            # Pattern: PTR 1-1/2" format
            r'ptr\s+(?P<dim1>\d+(?:\-\d+/\d+)?)\s*["\']?\s*(?:vde|x\s*(?P<dim2>\d+(?:\-\d+/\d+)?)\s*["\']?)?',

            # Pattern: PLACA 1/4" format
            r'placa\s+(?P<dim1>\d+/\d+|\d+(?:\.\d+)?)\s*["\']?(?:\s*x\s*(?P<dim2>\d+(?:\.\d+)?)\s*["\']?)?',

            # Pattern: SOLERA 1/4" X 4" format
            r'solera\s+(?:epdm\s+)?(?P<dim1>\d+/\d+|\d+(?:\.\d+)?)\s*["\']?\s*x\s*(?P<dim2>\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: TUBO 1-1/4" CED.30 format
            r'tubo\s+(?P<dim1>\d+(?:\-\d+/\d+)?)\s*["\']?\s*(?:ced\.\d+)?',

            # Pattern: ANGULO 3/16" x 1-1/2" format
            r'angulo\s+(?P<dim1>\d+/\d+|\d+(?:\.\d+)?)\s*["\']?\s*x\s*(?P<dim2>\d+(?:\-\d+/\d+)?)\s*["\']?',

            # Pattern: LAMINA CAL.16 format (gauge)
            r'lamina\s+cal\.(?P<gauge>\d+)',

            # Pattern: Dimensions in format like "1026 X 195"
            r'(?P<dim1>\d+(?:\.\d+)?)\s*x\s*(?P<dim2>\d+(?:\.\d+)?)(?:\s*x\s*(?P<dim3>\d+(?:\.\d+)?))?',

            # Standard patterns (keep for compatibility)
            # Pattern: X x Y x Z (thickness x width x length) - with optional decimal starting with dot
            r'(?P<dim1>\.?\d+(?:\.\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim2>\.?\d+(?:\.\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim3>\.?\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: Fractions like 1/4 x 2 x 6
            r'(?P<dim1>\d+/\d+|\d+(?:\.\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim2>\d+/\d+|\d+(?:\.\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim3>\d+/\d+|\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: Fractions with dashes like 1-1/2
            r'(?P<dim1>\d+(?:\-\d+/\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim2>\d+(?:\-\d+/\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim3>\d+(?:\-\d+/\d+)?)\s*["\']?',

            # Pattern: With units like "in" or '"'
            r'(?P<dim1>\.?\d+(?:\.\d+)?)\s*(?:in|")?\s*[xX×]\s*(?P<dim2>\.?\d+(?:\.\d+)?)\s*(?:in|")?\s*[xX×]\s*(?P<dim3>\.?\d+(?:\.\d+)?)\s*(?:in|")?',

            # Pattern: X by Y by Z
            r'(?P<dim1>\.?\d+(?:\.\d+)?)\s*["\']?\s+by\s+(?P<dim2>\.?\d+(?:\.\d+)?)\s*["\']?\s+by\s+(?P<dim3>\.?\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: X x Y (thickness x width for sheets)
            r'(?P<dim1>\.?\d+(?:\.\d+)?)\s*["\']?\s*[xX×]\s*(?P<dim2>\.?\d+(?:\.\d+)?)\s*["\']?(?!\s*[xX×])',

            # Pattern: Two dimensions with by
            r'(?P<dim1>\.?\d+(?:\.\d+)?)\s*["\']?\s+by\s+(?P<dim2>\.?\d+(?:\.\d+)?)\s*["\']?(?!\s+by)',

            # Pattern: diameter x length for round bars (enhanced)
            r'(?P<diameter>\.?\d+(?:\.\d+)?)\s*["\']?\s*(?:dia\.?|diameter|Ø)\s*[xX×]?\s*(?P<length>\.?\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: Round bar diameter only
            r'(?P<diameter>\.?\d+(?:\.\d+)?)\s*["\']?\s*(?:dia\.?|diameter|Ø)(?!\s*[xX×])',

            # Pattern: thickness/espesor only (enhanced)
            r'(?:espesor|thickness|thick\.?|esp\.?|thk\.?)\s*[:=]?\s*(?P<thickness>\.?\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: width/ancho only
            r'(?:ancho|width|w\.?)\s*[:=]?\s*(?P<width>\.?\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: length/largo only
            r'(?:largo|length|l\.?|lg\.?)\s*[:=]?\s*(?P<length>\.?\d+(?:\.\d+)?)\s*["\']?',

            # Pattern: calibre/gauge (enhanced)
            r'(?:calibre|gauge|cal\.?|ga\.?|c\.?)\s*[:=]?\s*(?P<gauge>\d+)',

            # Pattern: Parenthetical dimensions like (2x4x8)
            r'\(\s*(?P<dim1>\.?\d+(?:\.\d+)?)\s*[xX×]\s*(?P<dim2>\.?\d+(?:\.\d+)?)\s*[xX×]\s*(?P<dim3>\.?\d+(?:\.\d+)?)\s*\)',

            # Pattern: Common material format like "PL .250 X 9.20 X 16.88"
            r'(?:PL|pl)\s+(?P<dim1>\.?\d+(?:\.\d+)?)\s*[xX×]\s*(?P<dim2>\.?\d+(?:\.\d+)?)\s*[xX×]\s*(?P<dim3>\.?\d+(?:\.\d+)?)',

            # Pattern: FB format like "FB .50 X 1.00 X 6.00"
            r'(?:FB|fb)\s+(?P<dim1>\.?\d+(?:\.\d+)?)\s*[xX×]\s*(?P<dim2>\.?\d+(?:\.\d+)?)\s*[xX×]\s*(?P<dim3>\.?\d+(?:\.\d+)?)',
        ]
        
        # Gauge to thickness conversion (inches)
        self.gauge_to_thickness = {
            10: 0.1345, 11: 0.1196, 12: 0.1046, 13: 0.0897, 14: 0.0747,
            16: 0.0598, 18: 0.0478, 20: 0.0359, 22: 0.0299, 24: 0.0239
        }
        
        # Material-specific dimension mapping
        self.material_dimension_mapping = {
            'PTR': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 2},
            'PLACA': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 1},
            'HSS': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 2},
            'ANGULO': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 2},
            'VIGA': {'order': ['ancho', 'espesor', 'largo'], 'min_dims': 1},
            'TUBO': {'order': ['diameter', 'espesor', 'largo'], 'min_dims': 1},
            'BARRA': {'order': ['diameter', None, 'largo'], 'min_dims': 1},
            'SOLERA': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 2},
            'FB': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 2},
            'PL': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 1},
            'RB': {'order': ['diameter', None, 'largo'], 'min_dims': 1},
            'HRS': {'order': ['espesor', 'ancho', 'largo'], 'min_dims': 1}
        }
    
    def analyze_transcription_results(self, transcription_results: List[TranscriptionResult]) -> List[DimensionAnalysisResult]:
        """
        Analyze transcription results to extract dimensions from descriptions
        
        Args:
            transcription_results: Results from RawTranscriptor
            
        Returns:
            List of DimensionAnalysisResult objects
        """
        logger.info(f"Starting dimension analysis of {len(transcription_results)} transcription results")
        
        analysis_results = []
        
        for transcription_result in transcription_results:
            try:
                logger.info(f"Analyzing {len(transcription_result.materials)} materials")
                result = self._analyze_materials(transcription_result.materials)
                analysis_results.append(result)
                
                logger.info(f"Analysis completed: {result.successful_extractions}/{result.total_processed} "
                           f"successful extractions ({result.extraction_rate:.1%})")
                
            except Exception as e:
                logger.error(f"Error analyzing transcription result: {e}")
                
                # Create empty result for failed analysis
                analysis_results.append(DimensionAnalysisResult(
                    analyzed_materials=[],
                    total_processed=0,
                    successful_extractions=0,
                    extraction_rate=0.0,
                    warnings=[f"Analysis failed: {str(e)}"]
                ))
        
        return analysis_results
    
    def _analyze_materials(self, raw_materials: List[RawMaterial]) -> DimensionAnalysisResult:
        """Analyze a list of raw materials"""
        
        analyzed_materials = []
        warnings = []
        successful_extractions = 0
        
        for raw_material in raw_materials:
            try:
                # Step 1: Identify material type
                material_type, type_confidence = self._identify_material_type(raw_material.description)
                
                # Step 2: Extract dimensions
                dimensions = self._extract_dimensions(raw_material, material_type)
                
                # Step 3: Create analyzed material
                analyzed_material = AnalyzedMaterial(
                    raw_material=raw_material,
                    dimensions=dimensions,
                    material_type=material_type,
                    material_confidence=type_confidence,
                    needs_review=(dimensions.confidence < 0.7 or type_confidence < 0.7)
                )
                
                analyzed_materials.append(analyzed_material)
                
                if dimensions.confidence > 0.3:
                    successful_extractions += 1
                
                logger.debug(f"Material {raw_material.id_value}: {material_type} "
                           f"(type_conf: {type_confidence:.2f}, dim_conf: {dimensions.confidence:.2f})")
                
            except Exception as e:
                warning_msg = f"Error analyzing material {raw_material.id_value}: {str(e)}"
                logger.warning(warning_msg)
                warnings.append(warning_msg)
        
        extraction_rate = successful_extractions / len(raw_materials) if raw_materials else 0.0
        
        return DimensionAnalysisResult(
            analyzed_materials=analyzed_materials,
            total_processed=len(raw_materials),
            successful_extractions=successful_extractions,
            extraction_rate=extraction_rate,
            warnings=warnings
        )
    
    def _identify_material_type(self, description: str) -> Tuple[str, float]:
        """Identify the type of material from description"""
        
        desc_lower = description.lower()
        best_match = "UNKNOWN"
        best_confidence = 0.0
        
        for material_type, patterns in self.material_patterns.items():
            for pattern in patterns:
                if re.search(pattern, desc_lower):
                    # Calculate confidence based on pattern specificity
                    confidence = min(len(pattern) / 20.0, 1.0)  # Longer patterns = higher confidence
                    
                    if confidence > best_confidence:
                        best_match = material_type
                        best_confidence = confidence
        
        # Boost confidence if we found a clear match
        if best_confidence > 0.5:
            best_confidence = min(best_confidence + 0.3, 1.0)
        
        logger.debug(f"Material type identification: '{description[:50]}...' -> {best_match} ({best_confidence:.2f})")
        
        return best_match, best_confidence
    
    def _extract_dimensions(self, raw_material, material_type: str) -> ExtractedDimensions:
        """Extract dimensions from description text and additional columns"""

        description = raw_material.description
        material_info = raw_material.material_info or ""
        size_info = raw_material.size_info or ""

        # Combine all text sources for analysis
        combined_text = f"{description} {material_info} {size_info}".strip()

        logger.debug(f"Extracting dimensions from: '{description}' + material: '{material_info}' + size: '{size_info}' (type: {material_type})")

        # Try each pattern in order of preference on combined text
        for i, pattern in enumerate(self.dimension_patterns):
            match = re.search(pattern, combined_text, re.IGNORECASE)
            if match:
                logger.debug(f"Matched pattern {i}: {pattern}")
                return self._process_dimension_match(match, material_type, f"pattern_{i}_combined", combined_text)

        # Try patterns on description only as fallback
        for i, pattern in enumerate(self.dimension_patterns):
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                logger.debug(f"Matched pattern {i} on description only: {pattern}")
                return self._process_dimension_match(match, material_type, f"pattern_{i}_desc", description)

        # Try size info only if available
        if size_info:
            for i, pattern in enumerate(self.dimension_patterns):
                match = re.search(pattern, size_info, re.IGNORECASE)
                if match:
                    logger.debug(f"Matched pattern {i} on size info: {pattern}")
                    return self._process_dimension_match(match, material_type, f"pattern_{i}_size", size_info)

        # No patterns matched - return empty dimensions with low confidence
        logger.debug("No dimension patterns matched")

        return ExtractedDimensions(
            confidence=0.0,
            extraction_method="no_match",
            original_text=combined_text
        )
    
    def _process_dimension_match(self, match: re.Match, material_type: str, 
                                method: str, original_text: str) -> ExtractedDimensions:
        """Process a regex match to extract structured dimensions"""
        
        dimensions = ExtractedDimensions(
            extraction_method=method,
            original_text=original_text
        )
        
        groups = match.groupdict()
        logger.debug(f"Match groups: {groups}")
        
        # Handle special cases first
        if 'gauge' in groups and groups['gauge']:
            gauge = int(groups['gauge'])
            if gauge in self.gauge_to_thickness:
                dimensions.espesor = self.gauge_to_thickness[gauge]
                dimensions.confidence = 0.8
                logger.debug(f"Gauge {gauge} converted to thickness {dimensions.espesor}")
                return dimensions
        
        if 'diameter' in groups and groups['diameter']:
            dimensions.diameter = self._parse_decimal(groups['diameter'])
            if 'length' in groups and groups['length']:
                dimensions.largo = self._parse_decimal(groups['length'])
            dimensions.confidence = 0.8
            logger.debug(f"Diameter pattern: dia={dimensions.diameter}, length={dimensions.largo}")
            return dimensions
        
        if 'thickness' in groups and groups['thickness']:
            dimensions.espesor = self._parse_decimal(groups['thickness'])
            dimensions.confidence = 0.7
            logger.debug(f"Thickness-only pattern: {dimensions.espesor}")
            return dimensions
        
        # Handle dimensional patterns (dim1, dim2, dim3)
        dims = []
        for key in ['dim1', 'dim2', 'dim3']:
            if key in groups and groups[key]:
                value = self._parse_decimal(groups[key])
                dims.append(value)
                logger.debug(f"Parsed {key}: {groups[key]} -> {value}")
        
        if dims:
            dimensions = self._assign_dimensions_by_material_type(dims, material_type, dimensions)
            dimensions.confidence = min(len(dims) / 3.0 + 0.2, 1.0)
            logger.debug(f"Final dimensions: espesor={dimensions.espesor}, ancho={dimensions.ancho}, largo={dimensions.largo}")
        
        return dimensions
    
    def _parse_decimal(self, value_str: str) -> float:
        """Parse decimal value, handling BMW PDF format cases"""
        try:
            # Handle mixed fractions like 1-1/2 -> 1.5
            if '-' in value_str and '/' in value_str:
                parts = value_str.split('-')
                if len(parts) == 2:
                    whole = float(parts[0])
                    frac_parts = parts[1].split('/')
                    if len(frac_parts) == 2:
                        fraction = float(frac_parts[0]) / float(frac_parts[1])
                        return whole + fraction

            # Handle fractions like 1/4, 3/16
            if '/' in value_str:
                parts = value_str.split('/')
                if len(parts) == 2:
                    numerator = float(parts[0])
                    denominator = float(parts[1])
                    return numerator / denominator

            # Handle decimals starting with dot
            if value_str.startswith('.'):
                return float('0' + value_str)

            return float(value_str)
        except ValueError:
            logger.warning(f"Could not parse decimal: '{value_str}'")
            return 0.0
    
    def _assign_dimensions_by_material_type(self, dims: List[float], material_type: str, 
                                          base_dimensions: ExtractedDimensions) -> ExtractedDimensions:
        """Assign dimension values based on material type conventions"""
        
        if material_type not in self.material_dimension_mapping:
            # Default assignment for unknown materials
            if len(dims) >= 1:
                base_dimensions.espesor = dims[0]
            if len(dims) >= 2:
                base_dimensions.ancho = dims[1]  
            if len(dims) >= 3:
                base_dimensions.largo = dims[2]
            return base_dimensions
        
        mapping = self.material_dimension_mapping[material_type]
        order = mapping['order']
        
        for i, dim_value in enumerate(dims):
            if i < len(order) and order[i] is not None:
                dimension_name = order[i]
                
                if dimension_name == 'espesor':
                    base_dimensions.espesor = dim_value
                elif dimension_name == 'ancho':
                    base_dimensions.ancho = dim_value
                elif dimension_name == 'largo':
                    base_dimensions.largo = dim_value
                elif dimension_name == 'diameter':
                    base_dimensions.diameter = dim_value
                    # For round materials, diameter goes to espesor for consistency
                    base_dimensions.espesor = dim_value
        
        return base_dimensions