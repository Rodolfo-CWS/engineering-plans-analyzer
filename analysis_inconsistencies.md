# Análisis de Inconsistencias - Floor Carpet Rack PDF

## Fecha: 2025-10-22

---

## PROBLEMA 1: Dimensiones de PLACAS (PL) Intercambiadas

### Formato en PDF: `PL espesor X ancho X largo`

| ID | PDF Original | CSV Resultado | ❌ Problema |
|---|---|---|---|
| A01 | PL .250 X 9.20 X 16.88 LG. | Largo=9.2, Ancho=0.25, Espesor=0 | **Largo y Ancho intercambiados. Espesor perdido** |
| A16 | PL .18 X 59.31 X 8.50 | Largo=59.31, Ancho=0.18, Espesor=0 | **Espesor y Largo intercambiados. Ancho perdido** |
| A17 | PL .18 X 85.00 X 30.00 | Largo=85, Ancho=0.18, Espesor=0 | **Igual que A16** |
| A28 | PL .18 X 59.44 X 10.25 | Largo=59.44, Ancho=0.18, Espesor=0 | **Igual que A16** |
| A32 | PL .18 X 84.25 X 5.44 | Largo=84.25, Ancho=0.18, Espesor=0 | **Igual que A16** |
| A14 | PL .19 X 2.38 X 2.38 LG. | Largo=2.38, Ancho=0.19, Espesor=0 | **Igual que A16** |
| A21 | PL .25 X 9.81 X 2.13 | Largo=9.81, Ancho=0.25, Espesor=0 | **Igual que A01** |
| A23 | PL .06 X 1.00 X 5.75 | Largo=1, Ancho=0.06, Espesor=0 | **Igual que A16** |

**CORRECCIÓN NECESARIA**: El parser está leyendo `PL A X B X C` como:
- ❌ Actual: Largo=B, Ancho=A, Espesor=0
- ✅ Correcto: Espesor=A, Ancho=B, Largo=C

---

## PROBLEMA 2: ROUND BAR Sin Dimensiones

| ID | PDF Original | CSV Resultado | ❌ Problema |
|---|---|---|---|
| B01 | .50 DIA. x 2.50 LG. | Largo=0, Ancho=0, Espesor=0 | **Todas las dimensiones en 0** |

**CORRECCIÓN NECESARIA**:
- ✅ Correcto: Espesor=0.5 (diámetro), Largo=2.5

---

## PROBLEMA 3: HSS (Tubos Cuadrados) - Longitud Perdida

### Formato en PDF: `HSS ancho X alto X gauge(espesor) X LONGITUD`

| ID | PDF Original | CSV Resultado | ❌ Problema |
|---|---|---|---|
| A02 | HSS 2.00 X 2.00 X 11GA (.120) X 84.75 | Largo=2, Ancho=2, Espesor=0 | **Largo real (84.75) perdido. Gauge no convertido** |
| A03 | HSS 2.00 X 2.00 X 11GA (.120) X 59.31 | Largo=2, Ancho=2, Espesor=0 | **Largo real (59.31) perdido** |
| A06 | HSS 2.00 X 2.00 X 11GA (.120) X 28.97 | Largo=2, Ancho=2, Espesor=0 | **Largo real (28.97) perdido** |
| A07 | HSS 2.00 X 2.00 X 11GA (.120) X 84.75 | Largo=2, Ancho=2, Espesor=0 | **Largo real (84.75) perdido** |
| A09 | HSS 1.50 X 1.50 X 11GA (.120) X 3.00 | Largo=1.5, Ancho=1.5, Espesor=0 | **Largo real (3.00) perdido** |
| A19 | HSS 1.50 X 1.50 X 11GA (.125) X 59.31 | Largo=1.5, Ancho=1.5, Espesor=0 | **Largo real (59.31) perdido** |
| A20 | HSS 2.00 X 2.00 X 9GA (.153) X 20.38 | Largo=2, Ancho=2, Espesor=0 | **Largo real (20.38) perdido** |
| A22 | HSS 2.00 X 2.00 X 11GA (.125) X 84.25 | Largo=2, Ancho=2, Espesor=0 | **Largo real (84.25) perdido** |
| B02 | HSS 2.50 X 2.50 X 9GA (.153) X 1.00 | Largo=2.5, Ancho=2.5, Espesor=0 | **Largo real (1.00) perdido** |

