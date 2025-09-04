# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an **Engineering Plans Analyzer** that uses AI to analyze industrial technical drawings in PDF format and extract organized material lists. It handles complex cases including gauge-based materials and different measurement types (linear, area, piece-based).

## Key Commands

### Setup and Installation
```bash
# Initial setup - installs dependencies and creates directories
python setup.py

# Quick start - launches Streamlit app
python run.py

# Manual Streamlit launch
streamlit run app.py
```

### Development and Testing
```bash
# Install dependencies manually
pip install -r requirements.txt

# Run specific tests
python -m pytest tests/test_material_parser.py -v
python -m pytest tests/test_gauge_system.py -v

# Run simple gauge system tests (bypasses import issues)
python test_gauge_final.py

# Debug parsing for specific materials  
python debug_real_parsing.py

# Run single test method
python -m pytest tests/test_material_parser.py::TestMaterialParser::test_parse_complete_material_entry -v
```

### Code Quality
```bash
# Format code (if black/isort available)
black src/
isort src/

# Type checking (if mypy available)
mypy src/
```

## Architecture Overview

This system follows a **pipeline architecture** with four main stages:

### 1. PDF Analysis (`src/analyzers/`)
- **PDFAnalyzer**: Loads PDFs and detects pages with material tables
- Uses PyMuPDF for PDF processing and table detection
- Returns `PageAnalysis` objects with confidence scoring

### 2. Material Parsing (`src/parsers/`)
- **MaterialParser**: Main orchestrator that coordinates all parsing
- **MaterialDatabase**: Knowledge base of material types and aliases
- **DimensionParser**: Extracts dimensions with gauge support
- **SpecializedParsers**: Type-specific parsing for PL, FB, HSS, RB materials with improved decimal handling
- **GaugeConverter** & **DimensionClassifier**: Handle advanced gauge and measurement classification

### 3. Aggregation (`src/aggregators/`)  
- **MaterialAggregator**: Groups similar materials intelligently
- **ReportGenerator**: Creates Excel, CSV, and JSON reports
- Handles different measurement types (linear vs area vs piece-based)

### 4. Web Interface (`app.py`)
- Streamlit-based UI with multi-tab interface
- Real-time processing with confidence controls
- **Page-by-Page Report**: Separated dimensions display (Largo, Ancho, Espesor columns)
- Export capabilities for multiple formats

## Critical Architecture Concepts

### Material Classification System
Materials are classified into measurement types:
- **Linear** (PTR, IPE, PIPE): Measured by length, aggregated by cross-section
- **Area** (PLATE, SHEET): Measured by area, aggregated by thickness  
- **Piece** (BOLT, FASTENER): Counted by quantity, aggregated by specifications

### Gauge System Integration
The system automatically converts material gauges to actual thickness:
- Supports steel, stainless steel, and aluminum gauge tables
- Handles patterns like "calibre 14", "C10", "16ga"
- Example: "PTR de 1.5"×1.5"×10.2" calibre 14" → 0.0747" thickness

### Parsing Pipeline Flow
1. **PDF** → PDFAnalyzer → **PageAnalysis**
2. **PageAnalysis** → MaterialParser → **ParsedMaterial**
3. **ParsedMaterial[]** → MaterialAggregator → **MaterialGroup[]**
4. **MaterialGroup[]** → ReportGenerator → **Excel/CSV/JSON**

### Data Structures
- `ParsedMaterial`: Single material entry with dimensions, confidence, measurement type
- `MaterialGroup`: Aggregated materials with totals (quantity, length, area, weight)
- `PageAnalysis`: Per-page analysis results with tables and metadata

## Testing Strategy

### Core Tests
- `tests/test_material_parser.py`: Material parsing, dimension extraction, normalization
- `tests/test_gauge_system.py`: Gauge conversion, measurement classification
- `test_gauge_final.py`: Simplified integration test without complex dependencies

