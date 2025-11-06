"""
DeepSeek AI Extractor - AI-powered material extraction using DeepSeek API
"""
import json
import logging
import re
import requests
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import fitz  # PyMuPDF

from ..utils.logger import get_logger
from ..utils.extraction_validator import extraction_validator
from ..classifiers.material_classifier import MaterialClassifier, MaterialClassification
from ..extractors.dimension_extractor import DimensionExtractor, ExtractedDimensions

logger = get_logger(__name__)


@dataclass
class AIExtractedMaterial:
    """Single material extracted by AI with enhanced classification"""
    id: str
    description: str
    quantity: Optional[float] = None
    page_number: int = 1
    confidence: float = 1.0

    # Nueva información de clasificación
    material_type: Optional[str] = None  # PTR, LAMINA, etc.
    is_known_material: bool = False      # Si está en tabla CWS
    measurement_type: str = "pieza"      # lineal, area, pieza

    # Dimensiones extraídas
    largo: Optional[float] = None
    ancho: Optional[float] = None
    espesor: Optional[float] = None

    # Metadatos adicionales
    dimension_confidence: float = 0.0
    classification_confidence: float = 0.0


@dataclass
class AIExtractionResult:
    """Results from AI-powered extraction"""
    materials: List[AIExtractedMaterial]
    total_pages_processed: int
    total_materials_found: int
    processing_time_seconds: float
    total_cost_usd: float
    errors: List[str]