**CORRECCIÓN NECESARIA**: El parser está leyendo `HSS A X B X gauge(espesor) X LONGITUD` como:
- ❌ Actual: Largo=A, Ancho=B, Espesor=0
- ✅ Correcto: Ancho=A, Alto=B, Espesor=valor_gauge, Largo=LONGITUD

**Nota**: El gauge ya viene convertido en el PDF entre paréntesis, ej: `11GA (.120)` = 0.120"

---

## PROBLEMA 4: FLAT BAR (FB) - Formato Confuso

| ID | PDF Original | CSV Resultado | ❌ Problema |
|---|---|---|---|
| A30 | FB .50 X 1.00 X 6.00 LG. | Largo=6, Ancho=1, Espesor=0 | **Espesor (.50) perdido** |
| A05 | FB .25 X 2.00 X 62.89 | Largo=62.89, Ancho=2, Espesor=0 | **Espesor (.25) perdido** |
| A15 | FB .25 X 2.00 X 87.33 | Largo=87.33, Ancho=2, Espesor=0 | **Espesor (.25) perdido** |

**CORRECCIÓN NECESARIA**: Formato `FB espesor X ancho X largo`
- ✅ Correcto: Espesor=primer valor, Ancho=segundo valor, Largo=tercer valor

---

## PROBLEMA 5: TUBO (TUB) con SCH (Schedule)

| ID | PDF Original | CSV Resultado | ❌ Problema |
|---|---|---|---|
| B05 | TUB .50 DIA. SCH 80 X 2.00 LG. | Largo=2, Ancho=0, Espesor=80 | **Espesor confundido con Schedule. Diámetro perdido** |

**CORRECCIÓN NECESARIA**:
- ✅ Correcto: Diámetro=0.5, Largo=2.0, Schedule=80 (info adicional, no espesor)

---

## PROBLEMA 6: Ensambles Sin Detectar

| ID | PDF Original | CSV Resultado | ❌ Problema |
|---|---|---|---|
| A | BASE assembly | Tipo=DESCONOCIDO, Todo en 0 | **No es material, es ensamble** |
| C | SUB ASSY C | Tipo=DESCONOCIDO, Todo en 0 | **No es material, es ensamble** |
| F | SUB ASSY F | Tipo=DESCONOCIDO, Todo en 0 | **No es material, es ensamble** |

**CORRECCIÓN NECESARIA**: Estos deben ser filtrados o marcados como "ASSEMBLY" en lugar de material.

---

## PROBLEMA 7: Items Especiales (Componentes Comprados)

| ID | PDF Original | CSV Resultado | Observación |
|---|---|---|---|
| A04 | LIVONIA # 1738-B 2 X 2 STAMP STACKING CAP | Tipo=DESCONOCIDO | ✅ Correcto marcar como desconocido (componente comprado) |

---

## RESUMEN DE ERRORES CRÍTICOS

1. ✅ **Parser de PLACAS**: Dimensiones completamente desordenadas
2. ✅ **Parser de HSS**: Pierde la longitud real del tubo
3. ✅ **Parser de ROUND BAR**: No extrae ninguna dimensión
4. ✅ **Parser de FLAT BAR**: Pierde el espesor
5. ✅ **Gauge Conversion**: No convierte gauges a espesor real
6. ✅ **Schedule vs Espesor**: Confunde SCH con espesor

---

## IMPACTO EN CÁLCULOS

❌ **CRÍTICO**: Estos errores hacen que:
- Cálculos de área sean completamente incorrectos
- Cálculos de longitud total sean incorrectos
- Imposible estimar materiales o costos correctamente
- Los reportes generados NO SON CONFIABLES

---

## ARCHIVOS AFECTADOS (Hipótesis)

Basado en la arquitectura del proyecto:
- `src/parsers/specialized_parsers.py` - Parsers específicos por tipo
- `src/parsers/dimension_parser.py` - Lógica de extracción de dimensiones
- `src/ai_extractors/deepseek_extractor.py` - Si usa AI para extracción
