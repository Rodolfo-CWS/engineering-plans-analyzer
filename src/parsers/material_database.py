"""
Material Database - Knowledge base for material aliases and patterns
"""
from typing import Dict, List, Optional, Tuple
import re
from dataclasses import dataclass
from enum import Enum


class MaterialCategory(Enum):
    """Classification of materials by processing type"""
    STEEL_STRUCTURAL = "steel_structural"  # Extract detailed dimensions (Largo, Ancho, Espesor)
    INDUSTRIAL_MISCELLANEOUS = "industrial_miscellaneous"  # Extract only description and quantity


@dataclass
class MaterialType:
    """Definition of a material type with aliases and patterns"""
    primary_name: str
    aliases: List[str]
    dimension_pattern: str
    typical_dimensions: List[str]
    unit_type: str  # 'structural', 'pipe', 'plate', etc.
    category: MaterialCategory  # New field for classification


class MaterialDatabase:
    """
    Centralized knowledge base for material recognition and normalization
    """
    
    def __init__(self):
        self.materials = self._initialize_materials()
        self.alias_map = self._build_alias_map()
    
    def _initialize_materials(self) -> Dict[str, MaterialType]:
        """Initialize the material database with common industrial materials"""
        
        materials = {
            'PTR': MaterialType(
                primary_name='PTR',
                aliases=[
                    'ptr', 'tubo cuadrado', 'tubo rectangular', 'hss',
                    'hollow structural section', 'structural tube',
                    'square tube', 'rectangular tube'
                ],
                dimension_pattern=r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x?\s*(\d+\.?\d*)"?',
                typical_dimensions=['width', 'height', 'thickness', 'length'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'IPE': MaterialType(
                primary_name='IPE',
                aliases=[
                    'ipe', 'viga i', 'perfil i', 'i-beam', 'i beam',
                    'steel beam', 'universal beam'
                ],
                dimension_pattern=r'ipe\s*(\d+)',
                typical_dimensions=['height'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'ANGLE': MaterialType(
                primary_name='ANGLE',
                aliases=[
                    'angle', 'angular', 'perfil l', 'l-shape', 'l shape',
                    'angulo', 'esquinero'
                ],
                dimension_pattern=r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
                typical_dimensions=['leg1', 'leg2', 'thickness'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'HRS': MaterialType(
                primary_name='HRS',
                aliases=[
                    'hrs', 'h.r.s', 'h.r.s.', 'hot rolled steel', 'placa',
                    'plate', 'pl', 'lamina', 'plancha', 'chapa', 'placa de acero'
                ],
                dimension_pattern=r'pl\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)|(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?|(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
                typical_dimensions=['thickness', 'width', 'length', 'gauge'],
                unit_type='plate',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'SHEET': MaterialType(
                primary_name='SHEET',
                aliases=[
                    'sheet', 'lamina', 'hoja', 'chapa', 'sheet metal',
                    'metal sheet', 'galvanized', 'galvanizada'
                ],
                dimension_pattern=r'(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?|(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*(?:gauge|ga|calibre|cal|c)\s*(\d{1,2})',
                typical_dimensions=['gauge', 'width', 'length'],
                unit_type='sheet',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'PIPE': MaterialType(
                primary_name='PIPE',
                aliases=[
                    'pipe', 'tubo', 'tuberia', 'cañeria', 'tubo redondo',
                    'round pipe', 'circular tube'
                ],
                dimension_pattern=r'(\d+\.?\d*)"?\s*(?:sch|schedule)?\s*(\d+)?.*?x\s*(\d+\.?\d*)"?',
                typical_dimensions=['diameter', 'schedule', 'length'],
                unit_type='pipe',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'CHANNEL': MaterialType(
                primary_name='CHANNEL',
                aliases=[
                    'channel', 'canal', 'perfil c', 'c-channel', 'c channel',
                    'u-channel', 'u channel'
                ],
                dimension_pattern=r'(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?',
                typical_dimensions=['height', 'width', 'thickness'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'REBAR': MaterialType(
                primary_name='REBAR',
                aliases=[
                    'rebar', 'varilla', 'acero de refuerzo', 'reinforcement',
                    'reinforcing bar', '#'
                ],
                dimension_pattern=r'#(\d+)\s*(?:@|a)\s*(\d+\.?\d*)"?',
                typical_dimensions=['bar_size', 'spacing'],
                unit_type='reinforcement',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'FB': MaterialType(
                primary_name='FB',
                aliases=[
                    'fb', 'flat bar', 'barra plana', 'flatbar', 'flat',
                    'strip', 'band', 'placa lisa'
                ],
                dimension_pattern=r'fb\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)|(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*(?:flat|fb)',
                typical_dimensions=['thickness', 'width', 'length'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'RB': MaterialType(
                primary_name='RB',
                aliases=[
                    'rb', 'round bar', 'barra redonda', 'round', 'dia',
                    'solid bar', 'round rod', 'bar'
                ],
                dimension_pattern=r'(\d+\.?\d*)\s*dia\.?\s*x\s*(\d+\.?\d*)|dia\.?\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)',
                typical_dimensions=['diameter', 'length'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'PTR': MaterialType(
                primary_name='PTR',
                aliases=[
                    'ptr', 'tubo cuadrado', 'tubo rectangular', 'hss',
                    'hollow structural section', 'structural tube',
                    'square tube', 'rectangular tube'
                ],
                dimension_pattern=r'ptr\s*(\d+\.?\d*)\s*"?\s*x\s*(\d+\.?\d*)\s*"?\s*cal\s*(\d+)|(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x?\s*(\d+\.?\d*)?',
                typical_dimensions=['width', 'height', 'gauge', 'length'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'HSS': MaterialType(
                primary_name='HSS',
                aliases=[
                    'hss', 'hollow structural section', 'structural tube',
                    'steel tubing', 'stl tubing', 'stl', 'square tube', 'rect tube'
                ],
                dimension_pattern=r'hss\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*\d+\s*lga\s*\((\d+\.?\d*)\)\s*x\s*(\d+\.?\d*)|(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x?\s*(\d+\.?\d*)?',
                typical_dimensions=['width', 'height', 'thickness', 'length'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'LAMINA': MaterialType(
                primary_name='LAMINA',
                aliases=[
                    'lamina', 'lámina', 'sheet metal', 'chapa', 'hoja',
                    'lamina antiderrapante', 'antiderrapante'
                ],
                dimension_pattern=r'lamina\s*cal\s*(\d+)|cal\s*(\d+)',
                typical_dimensions=['gauge'],
                unit_type='sheet',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'PLACA': MaterialType(
                primary_name='PLACA',
                aliases=[
                    'placa', 'plate', 'plancha', 'chapa gruesa'
                ],
                dimension_pattern=r'placa\s*(\d+/\d+|\d+\.?\d*)',
                typical_dimensions=['thickness'],
                unit_type='plate',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'CANAL': MaterialType(
                primary_name='CANAL',
                aliases=[
                    'canal', 'channel', 'perfil c', 'c-channel'
                ],
                dimension_pattern=r'canal\s*(\d+)"\s*\((\d+)mm\s*esp\)',
                typical_dimensions=['height', 'thickness'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'TUBO': MaterialType(
                primary_name='TUBO',
                aliases=[
                    'tubo', 'pipe', 'tuberia', 'cañeria'
                ],
                dimension_pattern=r'tubo\s*(\d+\.?\d*)\s*"?\s*cédula\s*(\d+)',
                typical_dimensions=['diameter', 'schedule'],
                unit_type='pipe',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'SOLERA': MaterialType(
                primary_name='SOLERA',
                aliases=[
                    'solera', 'flat bar', 'barra plana', 'flatbar'
                ],
                dimension_pattern=r'solera\s*(\d+)"\s*(\d+/\d+|\d+\.?\d*)\s*esp',
                typical_dimensions=['width', 'thickness'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'ANGULO': MaterialType(
                primary_name='ANGULO',
                aliases=[
                    'angulo', 'angle', 'angular', 'perfil l', 'l-shape'
                ],
                dimension_pattern=r'angulo\s*(\d+)"\s*(\d+/\d+|\d+\.?\d*)\s*esp',
                typical_dimensions=['leg', 'thickness'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'VIGA': MaterialType(
                primary_name='VIGA',
                aliases=[
                    'viga', 'beam', 'viga ipr', 'viga ips', 'ipr', 'ips'
                ],
                dimension_pattern=r'viga\s*(ipr|ips)\s*(\d+)"?(?:x(\d+)"?)?',
                typical_dimensions=['type', 'height', 'width'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            ),
            
            'BOLT': MaterialType(
                primary_name='BOLT',
                aliases=[
                    'bolt', 'perno', 'tornillo', 'screw', 'fastener',
                    'hex bolt', 'machine screw'
                ],
                dimension_pattern=r'(\d+\/?\d*)"?\s*x\s*(\d+\.?\d*)"?',
                typical_dimensions=['diameter', 'length'],
                unit_type='fastener',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'EVA_FOAM': MaterialType(
                primary_name='EVA_FOAM',
                aliases=[
                    'eva foam', 'foam', 'espuma', 'eva foam color negro',
                    'eva foam negro', 'foam color negro', 'espuma eva'
                ],
                dimension_pattern=r'eva\s+foam.*?(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm|(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm\s*x\s*(\d+\.?\d*)\s*mm',
                typical_dimensions=['thickness', 'width', 'length'],
                unit_type='industrial',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'LONA_INDUSTRIAL': MaterialType(
                primary_name='LONA_INDUSTRIAL',
                aliases=[
                    'lona industrial', 'lona', 'lona transparente', 
                    'lona industrial transparente', 'lona color blanco',
                    'lona industrial color blanco', 'lona blanco', 'textil'
                ],
                dimension_pattern=r'lona.*?(\d+\.?\d*)\s*mm|(\d+\.?\d*)\s*mm.*lona',
                typical_dimensions=['length'],
                unit_type='textile',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'VELCRO': MaterialType(
                primary_name='VELCRO',
                aliases=[
                    'velcro', 'velcro with adhesive', 'velcro with adhesive loop',
                    'velcro adhesive', 'adhesive loop', 'hook and loop'
                ],
                dimension_pattern=r'velcro.*?(\d+)"?\s*x\s*(\d+\.?\d*)\s*mm|(\d+)"?\s*x\s*(\d+\.?\d*)\s*mm.*velcro',
                typical_dimensions=['width', 'length'],
                unit_type='adhesive',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'STACKING_CAP': MaterialType(
                primary_name='STACKING_CAP',
                aliases=[
                    'stacking cap', 'cap', 'tapa', 'stacking', 'cap livonia',
                    'stamp stacking cap'
                ],
                dimension_pattern=r'stacking\s+cap.*?(\w+[-_]\w+)',
                typical_dimensions=['model'],
                unit_type='hardware',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'TEXTIL': MaterialType(
                primary_name='TEXTIL',
                aliases=[
                    'textil', 'textile', 'textil para componentes',
                    'textil clase a', 'componentes clase a', 'fabric'
                ],
                dimension_pattern=r'textil.*clase\s*(\w+)',
                typical_dimensions=['class'],
                unit_type='textile',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'PLASTICO_EPDM': MaterialType(
                primary_name='PLASTICO_EPDM',
                aliases=[
                    'plastico de epdm', 'epdm', 'plastico epdm', 'rubber epdm',
                    'epdm rubber', 'plastico'
                ],
                dimension_pattern=r'plastico.*?(\d+/\d+|\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)\s*mm|(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)"?\s*x\s*(\d+\.?\d*)\s*mm',
                typical_dimensions=['thickness', 'width', 'length'],
                unit_type='industrial',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'REFUERZO': MaterialType(
                primary_name='REFUERZO',
                aliases=[
                    'refuerzo', 'refuerzo con costura', 'reinforcement',
                    'costura', 'refuerzo textil'
                ],
                dimension_pattern=r'refuerzo.*costura',
                typical_dimensions=['type'],
                unit_type='textile',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'AGARRADERA': MaterialType(
                primary_name='AGARRADERA',
                aliases=[
                    'agarradera', 'handle', 'asa', 'grip', 'manija'
                ],
                dimension_pattern=r'agarradera',
                typical_dimensions=['type'],
                unit_type='hardware',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'PUNTABROCA': MaterialType(
                primary_name='PUNTABROCA',
                aliases=[
                    'puntabroca', 'drill bit', 'broca', 'bit'
                ],
                dimension_pattern=r'puntabroca\s*(\d+/\d+|\d+\.?\d*)"?',
                typical_dimensions=['diameter'],
                unit_type='tool',
                category=MaterialCategory.INDUSTRIAL_MISCELLANEOUS
            ),
            
            'CANAL_FORMADO': MaterialType(
                primary_name='CANAL_FORMADO',
                aliases=[
                    'canal formado', 'formed channel', 'canal', 'channel formado'
                ],
                dimension_pattern=r'canal\s+formado.*cal\s*(\d+)',
                typical_dimensions=['gauge'],
                unit_type='structural',
                category=MaterialCategory.STEEL_STRUCTURAL
            )
        }
        
        return materials
    
    def _build_alias_map(self) -> Dict[str, str]:
        """Build reverse mapping from aliases to primary material names"""
        alias_map = {}
        
        for primary_name, material in self.materials.items():
            # Map primary name to itself
            alias_map[primary_name.lower()] = primary_name
            
            # Map all aliases to primary name
            for alias in material.aliases:
                alias_map[alias.lower()] = primary_name
        
        return alias_map
    
    def identify_material_type(self, text: str) -> Optional[str]:
        """
        Identify material type from description text
        Returns primary material name or None if not found
        """
        text_lower = text.lower().strip()
        
        # Direct match first
        if text_lower in self.alias_map:
            return self.alias_map[text_lower]
        
        # Priority aliases - check these first for better accuracy
        priority_patterns = [
            # Industrial materials patterns - higher priority
            (r'eva\s+foam.*color\s+negro.*\d+\s*mm\s*x\s*\d+\s*mm\s*x\s*\d+\s*mm', 'EVA_FOAM'),  # "EVA FOAM COLOR NEGRO DE 184 mm x 73 mm x 923 mm"
            (r'eva\s+foam.*\d+\s*mm\s*x\s*\d+\s*mm\s*x\s*\d+\s*mm', 'EVA_FOAM'),  # Generic EVA FOAM with dimensions
            (r'lona\s+industrial.*color\s+blanco.*\d+\s*mm', 'LONA_INDUSTRIAL'),    # "LONA INDUSTRIAL COLOR BLANCO PARA REFUERZO x 880 mm"
            (r'lona\s+industrial.*transparente', 'LONA_INDUSTRIAL'),                # "LONA INDUSTRIAL TRANSPARENTE"
            (r'velcro\s+with\s+adhesive\s+loop.*\d+"?\s*x\s*\d+\s*mm', 'VELCRO'),  # "VELCRO WITH ADHESIVE LOOP 2"x 1117 mm"
            (r'stacking\s+cap.*\d+[-_]\w+', 'STACKING_CAP'),                       # "STACKING CAP 1738-B_NH LIVONIA"
            (r'textil\s+para\s+componentes\s+clase\s+a', 'TEXTIL'),                # "Textil para componentes clase A"
            (r'plastico\s+de\s+epdm.*\d+/\d+.*x.*\d+\s*mm', 'PLASTICO_EPDM'),     # "PLASTICO DE EPDM DE 1/8" x 4" x 1089 mm"
            (r'refuerzo\s+con\s+costura', 'REFUERZO'),                             # "REFUERZO CON COSTURA"
            (r'puntabroca\s+\d+/\d+', 'PUNTABROCA'),                               # "PUNTABROCA 1/4""
            (r'canal\s+formado\s+cal\.\d+', 'CANAL_FORMADO'),                      # "CANAL FORMADO CAL.10"
            (r'tubo\s+\d+/\d+.*ced\.\d+.*x\s*\d+\s*mm', 'TUBO'),                 # "TUBO 1/2" CED.30 x 1112 mm"
            (r'solera\s+\d+/\d+.*x.*x\s*\d+\s*mm', 'SOLERA'),                     # "SOLERA 3/16" x 2.5" x 1041 mm"
            (r'lamina\s+cal\.\d+.*x.*mm', 'LAMINA'),                               # "LAMINA CAL.10 x 220 mm x 338.7 mm"
            
            # PTR patterns with fractional dimensions
            (r'ptr\s*\d+\s*/?\s*\d*\s*"?\s*x.*cal', 'PTR'),  # "PTR 1 1/4" x 1 1/4" CAL 14"
            (r'ptr\s*\d+\s*"?\s*x\s*\d+', 'PTR'),           # "PTR 2" x 2""
            
            # LAMINA patterns (updated to avoid conflicts)
            (r'lamina\s*cal\s*\d+(?!\s*x)', 'LAMINA'),      # "LAMINA CAL 14" but not with dimensions
            (r'lamina\s*antiderrapante', 'LAMINA'),          # "LAMINA Antiderrapante"
            
            # PLACA patterns  
            (r'placa\s*\d+/\d+.*x\s*\d+\s*mm\s*x\s*\d+\s*mm', 'PLACA'),         # "PLACA 1/4" x 47 mm x 47 mm"
            (r'placa\s*\d+/\d+', 'PLACA'),                   # "Placa 1/4"
            (r'placa\s*\d+\.?\d*', 'PLACA'),                 # "Placa 0.25"
            
            # CANAL patterns
            (r'canal\s*\d+"\s*\(.*esp\)', 'CANAL'),          # "Canal 3" (4mm esp)"
            
            # TUBO patterns (updated to avoid conflicts)  
            (r'tubo\s*\d+.*cédula', 'TUBO'),                 # "Tubo 1/2" Cédula 30"
            
            # SOLERA patterns (updated to avoid conflicts)
            (r'solera\s*\d+".*esp', 'SOLERA'),               # "Solera 1" 1/8 Esp"
            
            # ANGULO patterns
            (r'angulo\s*\d+".*esp', 'ANGULO'),               # "Angulo 1" 1/8 Esp"
            
            # VIGA patterns
            (r'viga\s*ip[rs]', 'VIGA'),                      # "Viga IPR 6x4""
            
            # Specific patterns at start of text
            (r'^pl\s+\d', 'HRS'),             # "PL .250 X..."
            (r'^fb\s+\d', 'FB'),              # "FB .25 X..."
            (r'^hss\s+\d', 'HSS'),            # "HSS 2.00 X..."
            (r'^\d+\.?\d*\s+dia\.?\s*x', 'RB'),  # ".50 DIA. x..."
            
            # Material keywords in text
            (r'\bflat\s+bar\b', 'FB'),
            (r'\bround\s+bar\b', 'RB'),
            (r'\bh\.?r\.?s\.?\b', 'HRS'),     # H.R.S. indicates HRS
            (r'\bstl\s+tubing\b', 'HSS'),     # STL TUBING indicates HSS
            (r'\bstl\s+\w*\s*2x2', 'HSS'),   # STL Tubing o HSS 2x2"
            (r'\bmetal\s+desplegado', 'LAMINA'), # Metal desplegado
            (r'\bblack\s+pipe\b', 'TUBO'),
            (r'\bseamless\b', 'TUBO'),
            
            # Industrial hardware patterns
            (r'\bagarradera\b', 'AGARRADERA'), # Handle/grip components
            
            # Carpet rack specific patterns
            (r'stamp\s+stacking\s+cap', 'STACKING_CAP'), # Updated to use correct type
        ]
        
        # Check priority patterns first
        for pattern, material_type in priority_patterns:
            if re.search(pattern, text_lower):
                return material_type
        
        # Fuzzy matching with word boundaries for better accuracy
        for alias, primary_name in self.alias_map.items():
            # For short aliases like "pl", "fb", require word boundary
            if len(alias) <= 3:
                pattern = r'\b' + re.escape(alias) + r'\b'
                if re.search(pattern, text_lower):
                    return primary_name
            else:
                # For longer aliases, simple containment is OK
                if alias in text_lower:
                    return primary_name
        
        # Pattern-based detection for special cases
        if re.search(r'\d+\.?\d*"?\s*x\s*\d+\.?\d*"?\s*x\s*\d+\.?\d*"?\s*x\s*\d+\.?\d*"?', text_lower):
            # 4 dimensions usually indicate PTR/HSS
            if any(keyword in text_lower for keyword in ['tubo', 'hss', 'structural']):
                return 'PTR'
        
        return None
    
    def get_dimension_pattern(self, material_type: str) -> Optional[str]:
        """Get regex pattern for extracting dimensions of a material type"""
        if material_type in self.materials:
            return self.materials[material_type].dimension_pattern
        return None
    
    def get_dimension_labels(self, material_type: str) -> List[str]:
        """Get dimension labels for a material type"""
        if material_type in self.materials:
            return self.materials[material_type].typical_dimensions
        return []
    
    def get_material_info(self, material_type: str) -> Optional[MaterialType]:
        """Get complete material information"""
        return self.materials.get(material_type)
    
    def normalize_material_name(self, text: str) -> Optional[str]:
        """
        Normalize material name to standard format
        Example: "tubo cuadrado" -> "PTR"
        """
        material_type = self.identify_material_type(text)
        return material_type
    
    def get_all_material_types(self) -> List[str]:
        """Get list of all supported material types"""
        return list(self.materials.keys())
    
    def is_structural_material(self, material_type: str) -> bool:
        """Check if material is structural type"""
        material = self.materials.get(material_type)
        return material is not None and material.unit_type == 'structural'
    
    def is_steel_structural_material(self, material_type: str) -> bool:
        """Check if material requires detailed dimension extraction (steel structural materials)"""
        material = self.materials.get(material_type)
        return material is not None and material.category == MaterialCategory.STEEL_STRUCTURAL
    
    def is_industrial_material(self, material_type: str) -> bool:
        """Check if material is industrial miscellaneous (only description and quantity)"""
        material = self.materials.get(material_type)
        return material is not None and material.category == MaterialCategory.INDUSTRIAL_MISCELLANEOUS
    
    def get_material_category(self, material_type: str) -> Optional[MaterialCategory]:
        """Get the processing category for a material type"""
        material = self.materials.get(material_type)
        return material.category if material else None