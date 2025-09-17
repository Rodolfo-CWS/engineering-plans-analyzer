# Sistema de Calibres y Medidas - Engineering Plans Analyzer

## Nuevas Funcionalidades Agregadas

El sistema ahora maneja casos de uso avanzados con **calibres de metal** y **diferentes tipos de medida**:

### 1. Sistema de Calibres (Gauge)

#### Conversión Automática de Calibres
- **Calibre 10 (C10)**: 0.1345 pulgadas
- **Calibre 14**: 0.0747 pulgadas  
- **Calibre 16**: 0.0598 pulgadas
- Compatible con steel, stainless steel, y aluminum

#### Patrones Soportados
```
✅ "calibre 14"      → Gauge 14
✅ "C10"             → Gauge 10  
✅ "gauge 16"        → Gauge 16
✅ "14ga"            → Gauge 14
✅ "cal 10"          → Gauge 10
```

### 2. Casos de Uso Resueltos

#### Ejemplo 1: PTR con Calibre (Medida Lineal)
```
Input:  "PTR de 1.5"×1.5"×10.2" calibre 14"
Output: 
- Material: PTR 1.500" × 1.500" × 0.0747" (calibre 14)
- Longitud: 10.2 pulgadas
- Tipo de medida: Lineal
- Agregación: Por longitud total
```

#### Ejemplo 2: Placa con Calibre (Medida por Área)
```
Input:  "Placa C10 3.2"×4.5""
Output:
- Material: SHEET 0.1345" (calibre 10) × 3.2" × 4.5"
- Área: 14.4 pulgadas cuadradas (0.100 pies²)
- Tipo de medida: Área
- Agregación: Por área total
```

### 3. Clasificación de Medidas

#### Materiales Lineales (por longitud)
- **PTR/HSS**: Se miden en pies lineales
- **IPE**: Se miden en pies lineales  
- **PIPE**: Se miden en pies lineales
- **ANGLE**: Se miden en pies lineales

**Agregación**: Las longitudes se suman por material base
```
PTR 2×2×0.25 → Longitud 1: 15" + Longitud 2: 20" = 35" total
```

#### Materiales por Área (por área)
- **PLATE**: Se miden en pies cuadrados
- **SHEET**: Se miden en pies cuadrados

**Agregación**: Las áreas se suman por espesor
```
Placa C10 → Área 1: 0.1 ft² + Área 2: 0.15 ft² = 0.25 ft² total
```

#### Materiales por Pieza (por cantidad)
- **BOLT**: Se cuentan por piezas
- **FASTENER**: Se cuentan por piezas

**Agregación**: Se suman las cantidades
```
Perno 1/2" × Cant 1: 10 pcs + Cant 2: 5 pcs = 15 pcs total
```

## Ventajas del Sistema

### 1. Inteligencia Semántica
- Reconoce automáticamente variaciones: "calibre 14" = "C14" = "14ga"
- Convierte calibres a espesores reales automáticamente
- Detecta el tipo de medida apropiado por material

### 2. Agregación Inteligente
- **Lineales**: Se agrupan por sección transversal, suman longitudes
- **Área**: Se agrupan por espesor, suman áreas
- **Pieza**: Se agrupan por especificaciones exactas, suman cantidades

### 3. Reportes Mejorados
```
Reporte de Ejemplo:
┌─────────────────────────────────────────────────────────────┐
│ PTR 1.500" × 1.500" × 0.0747" (gauge 14)                   │
│ Total: 6 piezas | 65.2 pies lineales | 145 lbs             │
│ Fuentes: Páginas 3, 7, 12                                  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ SHEET 0.1345" (gauge 10)                                   │
│ Total: 3 piezas | 2.5 pies cuadrados | 12 lbs              │
│ Fuentes: Páginas 5, 9                                      │
└─────────────────────────────────────────────────────────────┘
```

## Casos de Uso en Producción

### Industria Metalmecánica
- ✅ Análisis de planos estructurales con PTR calibrados
- ✅ Listas de materiales con láminas calibre estándar
- ✅ Cálculos automáticos de peso por calibre

### Construcción
- ✅ Estimación de materiales por pies lineales vs. área
- ✅ Diferenciación entre perfiles (lineal) y placas (área)
- ✅ Reportes por tipo de medida para compras

### Fabricación
- ✅ Control de inventario por calibres específicos
- ✅ Optimización de cortes por tipo de material
- ✅ Trazabilidad completa por página de origen

## Configuración Avanzada

### Calibres Soportados
- **Steel (US Standard)**: 3-28
- **Stainless Steel**: 3-28  
- **Aluminum**: 3-28

### Personalización
```python
# Agregar calibres personalizados
gauge_converter = GaugeConverter()
custom_gauge = gauge_converter.get_gauge_info(12, 'steel')
print(f"Gauge 12: {custom_gauge['thickness_inches']:.4f}\"")
```

### Validación
- Sistema de confianza multi-nivel
- Validación cruzada de calibres vs. espesores
- Detección de anomalías en medidas

## Migración y Compatibilidad

### Retrocompatibilidad
- ✅ Materiales tradicionales siguen funcionando normalmente
- ✅ Parsing existente no se ve afectado
- ✅ Reportes mantienen formato familiar

### Nuevas Capacidades
- ✅ Detección automática de calibres en texto
- ✅ Clasificación inteligente de tipos de medida
- ✅ Agregación avanzada por unidad apropiada

El sistema está completamente integrado y listo para producción.