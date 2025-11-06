# Reporte Técnico de Diagnóstico - Engineering Plans Analyzer

**Fecha:** 2025-10-22
**Archivo analizado:** 22-4779-FLOOR_CARPET-RACK_COMPLETE_2D_(1).pdf
**Resultado:** Tabla completa de analisis.csv

---

## RESUMEN EJECUTIVO

Se identificaron **7 errores críticos** en el sistema de extracción de dimensiones que producen resultados incorrectos en placas, tubos estructurales, barras redondas y otros materiales. Los errores están localizados principalmente en:

- `src/extractors/dimension_extractor.py` (método `_assign_dimensions`, líneas 310-442)
- Patrones de dimensiones insuficientes para capturar todos los valores

**Impacto:** Los reportes generados son **NO CONFIABLES** para estimación de costos o órdenes de compra.

---

## ERRORES IDENTIFICADOS Y SOLUCIONES

### ERROR #1: PLACAS (PL) - Dimensiones Intercambiadas

#### 📍 Ubicación del Código
`src/extractors/dimension_extractor.py:422-431`

```python
# CÓDIGO ACTUAL (INCORRECTO)
elif result.dimension_type == DimensionType.AREA:
    if len(dimensions) >= 2:
        result.ancho = min(dimensions[0], dimensions[1])  # Lado menor
        if not result.largo:
            result.largo = max(dimensions[0], dimensions[1])  # Lado mayor
```

#### ❌ Problema
Para placas con formato **"PL espesor X ancho X largo"** como:
- `PL .18 X 59.31 X 8.50` → dimensions = [0.18, 59.31, 8.50]

El código hace:
- `ancho = min(0.18, 59.31) = 0.18` ✗ (esto es el espesor)
- `largo = max(0.18, 59.31) = 59.31` ✗ (esto debería ser ancho)
- El tercer valor (8.50 = largo real) **se pierde completamente**

**Resultado en CSV:**
- Largo=59.31, Ancho=0.18, Espesor=0

**Esperado:**
- Largo=8.50, Ancho=59.31, Espesor=0.18

#### ✅ Solución Propuesta

```python
# SOLUCIÓN PARA PLACAS CON 3 DIMENSIONES
elif result.dimension_type == DimensionType.AREA:
    if len(dimensions) >= 3:
        # Formato PL: espesor X ancho X largo
        result.espesor = dimensions[0]  # Primera dimensión
        result.ancho = dimensions[1]    # Segunda dimensión
        result.largo = dimensions[2]    # Tercera dimensión
        logger.debug(f"PLACA 3D: E={dimensions[0]}\", A={dimensions[1]}\", L={dimensions[2]}\"")

    elif len(dimensions) >= 2:
        # Formato con solo ancho x largo (espesor ya extraído por calibre)
        result.ancho = min(dimensions[0], dimensions[1])
        if not result.largo:
            result.largo = max(dimensions[0], dimensions[1])
```

---

### ERROR #2: HSS (Tubos Estructurales) - Longitud Perdida

#### 📍 Ubicación del Código
`src/extractors/dimension_extractor.py:348-366`

#### ❌ Problema
Para tubos con formato **"HSS ancho X alto X gauge(espesor) X LONGITUD"** como:
- `HSS 2.00 X 2.00 X 11GA (.120) X 84.75`

El extractor de dimensiones solo captura: `dimensions = [2.0, 2.0]`

La **longitud real (84.75)** no se captura porque los patrones de dimensiones actuales no están diseñados para capturar 4+ valores con gauge intermedio.

**Resultado en CSV:**
- Largo=2, Ancho=2, Espesor=0

**Esperado:**
- Largo=84.75, Ancho=2.0, Alto=2.0, Espesor=0.120 (del gauge)

#### ✅ Solución Propuesta 1: Nuevo Patrón de Dimensiones

Agregar en `_dimension_patterns` (línea 138):

```python
# NUEVO PATRÓN para HSS con 4 dimensiones y gauge
r'hss\s+([\d\.]+)\s*[xX]\s*([\d\.]+)\s*[xX]\s*\d+GA\s*\([^\)]+\)\s*[xX]\s*([\d\.]+)',
```

#### ✅ Solución Propuesta 2: Lógica Mejorada para PTR/HSS

Modificar en `_assign_dimensions`:

