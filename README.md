# Engineering Plans Analyzer

Analizador inteligente de dibujos técnicos industriales con IA para extraer y organizar listas de materiales.

## Características

- **Análisis página por página** de PDFs técnicos
- **Parsing semántico** de materiales (PTR, HSS, IPE, etc.)
- **Agregación inteligente** con detección de duplicados
- **Sistema de confianza** multi-nivel
- **Trazabilidad completa** de origen de datos

## Casos de Uso Resueltos

### Casos Básicos
- Normalización: "Tubo cuadrado 2x2.5x0.25" → "PTR 2"×2.5"×0.25""
- Agregación: Múltiples entradas del mismo material → Subtotales
- Variaciones: HSS = PTR = Tubo cuadrado
- Dimensiones: Parsing automático de medidas complejas

### Casos Avanzados con Calibres ⭐ NUEVO
- **PTR con calibre**: "PTR de 1.5"×1.5"×10.2" calibre 14" → PTR lineal
- **Placa con calibre**: "Placa C10 3.2"×4.5"" → SHEET por área
- **Conversión automática**: Calibre 14 = 0.0747", C10 = 0.1345"
- **Medidas inteligentes**: Lineal (pies) vs. Área (pies²) vs. Piezas

### Tipos de Medida Soportados
- 🔧 **Lineal**: PTR, IPE, PIPE, ANGLE (por longitud)
- 📐 **Área**: PLATE, SHEET (por área)
- 🔩 **Pieza**: BOLT, FASTENER (por cantidad)

## Estructura del Proyecto

```
engineering_plans_analyzer/
├── src/
│   ├── analyzers/          # Análisis de PDFs
│   ├── parsers/           # Parsing de materiales
│   ├── aggregators/       # Agregación de datos
│   └── utils/             # Utilidades
├── tests/                 # Tests unitarios
├── examples/             # PDFs de ejemplo
├── output/              # Reportes generados
└── docs/               # Documentación
```

## Instalación

```bash
pip install -r requirements.txt
```

## Uso Rápido

```bash
streamlit run app.py
```

## Desarrollo

Ver `docs/DEVELOPMENT.md` para guía de desarrollo.