class DeepSeekExtractor:
    """
    AI-powered material extractor using DeepSeek API
    Processes entire PDFs and extracts materials directly with AI
    """
    
    def __init__(self, api_key: Optional[str] = None):
        # DeepSeek API configuration (via OpenRouter)
        self.api_key = api_key or self._get_api_key()

        # Detect if this is an OpenRouter key and configure accordingly
        if self.api_key.startswith("sk-or-"):
            self.api_url = "https://openrouter.ai/api/v1/chat/completions"
            self.model = "deepseek/deepseek-chat"
            self.use_openrouter = True
            logger.info("Using OpenRouter for DeepSeek access")
        else:
            self.api_url = "https://api.deepseek.com/v1/chat/completions"
            self.model = "deepseek-chat"
            self.use_openrouter = False
            logger.info("Using DeepSeek direct API")

        # Pricing (per 1M tokens)
        self.input_cost_per_1m = 0.14  # USD
        self.output_cost_per_1m = 0.28  # USD

        # Request settings
        self.max_retries = 3
        self.retry_delay = 1.0
        self.timeout = 30

        # Initialize new components
        self.material_classifier = MaterialClassifier()
        self.dimension_extractor = DimensionExtractor()
        logger.info("Inicializados clasificador y extractor de dimensiones")
        
    def process_pdf(self, pdf_path: str) -> AIExtractionResult:
        """
        Process entire PDF with AI to extract materials from all pages
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            AIExtractionResult with all extracted materials
        """
        start_time = time.time()
        all_materials = []
        errors = []
        total_cost = 0.0
        
        logger.info(f"Starting AI extraction for PDF: {pdf_path}")
        
        try:
            # Extract text from all pages
            doc = fitz.open(pdf_path)
            total_pages = len(doc)
            
            for page_num in range(total_pages):
                try:
                    page = doc[page_num]
                    page_text = page.get_text()

                    # Process all pages - no filtering
                    logger.debug(f"Page {page_num + 1}: Processing ({len(page_text)} characters)")
                    
                    logger.info(f"Processing page {page_num + 1} with AI...")

                    # Extract materials using intelligent chunking for dense pages
                    page_materials, page_cost = self._extract_from_dense_page(
                        page_text, page_num + 1
                    )
                    
                    all_materials.extend(page_materials)
                    total_cost += page_cost
                    
                    logger.info(f"Page {page_num + 1}: Found {len(page_materials)} materials")
                    
                except Exception as e:
                    error_msg = f"Error processing page {page_num + 1}: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
            
            doc.close()
            
        except Exception as e:
            error_msg = f"Error opening PDF: {str(e)}"
            logger.error(error_msg)
            errors.append(error_msg)
        
        processing_time = time.time() - start_time
        
        result = AIExtractionResult(
            materials=all_materials,
            total_pages_processed=total_pages if 'total_pages' in locals() else 0,
            total_materials_found=len(all_materials),
            processing_time_seconds=processing_time,
            total_cost_usd=total_cost,
            errors=errors
        )
        
        logger.info(f"AI extraction completed: {len(all_materials)} materials from {result.total_pages_processed} pages (${total_cost:.4f})")
        
        return result
    
    def _extract_materials_from_page(self, page_text: str, page_number: int) -> Tuple[List[AIExtractedMaterial], float]:
        """
        Extract materials from a single page using AI
        
        Args:
            page_text: Raw text from the page
            page_number: Page number for reference
            
        Returns:
            Tuple of (materials_list, cost_usd)
        """
        logger.info(f"Extracting materials from page {page_number}")
        logger.debug(f"Page text length: {len(page_text)} characters")
        logger.debug(f"First 500 chars: {page_text[:500]}...")
        
        # Prepare the prompt
        prompt = self._create_extraction_prompt(page_text, page_number)
        logger.debug(f"Prompt created, length: {len(prompt)} characters")
        
        # Make API request with retry logic
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Making API request (attempt {attempt + 1}/{self.max_retries})")
                response_data, cost = self._make_api_request(prompt)
                logger.info(f"API request successful, cost: ${cost:.4f}")
                logger.debug(f"Raw API response: {response_data[:500]}...")
                
                # Parse AI response
                materials = self._parse_ai_response(response_data, page_number)
                logger.info(f"Parsed {len(materials)} materials from page {page_number}")
                
                return materials, cost
                
            except Exception as e:
                logger.warning(f"API request attempt {attempt + 1} failed: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                else:
                    logger.error(f"All API attempts failed for page {page_number}: {str(e)}")
                    return [], 0.0
        
        return [], 0.0

    def _is_dense_page(self, page_text: str) -> bool:
        """
        Detecta si una página necesita chunking debido a alta densidad de materiales

        Args:
            page_text: Texto de la página

        Returns:
            bool: True si la página es densa y necesita chunking
        """
        # Indicadores de densidad de materiales
        material_indicators = len(re.findall(r'\b\d+\s+\d+\s+', page_text))  # Patrón cantidad + número
        table_rows = len(re.findall(r'\n\s*\d{1,3}\s+', page_text))         # Filas numeradas
        total_length = len(page_text)

        # Material keywords density
        material_keywords = ['PTR', 'ANGULO', 'PLACA', 'SOLERA', 'LAMINA', 'TUBO', 'CANAL']
        material_count = sum(page_text.upper().count(keyword) for keyword in material_keywords)

        is_dense = (material_indicators > 40 or
                   table_rows > 50 or
                   total_length > 8000 or
                   material_count > 80)

        if is_dense:
            logger.info(f"Dense page detected: {material_indicators} material indicators, "
                       f"{table_rows} table rows, {total_length} chars, {material_count} material keywords")

        return is_dense

    def _chunk_by_row_numbers(self, page_text: str, chunk_size: int = 25) -> List[str]:
        """
        Divide página por números de fila secuenciales

        Args:
            page_text: Texto de la página
            chunk_size: Número de filas por chunk

        Returns:
            Lista de chunks de texto
        """
        lines = page_text.split('\n')
        chunks = []
        current_chunk = []
        current_row_count = 0
        header_lines = []
        in_table = False

        # Identificar encabezados (antes de que empiecen las filas numeradas)
        for i, line in enumerate(lines):
            if re.match(r'^\s*\d{1,3}\s+', line.strip()):
                in_table = True
                header_lines = lines[:i]  # Guardar encabezados
                break

        for line in lines:
            # Si todavía no estamos en tabla, agregar a encabezados
            if not in_table:
                if re.match(r'^\s*\d{1,3}\s+', line.strip()):
                    in_table = True
                else:
                    continue

            current_chunk.append(line)

            # Detectar si la línea tiene un número de fila
            if re.match(r'^\s*\d{1,3}\s+', line.strip()):
                current_row_count += 1

                # Crear chunk cuando alcance el tamaño deseado
                if current_row_count >= chunk_size:
                    # Agregar encabezados al chunk para contexto
                    chunk_with_headers = header_lines + current_chunk
                    chunks.append('\n'.join(chunk_with_headers))
                    current_chunk = []
                    current_row_count = 0

        # Agregar chunk final si tiene contenido
        if current_chunk:
            chunk_with_headers = header_lines + current_chunk
            chunks.append('\n'.join(chunk_with_headers))

        # Si no se crearon chunks suficientes, usar chunking por longitud como fallback
        if len(chunks) <= 1:
            logger.info("Row-based chunking ineffective, falling back to length-based")
            return self._chunk_by_length(page_text, max_chars=3000, overlap=300)

        # Si hay muy pocos chunks para una página densa, reducir chunk_size
        elif len(chunks) <= 2 and current_row_count > 50:
            logger.info(f"Page has {current_row_count} rows but only {len(chunks)} chunks, reducing chunk size")
            return self._chunk_by_row_numbers(page_text, chunk_size=15)

        logger.info(f"Row-based chunking: {len(chunks)} chunks created")
        return chunks

    def _chunk_by_material_types(self, page_text: str) -> List[str]:
        """
        Divide página por secciones de tipos de material

        Args:
            page_text: Texto de la página

        Returns:
            Lista de chunks por tipo de material
        """
        # Definir secciones de materiales en orden típico
        material_sections = [
            ('PTR', ['PTR']),
            ('ANGULO', ['ANGULO']),
            ('SOLERA', ['SOLERA']),
            ('PLACA', ['PLACA']),
            ('LAMINA', ['LAMINA']),
            ('HARDWARE', ['TORNILLO', 'TUERCA', 'REMACHE', 'RONDANA', 'PIJA'])
        ]

        lines = page_text.split('\n')
        chunks = {}
        current_section = 'GENERAL'

        for line in lines:
            line_upper = line.upper()

            # Determinar sección actual basada en contenido
            for section_name, keywords in material_sections:
                if any(keyword in line_upper for keyword in keywords):
                    current_section = section_name
                    break

            # Agregar línea a la sección actual
            if current_section not in chunks:
                chunks[current_section] = []
            chunks[current_section].append(line)

        # Convertir a lista de strings, combinando secciones pequeñas
        result_chunks = []
        for section_name, section_lines in chunks.items():
            section_text = '\n'.join(section_lines)
            if len(section_text.strip()) > 200:  # Solo chunks con contenido sustancial
                result_chunks.append(section_text)

        logger.info(f"Material-type chunking: {len(result_chunks)} chunks created")
        return result_chunks

    def _chunk_by_length(self, page_text: str, max_chars: int = 4000, overlap: int = 500) -> List[str]:
        """
        Divide página por longitud con overlap para preservar contexto

        Args:
            page_text: Texto de la página
            max_chars: Máximo caracteres por chunk
            overlap: Caracteres de overlap entre chunks

        Returns:
            Lista de chunks con overlap
        """
        if len(page_text) <= max_chars:
            return [page_text]

        chunks = []
        start = 0

        while start < len(page_text):
            end = start + max_chars

            # Buscar un salto de línea natural cerca del final
            if end < len(page_text):
                # Buscar hacia atrás por un salto de línea
                newline_pos = page_text.rfind('\n', start + max_chars - 200, end)
                if newline_pos > start:
                    end = newline_pos + 1

            chunk = page_text[start:end]
            chunks.append(chunk)

            # Siguiente chunk con overlap
            start = end - overlap if end < len(page_text) else end

        logger.info(f"Length-based chunking: {len(chunks)} chunks created")
        return chunks

    def _smart_chunk_page(self, page_text: str) -> List[str]:
        """
        Aplica la mejor estrategia de chunking basada en el contenido

        Args:
            page_text: Texto de la página

        Returns:
            Lista de chunks optimizados
        """
        # Detectar número de filas para ajustar chunk_size
        row_count = len(re.findall(r'\n\s*\d{1,3}\s+', page_text))

        # Estrategia 1: Por filas numeradas (mejor para tablas estructuradas)
        if row_count > 30:
            logger.info(f"Using row-based chunking strategy for {row_count} rows")
            # Ajustar chunk_size basado en densidad de la página
            if row_count > 80:
                chunk_size = 15  # Para páginas muy densas como la página 2
            elif row_count > 50:
                chunk_size = 20
            else:
                chunk_size = 25
            return self._chunk_by_row_numbers(page_text, chunk_size=chunk_size)

        # Estrategia 2: Por tipos de material (mejor para secciones claras)
        elif len(re.findall(r'PTR|ANGULO|PLACA|SOLERA|LAMINA', page_text)) > 20:
            logger.info("Using material-type chunking strategy")
            return self._chunk_by_material_types(page_text)

        # Estrategia 3: Por longitud con overlap (fallback general)
        else:
            logger.info("Using length-based chunking strategy")
            return self._chunk_by_length(page_text, max_chars=4000, overlap=500)

    def _deduplicate_materials(self, materials: List) -> List:
        """
        Elimina materiales duplicados basado en descripción similar

        Args:
            materials: Lista de materiales extraídos

        Returns:
            Lista de materiales únicos
        """
        if not materials:
            return materials

        unique_materials = []
        seen_descriptions = set()

        for material in materials:
            # Normalizar descripción para comparación
            desc_normalized = material.description.lower().strip()

            # Normalización menos agresiva para evitar falsos duplicados
            desc_key = re.sub(r'\s+', ' ', desc_normalized)
            # Solo remover puntuación común, mantener números y dimensiones
            desc_key = re.sub(r'[,.;:]', '', desc_key)
            # Mantener dimensiones importantes como 1/2", 3/8", etc.
            desc_key = re.sub(r'\s+', ' ', desc_key).strip()

            if desc_key not in seen_descriptions:
                seen_descriptions.add(desc_key)
                unique_materials.append(material)
            else:
                logger.debug(f"Duplicate material removed: {material.description[:50]}...")

        logger.info(f"Deduplication: {len(materials)} -> {len(unique_materials)} materials")
        return unique_materials

    def _extract_from_dense_page(self, page_text: str, page_number: int) -> Tuple[List, float]:
        """
        Procesa páginas densas usando chunking automático

        Args:
            page_text: Texto de la página
            page_number: Número de página

        Returns:
            Tuple de (materiales_únicos, costo_total)
        """
        # Verificar si la página necesita chunking
        if not self._is_dense_page(page_text):
            logger.debug(f"Page {page_number} is not dense, using standard processing")
            return self._extract_materials_from_page(page_text, page_number)

        logger.info(f"Page {page_number} is dense, applying intelligent chunking...")

        # Aplicar chunking inteligente
        chunks = self._smart_chunk_page(page_text)
        all_materials = []
        total_cost = 0.0

        for i, chunk in enumerate(chunks):
            logger.info(f"Processing chunk {i+1}/{len(chunks)} of page {page_number}")
            logger.debug(f"Chunk {i+1} size: {len(chunk)} characters")

            try:
                # Procesar cada chunk individualmente
                chunk_materials, chunk_cost = self._extract_materials_from_page(chunk, page_number)
                all_materials.extend(chunk_materials)
                total_cost += chunk_cost

                logger.info(f"Chunk {i+1}: Found {len(chunk_materials)} materials, cost ${chunk_cost:.4f}")

            except Exception as e:
                logger.error(f"Error processing chunk {i+1} of page {page_number}: {str(e)}")
                continue

        # Deduplicar materiales entre chunks
        unique_materials = self._deduplicate_materials(all_materials)

        logger.info(f"Page {page_number} chunked processing complete: "
                   f"{len(all_materials)} total -> {len(unique_materials)} unique materials, "
                   f"total cost ${total_cost:.4f}")

        return unique_materials, total_cost

    def _create_extraction_prompt(self, page_text: str, page_number: int) -> str:
        """Create simplified prompt focused on literal text extraction"""

        prompt = f"""Extract ALL materials from engineering drawing tables on this page. Copy the exact text as written - do NOT interpret or modify anything.

PAGE {page_number}:
{page_text}

INSTRUCTIONS:
1. FIND MATERIAL TABLES with these patterns:
   - Sequential numbers (01, 02, 03... or 1, 2, 3...)
   - Quantity column (numbers like 1, 2, 8, 32)
   - Description column (material names and specs)

2. EXTRACT EVERYTHING from each table row:
   - Copy the complete material description EXACTLY as written
   - Include ALL text from the row (combine multiple columns if needed)
   - Include ALL numbers, dimensions, codes, and specifications
   - Include process terms like MAQUINADO, DOBLEZ, CTE ESPECIAL

3. SIMPLE RULE for trailing numbers:
   - If you see large numbers (>50) at the end of material descriptions, INCLUDE them
   - Examples: "PTR 1-1/2\" ASTM A-500 1496" -> keep "1496"
   - Examples: "ANGULO 3/16\" x 1-1/2\" ASTM A-36 140 MAQUINADO" -> keep "140"
   - Examples: "TUBO 1-1/4\" CED.30 ASTM A-36 1203 DOBLEZ" -> keep "1203"

4. COPY ALL MATERIAL TYPES:
   - Structural: PTR, LAMINA, PLACA, SOLERA, ANGULO, CANAL, TUBO
   - Hardware: TORNILLO, TUERCA, REMACHE, RONDANA, RODAJA
   - Others: BANDA, GOMA, PLÁSTICO, everything listed in tables

OUTPUT FORMAT (JSON only):
{{
  "materials": [
    {{"id": "01", "description": "exact text from table", "quantity": number}},
    {{"id": "02", "description": "exact text from table", "quantity": number}}
  ]
}}

CRITICAL: Do NOT interpret, analyze, or modify the text. Just copy exactly what you see in the tables.
"""

        return prompt

    def _make_api_request(self, prompt: str) -> Tuple[str, float]:
        """
        Make request to DeepSeek API (via OpenRouter or direct)

        Args:
            prompt: The extraction prompt

        Returns:
            Tuple of (response_text, cost_usd)
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Add OpenRouter-specific headers if using OpenRouter
        if self.use_openrouter:
            headers.update({
                "HTTP-Referer": "http://localhost:8501",  # Required for OpenRouter
                "X-Title": "Engineering Plans Analyzer"
            })
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.0,  # Zero temperature for maximum consistency
            "max_tokens": 2000,  # Sufficient for material lists
            "stream": False
        }
        
        response = requests.post(
            self.api_url,
            headers=headers,
            json=payload,
            timeout=self.timeout
        )
        
        response.raise_for_status()
        
        data = response.json()
        
        # Calculate cost
        usage = data.get("usage", {})
        input_tokens = usage.get("prompt_tokens", 0)
        output_tokens = usage.get("completion_tokens", 0)
        
        cost = (
            (input_tokens / 1_000_000) * self.input_cost_per_1m +
            (output_tokens / 1_000_000) * self.output_cost_per_1m
        )
        
        response_text = data["choices"][0]["message"]["content"]
        
        logger.debug(f"API response: {input_tokens} input + {output_tokens} output tokens = ${cost:.4f}")
        
        return response_text, cost
    
    def _parse_ai_response(self, response_text: str, page_number: int) -> List[AIExtractedMaterial]:
        """
        Parse AI response and convert to MaterialEntry objects
        
        Args:
            response_text: Raw AI response
            page_number: Page number for reference
            
        Returns:
            List of AIExtractedMaterial objects
        """
        materials = []
        
        try:
            logger.debug(f"Parsing AI response for page {page_number}")
            logger.debug(f"Raw response: {response_text}")

            # Clean response text - remove any markdown formatting
            clean_text = response_text.strip()
            if clean_text.startswith("```json"):
                clean_text = clean_text[7:]
            if clean_text.startswith("```"):
                clean_text = clean_text[3:]
            if clean_text.endswith("```"):
                clean_text = clean_text[:-3]
            clean_text = clean_text.strip()

            # Fix encoding issues and problematic characters
            clean_text = self._fix_encoding_issues(clean_text)

            logger.debug(f"Cleaned response: {clean_text}")

            # Parse JSON with robust error handling
            data = self._safe_json_parse(clean_text)
            logger.debug(f"Parsed JSON data: {data}")
            
            if not isinstance(data, dict):
                logger.warning(f"AI response is not a dict: {type(data)}")
                return materials
                
            if "materials" not in data:
                logger.warning(f"AI response missing 'materials' key. Keys found: {list(data.keys())}")
                return materials
            
            materials_data = data["materials"]
            logger.debug(f"Found {len(materials_data)} materials in response")
            
            # Convert to AIExtractedMaterial objects
            for i, item in enumerate(materials_data):
                logger.debug(f"Processing material {i+1}: {item}")
                
                if not isinstance(item, dict):
                    logger.warning(f"Material {i+1} is not a dict: {type(item)}")
                    continue
                
                material_id = str(item.get("id", "")).strip()
                description = str(item.get("description", "")).strip()

                if not material_id or not description:
                    logger.warning(f"Material {i+1} missing id or description: id='{material_id}', desc='{description}'")
                    continue

                # Filtrar ensambles y componentes no-materiales
                assembly_keywords = ['base', 'sub assy', 'assembly', 'assy', 'complete', 'rack complete']
                desc_lower = description.lower()
                if any(keyword in desc_lower for keyword in assembly_keywords):
                    logger.debug(f"Ensamble filtrado: {description}")
                    continue
                
                # Parse quantity
                quantity = None
                qty_raw = item.get("quantity")
                if qty_raw is not None:
                    try:
                        quantity = float(qty_raw)
                    except (ValueError, TypeError):
                        logger.debug(f"Could not parse quantity '{qty_raw}' for material {material_id}")
                        pass
                
                # Aplicar nuevo flujo: Clasificación + Extracción de dimensiones
                classification = self._classify_and_extract_dimensions(description)

                material = AIExtractedMaterial(
                    id=material_id,
                    description=description,
                    quantity=quantity,
                    page_number=page_number,
                    confidence=0.9,  # High confidence for AI extraction

                    # Nueva información de clasificación
                    material_type=classification.get('material_type'),
                    is_known_material=classification.get('is_known_material', False),
                    measurement_type=classification.get('measurement_type', 'pieza'),

                    # Dimensiones extraídas
                    largo=classification.get('largo'),
                    ancho=classification.get('ancho'),
                    espesor=classification.get('espesor'),

                    # Metadatos adicionales
                    dimension_confidence=classification.get('dimension_confidence', 0.0),
                    classification_confidence=classification.get('classification_confidence', 0.0)
                )
                
                materials.append(material)
                logger.debug(f"Successfully parsed material: {material_id} - {description[:50]}...")
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response as JSON: {e}")
            logger.error(f"Clean text was: {clean_text}")
        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
            logger.error(f"Response text: {response_text}")
        
        logger.info(f"Parsed {len(materials)} materials from page {page_number}")
        return materials

    def _classify_and_extract_dimensions(self, description: str) -> Dict:
        """
        Aplica el nuevo flujo: Clasificación CWS + Extracción de dimensiones

        Args:
            description: Descripción del material extraída por IA

        Returns:
            Dict con clasificación y dimensiones extraídas
        """
        logger.debug(f"Aplicando nuevo flujo para: '{description}'")

        # Paso 1: Clasificar material con tabla CWS
        classification = self.material_classifier.classify_material(description)

        result = {
            'material_type': classification.material_type,
            'is_known_material': classification.is_known_material,
            'measurement_type': classification.measurement_type,
            'classification_confidence': classification.confidence
        }

        # Paso 2: Extraer dimensiones si es material conocido
        if classification.is_known_material:
            logger.debug(f"Material '{classification.material_type}' conocido en CWS - extrayendo dimensiones")

            # Extraer dimensiones con análisis semántico
            dimensions = self.dimension_extractor.extract_dimensions(
                description,
                classification.material_type
            )

            result.update({
                'largo': dimensions.largo,
                'ancho': dimensions.ancho,
                'espesor': dimensions.espesor,
                'dimension_confidence': dimensions.confidence
            })

            logger.debug(f"Dimensiones extraídas: L={dimensions.largo}, A={dimensions.ancho}, E={dimensions.espesor}")

        else:
            # Material desconocido - transcripción literal sin análisis
            logger.debug(f"Material desconocido - transcripción literal sin análisis dimensional")
            result.update({
                'largo': None,
                'ancho': None,
                'espesor': None,
                'dimension_confidence': 0.0
            })

        return result

    def convert_to_structured_table(self, extraction_result: AIExtractionResult, extract_dimensions: bool = True):
        """
        Convert AI extraction results to structured pandas DataFrame
        Compatible with existing reporting system

        Args:
            extraction_result: Results from AI extraction
            extract_dimensions: Whether to extract dimensions with AI (default: True)
        """
        import pandas as pd

        structured_data = []

        for material in extraction_result.materials:
            # Usar las dimensiones ya extraídas por el nuevo flujo
            largo = material.largo or 0.0
            ancho = material.ancho or 0.0
            espesor = material.espesor or 0.0

            structured_data.append({
                'ID': material.id,
                'Descripción': material.description,
                'Cantidad': int(material.quantity) if material.quantity is not None else 1,
                'Página': material.page_number,
                'Largo': largo,
                'Ancho': ancho,
                'Espesor': espesor,

                # Nueva información de clasificación
                'Tipo_Material': material.material_type or 'DESCONOCIDO',
                'Es_Material_CWS': 'Sí' if material.is_known_material else 'No',
                'Tipo_Medicion': material.measurement_type,
                'Confianza_Clasificacion': round(material.classification_confidence, 2),
                'Confianza_Dimensiones': round(material.dimension_confidence, 2)
            })

        # Aplicar validación a los resultados de extracción
        if structured_data:
            logger.info(f"Aplicando validación a {len(structured_data)} materiales extraídos")
            validation_summary = extraction_validator.validate_extraction_batch(structured_data)

            logger.info(f"Validación completada:")
            logger.info(f"  - Items válidos: {validation_summary['valid_items']}/{validation_summary['total_items']} ({validation_summary['validation_rate']:.1%})")
            logger.info(f"  - Correcciones aplicadas: {validation_summary['total_corrections']}")

            if validation_summary['critical_issues']:
                logger.warning(f"  - Problemas críticos detectados: {len(validation_summary['critical_issues'])}")
                for issue in validation_summary['critical_issues'][:3]:  # Mostrar solo los primeros 3
                    logger.warning(f"    * ID {issue['id']}: {issue['issue']}")

        return pd.DataFrame(structured_data)

    def _extract_dimensions_from_description(self, description: str) -> Dict[str, str]:
        """
        Extract dimensions from material description using pattern matching

        Args:
            description: Material description text

        Returns:
            Dictionary with Largo, Ancho, Espesor dimensions
        """
        import re

        dimensions = {'Largo': '', 'Ancho': '', 'Espesor': ''}

        try:
            desc_lower = description.lower()

            # Pattern 1: X x Y x Z format (espesor x ancho x largo)
            pattern1 = r'(\d+(?:/\d+)?(?:\.\d+)?)\s*["\']?\s*x\s*(\d+(?:/\d+)?(?:\.\d+)?)\s*["\']?\s*x\s*(\d+(?:/\d+)?(?:\.\d+)?)\s*["\']?'
            match1 = re.search(pattern1, desc_lower)
            if match1:
                dimensions['Espesor'] = self._convert_fraction_to_decimal(match1.group(1))
                dimensions['Ancho'] = self._convert_fraction_to_decimal(match1.group(2))
                dimensions['Largo'] = self._convert_fraction_to_decimal(match1.group(3))
                return dimensions

            # Pattern 2: X x Y format (espesor x ancho)
            pattern2 = r'(\d+(?:/\d+)?(?:\.\d+)?)\s*["\']?\s*x\s*(\d+(?:/\d+)?(?:\.\d+)?)\s*["\']?'
            match2 = re.search(pattern2, desc_lower)
            if match2:
                dimensions['Espesor'] = self._convert_fraction_to_decimal(match2.group(1))
                dimensions['Ancho'] = self._convert_fraction_to_decimal(match2.group(2))
                return dimensions

            # Pattern 3: PTR specific format (PTR 1-1/2")
            pattern3 = r'ptr\s+(\d+(?:-\d+/\d+)?)\s*["\']?'
            match3 = re.search(pattern3, desc_lower)
            if match3:
                size = self._convert_fraction_to_decimal(match3.group(1))
                dimensions['Espesor'] = size  # PTR thickness
                dimensions['Ancho'] = size    # PTR is square
                return dimensions

            # Pattern 4: Caliber/Gauge (CAL.16, calibre 14)
            pattern4 = r'cal\.?(?:ibre)?\s*(\d+)'
            match4 = re.search(pattern4, desc_lower)
            if match4:
                gauge = int(match4.group(1))
                # Convert gauge to thickness (approximate)
                gauge_to_thickness = {
                    10: "0.1345", 11: "0.1196", 12: "0.1046", 13: "0.0897", 14: "0.0747",
                    16: "0.0598", 18: "0.0478", 20: "0.0359", 22: "0.0299", 24: "0.0239"
                }
                if gauge in gauge_to_thickness:
                    dimensions['Espesor'] = gauge_to_thickness[gauge]
                return dimensions

            # Pattern 5: Standalone measurements (1151, 484 for lengths)
            pattern5 = r'\b(\d{3,4})\b'  # 3-4 digit numbers (likely lengths in mm)
            match5 = re.findall(pattern5, description)
            if match5:
                # Take the largest number as length
                lengths = [int(x) for x in match5]
                if lengths:
                    dimensions['Largo'] = str(max(lengths))
                return dimensions

        except Exception as e:
            logger.debug(f"Error extracting dimensions from '{description}': {e}")

        return dimensions

    def _convert_fraction_to_decimal(self, fraction_str: str) -> str:
        """
        Convert fraction string to decimal

        Args:
            fraction_str: String like "1/4", "1-1/2", "1.5"

        Returns:
            Decimal string
        """
        try:
            # Handle mixed fractions like 1-1/2
            if '-' in fraction_str and '/' in fraction_str:
                parts = fraction_str.split('-')
                whole = float(parts[0])
                frac_parts = parts[1].split('/')
                fraction = float(frac_parts[0]) / float(frac_parts[1])
                return str(whole + fraction)

            # Handle simple fractions like 1/4
            elif '/' in fraction_str:
                parts = fraction_str.split('/')
                return str(float(parts[0]) / float(parts[1]))

            # Handle decimals
            else:
                return str(float(fraction_str))

        except (ValueError, ZeroDivisionError):
            return fraction_str  # Return original if conversion fails

    def _get_api_key(self) -> str:
        """Get API key from environment variable"""
        import os

        # Get API key from environment variable
        api_key = os.getenv('DEEPSEEK_API_KEY')
        if api_key:
            logger.info("Using DeepSeek API key from environment variable")
            return api_key

        # No fallback - require environment variable for security
        error_msg = (
            "DEEPSEEK_API_KEY environment variable not set. "
            "Please create a .env file with your API key. "
            "See .env.example for template."
        )
        logger.error(error_msg)
        raise ValueError(error_msg)

    def _fix_encoding_issues(self, text: str) -> str:
        """
        Fix encoding issues and problematic characters in JSON strings

        Args:
            text: Raw text that may contain encoding issues

        Returns:
            Cleaned text safe for JSON parsing
        """
        import re

        try:
            # Dictionary of common encoding problems and their fixes
            encoding_fixes = {
                # Spanish characters that get corrupted
                "�": "ñ",  # Most common corruption of ñ
                "Ángulo": "Angulo",     # Remove accents to avoid JSON issues
                "ángulo": "angulo",
                "Lámina": "Lamina",
                "lámina": "lamina",
                "múltiple": "multiple",
                "diámetro": "diametro",
                "cálculo": "calculo",
                "diseño": "diseno",
                "fabricación": "fabricacion",
                "instalación": "instalacion",
                "configuración": "configuracion",

                # Mathematical symbols that cause JSON issues
                "±": "+/-",
                "°": " grados",
                "″": '"',  # Double prime to regular quote
                "′": "'",  # Prime to regular quote

                # Fix corrupted quotes in JSON
                """: '"',
                """: '"',
                "'": "'",
                "'": "'",
            }

            # Apply fixes
            fixed_text = text
            for bad_char, good_char in encoding_fixes.items():
                fixed_text = fixed_text.replace(bad_char, good_char)

            # Remove or replace any remaining problematic Unicode characters
            # Keep only printable ASCII and basic Latin characters
            fixed_text = re.sub(r'[^\x20-\x7E\xA0-\xFF]', '?', fixed_text)

            # Fix common JSON string termination issues
            # Look for unterminated strings and try to fix them
            fixed_text = self._fix_unterminated_strings(fixed_text)

            logger.debug(f"Encoding fixes applied. Original length: {len(text)}, Fixed length: {len(fixed_text)}")

            return fixed_text

        except Exception as e:
            logger.warning(f"Error fixing encoding issues: {e}")
            return text  # Return original if fixing fails

    def _fix_unterminated_strings(self, text: str) -> str:
        """
        Attempt to fix unterminated strings in JSON

        Args:
            text: JSON text that may have unterminated strings

        Returns:
            Fixed JSON text
        """
        import re

        try:
            # Find lines that look like they should end with quotes but don't
            # Pattern: "some text without closing quote,
            lines = text.split('\n')
            fixed_lines = []

            for line in lines:
                # If line starts with quote but doesn't end properly
                if '"description":' in line:
                    # Ensure description field is properly closed
                    if not line.rstrip().endswith('"') and not line.rstrip().endswith('",'):
                        # Add closing quote before any trailing comma or bracket
                        line = re.sub(r'([^"]),?\s*$', r'\1",', line)

                fixed_lines.append(line)

            return '\n'.join(fixed_lines)

        except Exception as e:
            logger.warning(f"Error fixing unterminated strings: {e}")
            return text

    def _safe_json_parse(self, text: str) -> dict:
        """
        Safely parse JSON with multiple fallback strategies

        Args:
            text: JSON text to parse

        Returns:
            Parsed dictionary or empty dict if all attempts fail
        """
        import json
        import re

        # Strategy 0: Clean up corrupted characters first
        cleaned_text = text.replace('?', '')  # Remove question marks that corrupt JSON

        # Strategy 1: Try direct parsing
        try:
            return json.loads(cleaned_text)
        except json.JSONDecodeError as e:
            logger.warning(f"Direct JSON parsing failed: {e}")
            # logger.warning(f"Raw API response (first 500 chars): {text[:500]}")

        # Strategy 2: Try to extract just the materials array
        try:
            # Look for the materials array specifically
            materials_match = re.search(r'"materials"\s*:\s*\[(.*?)\]', text, re.DOTALL)
            if materials_match:
                materials_content = materials_match.group(1)
                # Try to create a valid JSON structure
                reconstructed = f'{{"materials": [{materials_content}]}}'
                return json.loads(reconstructed)
        except Exception as e:
            logger.warning(f"Materials array extraction failed: {e}")

        # Strategy 3: Try to parse individual material objects
        try:
            # Extract individual material objects
            material_objects = re.findall(r'\{"id".*?"quantity":\s*\d+\}', text, re.DOTALL)
            if material_objects:
                # Create materials array from individual objects
                materials_array = ', '.join(material_objects)
                reconstructed = f'{{"materials": [{materials_array}]}}'
                return json.loads(reconstructed)
        except Exception as e:
            logger.warning(f"Individual object extraction failed: {e}")

        # Strategy 4: Try to fix common JSON issues
        try:
            # Remove common malformed characters and fix quotes
            cleaned_text = text.strip()
            if cleaned_text.startswith('```json'):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.endswith('```'):
                cleaned_text = cleaned_text[:-3]

            # Fix single quotes to double quotes
            cleaned_text = re.sub(r"(?<![\\])'([^']*?)(?<![\\])'", r'"\1"', cleaned_text)

            # Try parsing the cleaned text
            return json.loads(cleaned_text)
        except Exception as e:
            logger.warning(f"Cleaned JSON parsing failed: {e}")

        # Strategy 5: Extract materials even from broken JSON using regex
        try:
            # Find material objects using regex pattern matching
            material_pattern = r'\{"id"\s*:\s*"(\d+)"\s*,\s*"description"\s*:\s*"([^"]+)"\s*,\s*"quantity"\s*:\s*(\d+)\s*\}'
            matches = re.findall(material_pattern, cleaned_text)

            if matches:
                materials = []
                for match in matches:
                    material = {
                        "id": match[0],
                        "description": match[1],
                        "quantity": int(match[2])
                    }
                    materials.append(material)
                logger.info(f"Regex extraction found {len(materials)} materials")
                return {"materials": materials}
        except Exception as e:
            logger.warning(f"Regex extraction failed: {e}")

        # Strategy 6: Return partial results if available
        logger.error("All JSON parsing strategies failed. Returning empty result.")
        return {"materials": []}