```python
# CÓDIGO MEJORADO PARA HSS
if 'HSS' in material_upper or 'PTR' in material_upper:
    # Primero buscar el gauge/espesor en la descripción original
    gauge_match = re.search(r'(\d+)GA\s*\(([^\)]+)\)', result.original_text, re.IGNORECASE)
    if gauge_match:
        result.espesor = float(gauge_match.group(2))  # Extraer valor entre paréntesis

    if len(dimensions) == 3:
        # Formato: ancho x alto x longitud (gauge ya extraído)
        result.ancho = dimensions[0]
        result.largo = dimensions[2]  # Tercer valor es longitud
        logger.debug(f"HSS con gauge: {dimensions[0]}\" x {dimensions[1]}\" x {dimensions[2]}\"")

    elif len(dimensions) == 2:
        result.ancho = dimensions[0]
        if not result.largo:
            result.largo = dimensions[0]  # Cuadrado sin longitud especificada
```

---

### ERROR #3: ROUND BAR - Sin Dimensiones

#### 📍 Ubicación del Código
`src/extractors/dimension_extractor.py:318-324` y patrones línea 168-169

#### ❌ Problema
Para barras redondas con formato **".50 DIA. x 2.50 LG."**:

**Problema 1:** El patrón existente no captura decimales con punto inicial:
```python
# PATRÓN ACTUAL (línea 168)
r'([\d\.\/\-]+)\s*dia\.?\s*x\s*([\d\.\/\-]+)'
```

Este patrón requiere `\d` al inicio, pero `.50` empieza con punto.

**Problema 2:** Incluso si se captura, el método `_parse_measurement` (línea 573) ya maneja decimales con punto inicial correctamente, pero el patrón regex falla antes.

**Resultado en CSV:**
- Largo=0, Ancho=0, Espesor=0

**Esperado:**
- Espesor=0.5 (diámetro), Largo=2.5

#### ✅ Solución Propuesta

Modificar patrones de dimensiones (línea 168-169):

```python
# MEJORADO: Soporta decimales con punto inicial
r'(\.?\d+(?:\.\d+)?)\s*dia\.?\s*x\s*(\.?\d+(?:\.\d+)?)',  # .50 DIA. x 2.50
r'[øØ]\s*(\.?\d+(?:\.\d+)?)\s*x\s*(\.?\d+(?:\.\d+)?)',   # Ø.50 x 2.50
```

Agregar nuevo patrón específico para formato "DIA. x LG.":

```python
r'(\.?\d+(?:\.\d+)?)\s*dia\.?\s*x\s*(\.?\d+(?:\.\d+)?)\s*lg\.?',  # .50 DIA. x 2.50 LG.
```

---

### ERROR #4: FLAT BAR (FB) - Espesor Perdido

#### 📍 Ubicación del Código
`src/extractors/dimension_extractor.py:369-373`

#### ❌ Problema
Para soleras con formato **"FB espesor X ancho X largo"** como:
- `FB .50 X 1.00 X 6.00 LG.`

El código extrae:
```python
result.espesor = dimensions[0]  # .50 ✓
result.ancho = dimensions[1]    # 1.00 ✓
# Largo (6.00) no se asigna
```

**Problema:** El largo no se asigna en la lógica de SOLERA.

**Resultado en CSV:**
- Largo=6, Ancho=1, Espesor=0

**Esperado:**
- Largo=6.0, Ancho=1.0, Espesor=0.5

#### ✅ Solución Propuesta

Modificar líneas 369-373:

```python
# SOLERA: espesor X ancho X largo
if 'SOLERA' in material_upper or 'FB' in material_upper or 'FLAT BAR' in material_upper:
    if len(dimensions) >= 3:
        result.espesor = dimensions[0]  # Primera dimensión = espesor
        result.ancho = dimensions[1]    # Segunda dimensión = ancho
        result.largo = dimensions[2]    # Tercera dimensión = largo
        logger.debug(f"SOLERA 3D: E={dimensions[0]}\", A={dimensions[1]}\", L={dimensions[2]}\"")

    elif len(dimensions) == 2:
        result.espesor = dimensions[0]
        result.ancho = dimensions[1]
        logger.debug(f"SOLERA 2D: E={dimensions[0]}\", A={dimensions[1]}\"")

    return result
```

---