### Test Utilities
The project has dependency issues with fuzzywuzzy, so:
- Use `test_gauge_final.py` for quick validation
- Material parser includes fallback logic when fuzzywuzzy unavailable
- Tests focus on core parsing logic rather than external dependencies

## Development Notes

### Key Files to Understand
- `src/parsers/material_parser.py`: Main parsing orchestrator
- `src/parsers/specialized_parsers.py`: Type-specific parsers with decimal handling fixes
- `src/utils/gauge_converter.py`: Gauge-to-thickness conversion logic
- `src/utils/dimension_classifier.py`: Linear vs area vs piece classification
- `src/aggregators/material_aggregator.py`: Smart grouping and aggregation
- `app.py`: Streamlit interface with page-by-page dimension separation

### Common Patterns
- All components use confidence scoring (0-1 range)
- Parsing results include original text and normalized forms for traceability
- Materials are grouped by "material_key" which excludes length for proper aggregation
- Extensive use of dataclasses for structured data

### Material Examples the System Handles
- Traditional: "Tubo cuadrado 2×2.5×0.25×15" → PTR with dimensions
- With Gauge: "PTR de 1.5"×1.5"×10.2" calibre 14" → PTR with gauge conversion
- Sheet Metal: "Placa C10 3.2"×4.5"" → SHEET with gauge and area calculation
- **Decimal Parsing Fixed**: "PL .250 X 9.20 X 16.88 LG." → HRS espesor=0.25, ancho=9.20, largo=16.88
- **Flat Bar**: "FB .50 X 1.00 X 6.00 LG." → FB espesor=0.5, ancho=1.0, largo=6.0
- **Round Bar**: ".50 DIA. x 2.50 LG." → RB espesor=0.5 (diameter), largo=2.5

### Extension Points
- Add new material types in `MaterialDatabase`
- Extend gauge tables in `GaugeConverter` 
- Add new dimension patterns in `DimensionParser`
- Modify aggregation logic in `MaterialAggregator`

## Dependencies

Critical dependencies:
- **PyMuPDF** (fitz): PDF processing and table extraction
- **pandas**: Data manipulation and table handling
- **streamlit**: Web interface
- **pytesseract**: OCR capabilities (requires Tesseract installation)

Optional but recommended:
- **fuzzywuzzy**: Better material similarity matching
- **camelot-py**: Advanced table extraction

## Recent Improvements (2025-09-04)

### ✅ Decimal Parsing Fix
Fixed critical issue where decimals starting with "." were parsed incorrectly:
- **Before**: ".250" → 250.0, ".50" → 50.0  
- **After**: ".250" → 0.25, ".50" → 0.5
- **Implementation**: Added `_parse_decimal()` method to `SpecializedParsers`

### ✅ Material Type Mapping
Fixed specialized parsers not being used due to material type mismatch:
- **Problem**: MaterialDatabase identified HRS/FB/RB, but SpecializedParsers expected PLATE/FLAT_BAR/ROUND_BAR
- **Solution**: Added mapping in SpecializedParsers constructor
- **Result**: Now uses high-confidence specialized parsing instead of generic fallback

### ✅ Page-by-Page Dimension Separation  
Enhanced web interface to display separated dimensions:
- **Feature**: Page report now shows individual Largo, Ancho, Espesor columns
- **Implementation**: Modified `display_page_breakdown()` in `app.py`
- **Benefit**: Enables direct calculation and summation of dimensions

### ✅ Round Bar Diameter Mapping
Improved round bar handling for calculations:
- **Feature**: Maps round bar diameter to thickness field
- **Example**: ".50 DIA. x 2.50 LG." shows espesor=0.5, largo=2.5
- **Benefit**: Consistent dimension handling across all material types

### 🔧 Debug Tools
Added debugging capabilities:
- **debug_real_parsing.py**: Tests actual MaterialParser flow with sample materials
- **Enhanced logging**: Better visibility into parsing decisions and failures