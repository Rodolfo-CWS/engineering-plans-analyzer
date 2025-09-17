# Guía de Uso - Engineering Plans Analyzer

## Inicio Rápido

### 1. Instalación

```bash
# Clonar o descargar el proyecto
cd engineering-plans-analyzer

# Instalar dependencias
python setup.py

# Ejecutar aplicación
python run.py
```

### 2. Usando la Interfaz Web

1. **Cargar PDF**: Sube tu archivo PDF de dibujos técnicos
2. **Configurar**: Ajusta el umbral de confianza (recomendado: 0.7)
3. **Analizar**: Haz clic en "Iniciar Análisis"
4. **Revisar**: Ve los resultados en las pestañas de Análisis y Resultados
5. **Exportar**: Genera reportes en Excel, CSV o JSON

## Formatos de Entrada Soportados

### PDFs Compatibles
- Dibujos técnicos industriales
- Planos arquitectónicos con listas de materiales
- Documentos con tablas estructuradas
- BOM (Bill of Materials)

### Tipos de Materiales Reconocidos

#### Perfiles Estructurales
- **PTR/HSS**: `Tubo cuadrado 2"x2.5"x0.25"x15"`
- **IPE**: `IPE 200`, `Viga I IPE160`
- **Angulares**: `Angular 3"x3"x1/4"`, `L75x75x6`
- **Canales**: `Canal 6"x3"x0.5"`

#### Placas y Láminas
- **Placas**: `Placa 1/4"x12"x24"`
- **Láminas**: `Lámina 16ga x 4' x 8'`

#### Tubería
- **Tubos**: `Tubo 2" SCH 40 x 20'`
- **Tubería**: `Pipe 1-1/2" x 10'`

#### Elementos de Fijación
- **Pernos**: `Perno 1/2" x 4"`
- **Tornillos**: `Tornillo M12 x 50`

## Funcionalidades Principales

### 1. Análisis Inteligente
- Detección automática de páginas con tablas
- Reconocimiento OCR avanzado
- Parsing semántico de descripciones

### 2. Normalización de Materiales
```
Input:  "Tubo cuadrado de 2"x2.5"x.25"x15""
Output: "PTR 2.000" × 2.500" × 0.250""
```

### 3. Agregación Automática
- Agrupa materiales por tipo y dimensiones base
- Suma longitudes automáticamente
- Calcula subtotales y totales
- Detecta duplicados con fuzzy matching

### 4. Sistema de Confianza
- **Alta (>80%)**: Parsing exitoso, dimensiones claras
- **Media (50-80%)**: Algunos datos inciertos
- **Baja (<50%)**: Requiere revisión manual

## Ejemplos de Uso

### Caso 1: PTR con Diferentes Longitudes
```
Página 3: "2 pcs Tubo cuadrado 2×2.5×0.25×15""
Página 7: "1 pc HSS 2"x2½"x¼"x20""
Página 12: "3 pcs PTR 2×2.5×0.25×10""

Resultado Agregado:
- PTR 2.000" × 2.500" × 0.250"
- Cantidad total: 6 piezas
- Longitud total: 65 pulgadas (5.42 pies)
```

### Caso 2: Materiales Mixtos
```
Input:
- "IPE 200"
- "Angular 3×3×1/4"
- "Placa 1/2×12×24"

Output:
- IPE 200: 1 pc
- ANGLE 3.000" × 3.000" × 0.250": 1 pc
- PLATE 0.500" × 12.000" × 24.000": 1 pc
```

## Reportes Generados

### Excel (.xlsx)
- **Hoja 1**: Resumen por material
- **Hoja 2**: Lista detallada
- **Hoja 3**: Desglose por páginas
- **Hoja 4**: Estimaciones de peso
- **Hoja 5**: Análisis de calidad

### CSV (.csv)
- Formato simple para importar
- Compatible con Excel y herramientas de análisis

### JSON (.json)
- Datos estructurados para APIs
- Incluye metadatos completos
- Ideal para integración con otros sistemas

## Solución de Problemas

### Problema: No se detectan tablas
**Solución**: 
- Verificar que el PDF contenga texto (no solo imágenes)
- Reducir umbral de confianza a 0.5
- Revisar en pestaña "Análisis" qué páginas se procesaron

### Problema: Materiales no reconocidos
**Solución**:
- Verificar que las descripciones incluyan dimensiones
- Usar formatos estándar: "2×3×1/4" en lugar de "2 por 3 por cuarto"
- Agregar palabras clave: "PTR", "tubo", "steel"

### Problema: Confianza baja
**Solución**:
- Verificar calidad del PDF (resolución, texto claro)
- Usar PDFs nativos en lugar de escaneados
- Revisar manualmente los resultados con confianza <50%

### Problema: Dimensiones incorrectas
**Solución**:
- Verificar formato: usar "×" o "x" para separar dimensiones
- Incluir unidades: 2" o 50mm
- Evitar abreviaciones poco comunes

## Configuración Avanzada

### Umbral de Confianza
- **0.9**: Solo resultados muy confiables (menos materiales)
- **0.7**: Balance óptimo (recomendado)
- **0.5**: Incluye más materiales (requiere más revisión)

### Debug Mode
- Actívalo para ver información técnica detallada
- Útil para diagnosticar problemas de parsing
- Muestra estadísticas de extracción por página

## Mejores Prácticas

### Preparación de PDFs
1. Usar PDFs nativos (no escaneados) cuando sea posible
2. Verificar que el texto sea seleccionable
3. Asegurar buena resolución en PDFs escaneados

### Descripción de Materiales
1. Usar formatos estándar: "Material Dim1×Dim2×Dim3×Longitud"
2. Incluir unidades explícitamente
3. Ser consistente en nomenclatura

### Revisión de Resultados
1. Verificar materiales con confianza baja
2. Revisar anomalías reportadas
3. Confirmar totales contra conteos manuales

## Limitaciones Conocidas

- PDFs muy complejos pueden requerir preprocesamiento
- OCR depende de la calidad del documento original  
- Algunos formatos de tabla no estándar pueden no detectarse
- Materiales con descripciones muy atípicas pueden fallar

## Soporte

Para reportar problemas o sugerir mejoras:
1. Revisa la documentación completa
2. Verifica los logs de debug
3. Proporciona ejemplos de PDFs problemáticos
4. Describe el comportamiento esperado vs. actual