### ERROR #5: TUBO con SCH (Schedule) - Confusión con Espesor

#### 📍 Ubicación del Código
`src/extractors/dimension_extractor.py:67-78` y método `_extract_thickness`

#### ❌ Problema
Para tubos con formato **"TUB .50 DIA. SCH 80 X 2.00 LG."**:

El schedule (80) se está confundiendo con el espesor real.

**Resultado en CSV:**
- Largo=2, Ancho=0, Espesor=80

**Esperado:**
- Diámetro=0.5, Largo=2.0, Schedule=80, Espesor=0.179" (de tabla de schedules)

#### ✅ Solución Propuesta

Agregar lógica especial para tubos con schedule en `_extract_thickness`:

```python
# Al final de _extract_thickness (después de línea 288)

# Manejar cédulas/schedules de tubos
schedule_patterns = [
    r'sch\.?\s*(\d+)',
    r'schedule\s+(\d+)',
    r'c[eé]dula\s+(\d+)',
    r'ced\.?\s*(\d+)'
]

for pattern in schedule_patterns:
    match = re.search(pattern, description, re.IGNORECASE)
    if match:
        schedule_num = int(match.group(1))
        if schedule_num in self.schedule_table:
            # Guardar schedule como metadata, no como espesor
            result.schedule_number = schedule_num
            result.thickness_specification = match.group(0)
            logger.debug(f"Schedule {schedule_num} detectado, espesor de tabla: {self.schedule_table[schedule_num]}\"")
            # El espesor real se toma de la tabla
            return self.schedule_table[schedule_num], "schedule"
```

---

### ERROR #6: Gauge No Convertido en HSS

#### 📍 Ubicación del Código
`src/extractors/dimension_extractor.py:255-288`

#### ❌ Problema
El gauge en HSS está entre paréntesis: `11GA (.120)`

El extractor actual busca patrones como `cal.14` pero no `11GA (.120)`.

**Resultado:** Espesor siempre en 0 para HSS.

#### ✅ Solución Propuesta

Agregar nuevo patrón en `thickness_patterns` (línea 106):

```python
# Gauge con valor entre paréntesis (HSS format)
r'(\d+)GA\s*\(([^\)]+)\)',  # 11GA (.120)
r'gauge\s+(\d+)\s*\(([^\)]+)\)',
```

Modificar `_extract_thickness` para manejar este patrón:

```python
# En _extract_thickness, después de línea 273
elif 'GA' in pattern.upper() and '(' in description:
    # Formato HSS: 11GA (.120)
    hss_match = re.search(r'(\d+)GA\s*\(([^\)]+)\)', description, re.IGNORECASE)
    if hss_match:
        thickness_value = self._parse_measurement(hss_match.group(2))
        if thickness_value:
            logger.debug(f"Gauge HSS: {hss_match.group(1)}GA = {thickness_value}\"")
            return thickness_value, "gauge"
```

---

### ERROR #7: Ensambles Detectados como Materiales

#### 📍 Ubicación del Código
`src/classifiers/material_classifier.py` y `src/ai_extractors/deepseek_extractor.py`

#### ❌ Problema
Items como:
- `22-4779-FLOOR CARPET-A BASE`
- `22-4779-FLOOR CARPET-C SUB ASSY C`
- `22-4779-FLOOR CARPET-F SUB ASSY F`

Se clasifican como "DESCONOCIDO" cuando deberían filtrarse completamente o marcarse como "ASSEMBLY".

**Resultado en CSV:**
- Tipo_Material=DESCONOCIDO, Todas dimensiones=0

**Esperado:**
- Filtrados del análisis o marcados como Tipo_Material=ENSAMBLE

#### ✅ Solución Propuesta

**Opción 1:** Filtrar en el prompt de AI (más fácil)

En `deepseek_extractor.py`, línea 506-543, agregar instrucción:

```python
3. IGNORE assembly/sub-assembly items:
   - Skip lines containing: BASE, SUB ASSY, ASSEMBLY, ASSY, COMPLETE
   - These are assembly references, not individual materials
```

**Opción 2:** Filtrar después de extracción

En `deepseek_extractor.py`, línea 656-707, agregar:

