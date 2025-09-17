"""
DeepSeek AI Extractor - AI-powered material extraction using DeepSeek API
"""
import json
import logging
import requests
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import fitz  # PyMuPDF

from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AIExtractedMaterial:
    """Single material extracted by AI"""
    id: str
    description: str
    quantity: Optional[float] = None
    page_number: int = 1
    confidence: float = 1.0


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
                    
                    # Extract materials from this page with AI
                    page_materials, page_cost = self._extract_materials_from_page(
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
    
    def _create_extraction_prompt(self, page_text: str, page_number: int) -> str:
        """Create optimized prompt for material extraction with enhanced dimension detection"""

        prompt = f"""Analiza esta página de dibujo técnico de ingeniería y extrae ÚNICAMENTE los materiales de las tablas de lista de materiales.

PÁGINA {page_number}:
{page_text}

INSTRUCCIONES CRÍTICAS:
1. BUSCA OBLIGATORIAMENTE ESTAS ESTRUCTURAS DE TABLA:
   - Columnas: "ITEM#" o "ID" + "CANT." + "Descripción" + "Material"
   - Columnas: Números secuenciales (1, 2, 3, 4...) + cantidad + descripción de material
   - Formatos: "01", "02", "E1", "E2", "Pos.", etc. como identificadores

2. EXTRACCIÓN OBLIGATORIA:
   - Si ves "ITEM#", "CANT.", "Descripción" = EXTRAE TODA LA TABLA
   - Si ves números como 1, 2, 3, 4... seguidos de cantidad y descripción = EXTRAE TODO
   - Si ves "PTR Cuad.", "Angulo", "Solera", "Placa" = SON MATERIALES VÁLIDOS

3. MATERIALES TÍPICOS OBLIGATORIOS:
   - PTR Cuad. Cal. 11 x 2" (EXTRAER SIEMPRE)
   - PRT Rect. Cal. 11 x 2" x 1" (EXTRAER SIEMPRE)
   - PTR Cuad. Cal. 14 x 2-1/4" (EXTRAER SIEMPRE)
   - Angulo Cal. 3/16" x 2" (EXTRAER SIEMPRE)
   - Solera Cal. 1/2" x 2" (EXTRAER SIEMPRE)
   - Cartabon Cal. 1/4" (EXTRAER SIEMPRE)
   - Tapa (Lamina) Cal. 11 (EXTRAER SIEMPRE)
   - Placa Cal. 1/4" (EXTRAER SIEMPRE)

4. PATRONES DE IDENTIFICACIÓN:
   - "ITEM# CANT. Descripción Material" = TABLA VÁLIDA
   - Números 1, 2, 3, 4, 5... con cantidades = TABLA VÁLIDA
   - Texto "PTR", "Angulo", "Solera", "Placa", "Lamina" = MATERIALES VÁLIDOS

5. REGLAS DE CONSISTENCIA:
   - SIEMPRE extrae materiales si encuentras estructura de tabla
   - NO ignores tablas que contengan materiales estructurales
   - INCLUYE dimensiones completas en la descripción
   - NUNCA devuelvas array vacío si hay tabla de materiales visible

FORMATO DE SALIDA (JSON válido):
{{
  "materials": [
    {{"id": "1", "description": "PTR Cuad. Cal. 11 x 2\"", "quantity": 2}},
    {{"id": "2", "description": "PTR Cuad. Cal. 11 x 2\"", "quantity": 2}},
    {{"id": "3", "description": "PTR Cuad. Cal. 11 x 2\"", "quantity": 1}}
  ]
}}

VERIFICACIÓN FINAL:
- Si el texto contiene "PTR", "Angulo", "Solera", "Placa" → DEBES extraer materiales
- Si ves estructura de tabla con números y cantidades → DEBES extraer materiales
- NUNCA devuelvas array vacío si hay tabla de materiales presente
- Temperatura = 0.0 para consistencia máxima

Responde SOLO con el JSON, sin explicaciones adicionales."""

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
            
            logger.debug(f"Cleaned response: {clean_text}")
            
            # Parse JSON
            data = json.loads(clean_text)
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
                
                # Parse quantity
                quantity = None
                qty_raw = item.get("quantity")
                if qty_raw is not None:
                    try:
                        quantity = float(qty_raw)
                    except (ValueError, TypeError):
                        logger.debug(f"Could not parse quantity '{qty_raw}' for material {material_id}")
                        pass
                
                material = AIExtractedMaterial(
                    id=material_id,
                    description=description,
                    quantity=quantity,
                    page_number=page_number,
                    confidence=0.9  # High confidence for AI extraction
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
            # Extract dimensions using AI if requested
            dimensions = {'Largo': 0.0, 'Ancho': 0.0, 'Espesor': 0.0}
            if extract_dimensions and material.description:
                raw_dimensions = self._extract_dimensions_from_description(material.description)
                # Convert string dimensions to float, default to 0.0 if empty or invalid
                for key in ['Largo', 'Ancho', 'Espesor']:
                    try:
                        value = raw_dimensions.get(key, '')
                        if value and str(value).strip():
                            dimensions[key] = float(value)
                        else:
                            dimensions[key] = 0.0
                    except (ValueError, TypeError):
                        dimensions[key] = 0.0

            structured_data.append({
                'ID': material.id,
                'Descripción': material.description,
                'Cantidad': int(material.quantity) if material.quantity is not None else 1,
                'Página': material.page_number,
                'Largo': dimensions['Largo'],
                'Ancho': dimensions['Ancho'],
                'Espesor': dimensions['Espesor']
            })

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
        """Get API key from environment variable or fallback"""
        import os

        # Try environment variable first
        api_key = os.getenv('DEEPSEEK_API_KEY')
        if api_key:
            logger.info("Using DeepSeek API key from environment variable")
            return api_key

        # Fallback to hardcoded key (for backwards compatibility)
        # NOTE: In production, always use environment variables
        logger.warning("Using fallback hardcoded API key - consider setting DEEPSEEK_API_KEY environment variable")
        return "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"