```python
# Filtrar ensambles
assembly_keywords = ['base', 'sub assy', 'assembly', 'assy', 'complete', 'rack']
if any(keyword in description.lower() for keyword in assembly_keywords):
    logger.debug(f"Ensamble filtrado: {description}")
    continue
```

---

## PRIORIZACIÓN DE CORRECCIONES

| Prioridad | Error | Impacto | Dificultad |
|-----------|-------|---------|------------|
| 🔴 **ALTA** | #1 PLACAS | Crítico - afecta cálculos de área y materiales | Media |
| 🔴 **ALTA** | #2 HSS Longitud | Crítico - pérdida de longitud real | Media |
| 🟡 **MEDIA** | #3 Round Bar | Alto - sin dimensiones | Baja |
| 🟡 **MEDIA** | #4 Flat Bar | Alto - espesor perdido | Baja |
| 🟡 **MEDIA** | #6 Gauge HSS | Alto - espesor incorrecto | Media |
| 🟢 **BAJA** | #5 Schedule | Medio - confusión conceptual | Media |
| 🟢 **BAJA** | #7 Ensambles | Bajo - ruido en reporte | Baja |

---

## PLAN DE ACCIÓN RECOMENDADO

### Fase 1: Correcciones Críticas (1-2 horas)
1. ✅ Corregir ERROR #1 (PLACAS)
2. ✅ Corregir ERROR #2 (HSS Longitud)
3. ✅ Corregir ERROR #3 (Round Bar)

### Fase 2: Correcciones Complementarias (1 hora)
4. ✅ Corregir ERROR #4 (Flat Bar)
5. ✅ Corregir ERROR #6 (Gauge HSS)

### Fase 3: Mejoras de Calidad (30 min)
6. ✅ Corregir ERROR #5 (Schedule)
7. ✅ Corregir ERROR #7 (Ensambles)

### Fase 4: Validación (1 hora)
8. Re-procesar PDF de prueba
9. Comparar con resultados esperados
10. Validar correcciones

**Tiempo Estimado Total:** 3.5 - 4.5 horas

---

## ARCHIVOS A MODIFICAR

```
src/extractors/dimension_extractor.py    [PRINCIPAL - Mayoría de errores]
  - Método _assign_dimensions() (líneas 310-442)
  - Atributo dimension_patterns (líneas 138-185)
  - Método _extract_thickness() (líneas 255-288)

src/ai_extractors/deepseek_extractor.py  [FILTRADO]
  - Método _create_extraction_prompt() (líneas 503-545)
  - Método _parse_ai_response() (líneas 609-717)
```

---

## CASOS DE PRUEBA RECOMENDADOS

Después de aplicar las correcciones, probar con estos materiales del PDF actual:

```python
test_cases = [
    # Placas con 3 dimensiones
    ("PL .18 X 59.31 X 8.50 - H.R.S.", {"L": 8.50, "A": 59.31, "E": 0.18}),
    ("PL .250 X 9.20 X 16.88 LG. - H.R.S.", {"L": 16.88, "A": 9.20, "E": 0.25}),

    # HSS con longitud
    ("HSS 2.00 X 2.00 X 11GA (.120) X 84.75 -STL. TUBING", {"L": 84.75, "A": 2.0, "E": 0.120}),
    ("HSS 1.50 X 1.50 X 11GA (.120) X 3.00 -STL. TUBING", {"L": 3.0, "A": 1.5, "E": 0.120}),

    # Round Bar
    (".50 DIA. x 2.50 LG. - ROUND BAR", {"L": 2.5, "E": 0.5}),

    # Flat Bar
    ("FB .50 X 1.00 X 6.00 LG. - FLAT BAR", {"L": 6.0, "A": 1.0, "E": 0.5}),

    # Tubo con Schedule
    ("TUB .50 DIA. SCH 80 X 2.00 LG. - BLACK PIPE SEAMLESS", {"L": 2.0, "E": 0.5, "Sch": 80}),
]
```

---

## CONCLUSIÓN

Los 7 errores identificados son **sistemáticos y reproducibles**. Las soluciones propuestas son **quirúrgicas y específicas**, modificando solo las secciones problemáticas sin afectar la lógica general del sistema.

**Recomendación:** Implementar las correcciones de Fase 1 y Fase 2 inmediatamente para restaurar la confiabilidad del sistema para casos de uso de producción.

---

**Analista:** Claude Code
**Revisión:** Pendiente
