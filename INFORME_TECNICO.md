# Informe Técnico — Análisis y Modelado Analítico de Transacciones de Supermercado

**Universidad ICESI · Sistemas Distribuidos**
**Estudiante:** Santiago Angel Ordoñez
**Fecha:** Junio 2026

---

## 1. Descripción de los Datos

### 1.1 Fuente y formato

El dataset comprende las transacciones registradas en cuatro tiendas de un supermercado colombiano durante el primer semestre de 2013. Los archivos de origen son cuatro CSV con separador `|`, uno por tienda (102, 103, 107, 110), con el siguiente esquema por fila:

```
fecha | tienda | cliente | producto1 producto2 producto3 ...
```

Cada fila representa una canasta de compra completa: un cliente, en una tienda, en una fecha, llevando uno o más productos. Los productos están identificados por ID numérico, sin nombre ni precio.

### 1.2 Estadísticas generales

| Métrica | Valor |
|---|---|
| Transacciones totales | 1,108,951 |
| Periodo cubierto | 2013-01-01 → 2013-06-30 (181 días) |
| Tiendas | 4 (102, 103, 107, 110) |
| Clientes únicos | 131,186 |
| Productos únicos activos | 449 |
| Categorías activas | 28 de 49 disponibles |
| Unidades totales vendidas | 15,272,155 |
| Promedio unidades por transacción | ~13.8 unidades |
| Promedio visitas por cliente (6 meses) | ~8.5 visitas |

### 1.3 Archivos de referencia

Dos archivos complementarios permiten enriquecer el análisis con dimensión de categoría:

- `Categories.csv` — 49 categorías con su nombre (separador `|`, sin encabezado)
- `ProductCategory.csv` — mapeo de 112,010 entradas producto → categoría (separador `|`, con encabezado)

**Restricción importante:** el dataset no contiene precios unitarios ni cantidades por producto. Cada aparición de un ID de producto en una canasta cuenta como una unidad. Todo el análisis se fundamenta en **volumen** (unidades), **frecuencia** (número de visitas) y **diversidad** (variedad de productos y categorías).

### 1.4 Calidad y limitaciones

- Aproximadamente el 35% del volumen no tiene categoría asignada en `ProductCategory.csv`, lo que reduce el análisis de categorías al subconjunto categorizado.
- No existe información demográfica de los clientes; la segmentación se basa exclusivamente en comportamiento de compra.
- Los IDs de productos y clientes son numéricos anónimos; no es posible inferir características cualitativas del catálogo sin información adicional.

---

## 2. Metodología de Análisis

### 2.1 Arquitectura del sistema

El sistema sigue una arquitectura de cinco capas desacopladas. Cada capa tiene una única responsabilidad y se comunica con la siguiente a través de una interfaz bien definida, de modo que cualquier capa puede reemplazarse sin afectar a las demás.

```
┌─────────────────────────────────────────────────────────┐
│  CAPA 1 — Datos                                         │
│  DataSet/Transactions/*.csv  +  DataSet/Products/*.csv  │
│  4 archivos de transacciones (separador |)              │
│  2 archivos de referencia (categorías y mapeo)          │
└────────────────────┬────────────────────────────────────┘
                     │ lectura paralela por particiones
                     ▼
┌─────────────────────────────────────────────────────────┐
│  CAPA 2 — Procesamiento distribuido (ETL + ML)          │
│  app/etl/pipeline.py          → PySpark local[*]        │
│  app/ml/kmeans.py             → PySpark MLlib           │
│  app/ml/fpgrowth.py           → PySpark MLlib           │
│  app/etl/build_customer_products.py → pandas            │
│                                                         │
│  Operaciones:                                           │
│  · explode productos (1 fila/producto)                  │
│  · join con categorías                                  │
│  · agregaciones: top productos, series de tiempo, etc.  │
│  · entrenamiento K-Means (k=4) y FPGrowth              │
│  · construcción historial cliente→producto              │
└────────────────────┬────────────────────────────────────┘
                     │ escritura vía .toPandas() + to_sql()
                     ▼
┌─────────────────────────────────────────────────────────┐
│  CAPA 3 — Almacenamiento                                │
│  data/supermarket.db  (SQLite, 13 tablas)               │
│                                                         │
│  Métricas:      global_metrics, top_products,           │
│                 top_clients, category_stats             │
│  Temporal:      daily_sales, peak_days                  │
│  Por cliente:   features_cliente, customer_category,    │
│                 customer_products                       │
│  ML:            cluster_segments, cluster_summary,      │
│                 association_rules, frequent_itemsets    │
└────────────────────┬────────────────────────────────────┘
                     │ consultas SQL vía sqlite3 + pandas
                     ▼
┌─────────────────────────────────────────────────────────┐
│  CAPA 4 — Backend REST                                  │
│  app/api/main.py  →  FastAPI + Uvicorn (puerto 8000)    │
│  15 endpoints GET                                       │
│  Formato de respuesta: JSON                             │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP GET (requests)
                     ▼
┌─────────────────────────────────────────────────────────┐
│  CAPA 5 — Presentación                                  │
│  app/dashboard/app.py  →  Streamlit (puerto 8501)       │
│  3 módulos: Resumen Ejecutivo · Visualizaciones ·       │
│             Análisis Avanzado                           │
└─────────────────────────────────────────────────────────┘
```

**Flujo de datos end-to-end:**

1. El ETL lee los 4 CSV con PySpark, los une en un DataFrame distribuido y aplica `F.explode` sobre la columna de productos para obtener una fila por producto por transacción (~5M filas). Todas las agregaciones se calculan dentro de Spark; solo los resultados compactos se materializan con `.toPandas()` antes de escribirlos en SQLite.
2. Los modelos ML (`kmeans.py`, `fpgrowth.py`) leen `features_cliente` desde SQLite, cargan en PySpark, entrenan los modelos y escriben los resultados de vuelta en SQLite. `build_customer_products.py` lee los CSV con pandas para construir el historial cliente→producto sin necesidad de Spark.
3. FastAPI abre una conexión SQLite por request, ejecuta la consulta correspondiente, cierra la conexión y devuelve JSON. No mantiene estado entre llamadas.
4. Streamlit llama a los endpoints de FastAPI con `requests.get()` al cargar cada módulo, almacena los resultados en caché de sesión y los pasa a Plotly para renderizar las visualizaciones.

**Decisiones de diseño:**

- **PySpark en modo `local[*]`** — usa todos los núcleos disponibles sin requerir un clúster externo. La arquitectura escala añadiendo nodos (`local[*]` → URL de Spark Standalone o YARN) sin cambiar el código de transformación.
- **SQLite en lugar de PostgreSQL** — elimina la dependencia de Docker para ejecución local. Migrar a PostgreSQL requiere únicamente cambiar la cadena de conexión en `DB_PATH`.
- **FastAPI como capa intermedia** — desacopla el dashboard del almacenamiento. El dashboard no importa sqlite3 ni pandas directamente; consume JSON por HTTP igual que cualquier cliente externo, lo que facilita reemplazar el frontend sin tocar el backend.
- **Streamlit** — permite construir el dashboard completamente en Python con integración nativa con Plotly, sin necesidad de un stack frontend separado.

### 2.2 Pipeline ETL (PySpark)

**Archivo:** `app/etl/pipeline.py` | **~205 líneas**

El pipeline ejecuta los siguientes pasos:

1. Carga los 4 archivos CSV con `SparkSession` en modo `local[*]`
2. Une los DataFrames en uno único distribuido
3. Explota la columna de productos (`"3 7 21"` → 3 filas individuales con `F.explode`)
4. Realiza joins con `ProductCategory.csv` y `Categories.csv` para obtener nombres de categoría
5. Calcula 8 tablas agregadas y las persiste en SQLite mediante `.toPandas()` solo sobre resultados compactos

> **Lección aprendida:** materializar el DataFrame completo de transacciones explodidas (~5M filas) con `.toPandas()` causa `Java heap space`. Solo se llama `.toPandas()` sobre las tablas ya agregadas.

### 2.3 Análisis Descriptivo

Se calcularon los siguientes agregados directamente en PySpark:

| Tabla | Contenido |
|---|---|
| `global_metrics` | KPIs globales del dataset |
| `top_products` | Top 100 productos por unidades vendidas |
| `top_clients` | Top 100 clientes por volumen acumulado |
| `category_stats` | Unidades y transacciones por categoría |
| `daily_sales` | Ventas diarias por tienda (724 combinaciones fecha × tienda) |
| `peak_days` | Actividad por combinación mes × día de semana (42 celdas) |
| `features_cliente` | Frecuencia, volumen total, productos distintos, categorías distintas por cliente (131,186 filas) |
| `customer_category` | Unidades por cliente × categoría (1,113,502 filas) |

### 2.4 Segmentación de Clientes — K-Means (PySpark MLlib)

**Archivo:** `app/ml/kmeans.py`

**Variables de entrada (features):**

| Variable | Descripción |
|---|---|
| `frequency` | Número de visitas al supermercado en 6 meses |
| `total_volume` | Unidades totales compradas en el periodo |
| `distinct_products` | Número de productos distintos comprados |
| `distinct_categories` | Número de categorías distintas exploradas |

**Preprocesamiento:** `VectorAssembler` + `StandardScaler` (media=0, std=1) para normalizar las cuatro variables antes del entrenamiento. Sin normalización, `total_volume` dominaría la distancia euclidiana por su mayor rango numérico.

**Configuración del modelo:**

```python
KMeans(k=4, seed=42, maxIter=30, featuresCol="features")
```

Se eligió `k=4` por criterio de negocio: los datos presentan cuatro perfiles claramente diferenciables (ocasional, regular, frecuente, institucional), coherentes con la distribución observada en el heatmap de correlaciones.

**Evaluación:** Silhouette Score = **0.61** (rango [-1, 1]; valores > 0.5 indican clusters bien separados).

### 2.5 Recomendador de Productos

El sistema implementa dos tipos de recomendación según lo requerido:

#### 2.5.1 Dado un producto — FPGrowth (PySpark MLlib)

**Archivo:** `app/ml/fpgrowth.py` | **Endpoint:** `GET /api/recommendations/{product_id}`

FPGrowth construye un árbol FP-Tree sobre las canastas de compra para encontrar patrones de co-ocurrencia sin necesidad de generar candidatos explícitamente (ventaja sobre Apriori clásico).

**Se eligió FPGrowth sobre filtrado colaborativo (ALS)** porque el dataset no contiene ratings ni puntuaciones — solo registra qué productos se compraron juntos. FPGrowth es exactamente el algoritmo diseñado para datos de co-ocurrencia binaria.

**Configuración:**

| Parámetro | Valor | Significado |
|---|---|---|
| `minSupport` | 0.05 | Patrón aparece en ≥5% de transacciones (≥55,449) |
| `minConfidence` | 0.30 | Probabilidad condicional ≥30% |

**Resultado:** 843 reglas de asociación, 200 itemsets frecuentes.

**Flujo para recomendación dado un producto:**
1. Se recibe `product_id` como parámetro.
2. Se consultan las reglas donde el antecedente contiene ese producto.
3. Se devuelven los consecuentes ordenados por confianza descendente.

#### 2.5.2 Dado un cliente — Filtrado por historial + reglas de asociación

**Archivo:** `app/etl/build_customer_products.py` | **Endpoint:** `GET /api/recommendations/client/{customer_id}`

Este enfoque personaliza las recomendaciones usando el historial de compras del cliente como contexto para buscar reglas relevantes.

**Construcción del historial:**
`build_customer_products.py` lee los 4 CSV de transacciones con pandas, expande los productos de cada canasta y genera la tabla `customer_products` (4,154,733 pares únicos cliente-producto). Esta operación no requiere Spark y se ejecuta en ~30 segundos.

**Flujo de recomendación dado un cliente:**
1. Se recuperan todos los `product_id` que el cliente ha comprado alguna vez (`customer_products`).
2. Se recorren las 843 reglas de asociación ordenadas por confianza.
3. Se seleccionan las reglas cuyo antecedente tenga **al menos un producto en común** con el historial del cliente.
4. Se filtran los consecuentes: solo se conservan productos que el cliente **aún no ha comprado**.
5. Se devuelven las top-N recomendaciones con: productos recomendados, productos del historial que dispararon la regla, confianza, lift y soporte.

**Ejemplo de respuesta para cliente 530** (compró productos 1, 3, 20):
```json
{
  "customer_id": 530,
  "products_bought": 3,
  "recommendations": [
    {
      "recommended_products": ["16"],
      "because_you_bought": ["20"],
      "confidence": 0.7408,
      "lift": 3.6649
    },
    {
      "recommended_products": ["5"],
      "because_you_bought": ["3"],
      "confidence": 0.7364,
      "lift": 2.7173
    }
  ]
}
```

La respuesta explica explícitamente **por qué** se recomienda cada producto, lo que hace el sistema interpretable y accionable en el punto de venta.

---

## 3. Principales Hallazgos Visuales

### 3.1 Concentración del catálogo (efecto Pareto)

El Producto 5 es el más vendido con **601,052 unidades** — más del doble que el décimo puesto (~303,000 unidades). Los 5 primeros productos concentran una porción desproporcionada de las ventas, fenómeno típico de distribución de Pareto donde el 20% del catálogo genera el 80% del volumen.

### 3.2 Clientes institucionales

El cliente 336,296 acumuló **4,073 unidades en 6 meses** (~22 unidades por día). Humanamente imposible para un comprador individual — sugiere compradores institucionales (restaurantes, revendedores). El promedio general es de **116 unidades por cliente en 6 meses**.

### 3.3 Comportamiento temporal

La serie de tiempo diaria muestra un **patrón de dientes de sierra** muy regular: picos cada 7 días correspondientes a domingos y lunes. El **1 de enero** es el día de menor actividad (30,837 unidades — festivo) y el **3 de marzo** el de mayor (139,942 unidades — período previo a Semana Santa).

En granularidad semanal se observa una **tendencia creciente** de enero a junio, indicando crecimiento en la base de clientes durante el periodo capturado.

### 3.4 Diferencias entre tiendas

| Tienda | Promedio diario | Rango |
|---|---|---|
| 103 | 33,567 unidades | 14,842 – 62,138 |
| 102 | 20,848 unidades | 5,918 – 35,843 |
| 107 | 19,013 unidades | 3,714 – 35,072 |
| 110 | 10,949 unidades | 4,406 – 23,416 |

La **Tienda 103** tiene un volumen 3× superior a la Tienda 110 y la mayor variabilidad, lo que la hace más sensible a eventos externos (festivos, temporadas).

### 3.5 Correlaciones entre variables del cliente

| Par de variables | Correlación |
|---|---|
| Frecuencia ↔ Volumen Total | r = 0.85 |
| Productos Distintos ↔ Categorías Distintas | r = 0.87 |
| Volumen Total ↔ Productos Distintos | r = 0.84 |
| Frecuencia ↔ Tamaño de Canasta | r = 0.17 |

La correlación baja entre **Frecuencia y Tamaño de Canasta** (r = 0.17) revela dos perfiles independientes: clientes que van mucho y llevan poco vs. clientes que van poco y llevan mucho. Esta independencia justifica usar ambas variables en la segmentación.

### 3.6 Categorías más populares

Entre los productos con categoría asignada, **Verduras Raíz/Tubérculo y Bulbos** y **Carnes Procesadas al Vacío** lideran con 19.2% del volumen categorizado cada una. La presencia de **Cuidado de la Ropa** en cuarto lugar indica que el supermercado va más allá de alimentos perecederos.

---

## 4. Resultados de los Modelos de Segmentación y Recomendación

### 4.1 Segmentación K-Means — Perfiles de Clusters

El modelo K-Means entrenado sobre los 131,186 clientes produjo 4 segmentos con las siguientes características:

| Segmento | Clientes | % del total | Freq. media | Vol. medio | Prod. distintos | Categ. distintas |
|---|---|---|---|---|---|---|
| Comprador Ocasional | 53,023 | 40.4% | 1.86 | 9.57 | 5.96 | 3.58 |
| Comprador Regular | 48,348 | 36.9% | 6.44 | 70.74 | 29.79 | 10.08 |
| Comprador Frecuente | 23,174 | 17.7% | 18.37 | 279.64 | 71.07 | 14.02 |
| VIP / Institucional | 6,641 | 5.1% | 41.13 | 732.46 | 113.16 | 16.77 |

**Silhouette Score: 0.61**

**Interpretación de los segmentos:**

- **Comprador Ocasional (40.4%):** el segmento más grande. Frecuencia media de 1.86 visitas en 6 meses — compran de forma esporádica y llevan pocas unidades. Posibles clientes de paso o compradores de conveniencia que no tienen lealtad establecida con el supermercado.

- **Comprador Regular (36.9%):** la base fiel del supermercado. Visitan el local en promedio cada 3–4 semanas y diversifican su canasta en ~30 productos de 10 categorías distintas. Son el segmento de mayor potencial para programas de fidelización.

- **Comprador Frecuente (17.7%):** visitan el supermercado aproximadamente cada semana y media. Alto volumen (280 unidades) y alta diversidad (71 productos, 14 categorías). Son los clientes con mayor contribución per-cápita al volumen.

- **VIP / Institucional (5.1%):** el segmento más pequeño pero de mayor valor individual. Frecuencia media de 41 visitas y volumen de 732 unidades — consistente con compradores institucionales (restaurantes, tiendas de barrio, revendedores). Su comportamiento de compra es sistemático y de alto volumen por visita.

### 4.2 Reglas de Asociación FPGrowth — Top 15

| Antecedente | Consecuente | Confianza | Lift | Soporte |
|---|---|---|---|---|
| Prod. 20 + Prod. 6 | Prod. 3 | 79.4% | 3.26x | 5.0% |
| Prod. 25 + Prod. 7 | Prod. 4 | 79.3% | 3.38x | 5.0% |
| Prod. 9 + Prod. 6 | Prod. 3 | 79.2% | 3.25x | 5.0% |
| Prod. 30 + Prod. 21 | Prod. 16 | 79.1% | 3.91x | 5.0% |
| Prod. 31 | Prod. 3 | 78.7% | 3.23x | 5.0% |
| Prod. 24 + Prod. 6 | Prod. 3 | 78.0% | 3.20x | 5.0% |
| Prod. 21 + Prod. 9 | Prod. 3 | 76.8% | 3.16x | 5.1% |
| Prod. 11 + Prod. 7 | Prod. 4 | 75.2% | 3.20x | 5.0% |
| Prod. 14 + Prod. 12 | Prod. 5 | 75.2% | 2.77x | 5.0% |
| Prod. 12 + Prod. 11 | Prod. 5 | 74.7% | 2.76x | 5.0% |
| Prod. 13 + Prod. 7 | Prod. 4 | 74.2% | 3.16x | 5.0% |
| Prod. 22 + Prod. 7 | Prod. 4 | 73.9% | 3.15x | 5.0% |
| Prod. 7 + Prod. 6 | Prod. 3 | 73.6% | 3.02x | 5.1% |
| Prod. 26 + Prod. 7 | Prod. 4 | 73.1% | 3.11x | 5.0% |
| Prod. 10 + Prod. 6 | Prod. 3 | 72.9% | 2.99x | 5.0% |

**Total de reglas generadas: 843**

**Interpretación:**

- **Confianza:** mide la probabilidad condicional. Una confianza del 79.4% en la primera regla significa que el 79.4% de las transacciones que incluyen Producto 20 y Producto 6 también incluyen el Producto 3.

- **Lift:** mide cuánto más probable es la co-compra respecto a la probabilidad base. Un lift de 3.91x en la regla Prod(30 + 21) → Prod(16) significa que esos productos se compran juntos 3.91 veces más frecuentemente de lo esperado por azar. Todo lift > 1 indica asociación real.

- **Soporte:** proporción de transacciones donde aparece el patrón completo. El soporte mínimo de 5% garantiza que cada regla se basa en al menos 55,449 transacciones — estadísticamente robusto.

- Los **Productos 3, 4 y 5** aparecen como consecuentes en la mayoría de reglas, confirmando su rol de productos básicos de alta demanda (consistente con el ranking de top productos).

### 4.3 Recomendaciones Personalizadas por Cliente

El recomendador por cliente opera sobre 131,186 clientes únicos y 4,154,733 pares históricos cliente-producto. La calidad de las recomendaciones varía según el volumen de compras del cliente:

| Segmento | Productos promedio en historial | Reglas aplicables (estimado) | Calidad esperada |
|---|---|---|---|
| Comprador Ocasional | ~6 | 5–15 | Baja (historial escaso) |
| Comprador Regular | ~30 | 30–80 | Media-alta |
| Comprador Frecuente | ~71 | 80–200 | Alta |
| VIP / Institucional | ~113 | 150–400 | Muy alta |

**Cobertura del sistema:** el 59.6% de los clientes (Regulares + Frecuentes + VIP) tienen historial suficiente para recibir recomendaciones de alta confianza. El 40.4% restante (Ocasionales) recibe recomendaciones basadas en los pocos productos que han comprado, usando las reglas de mayor lift disponibles para esos productos.

**Interpretabilidad:** a diferencia de modelos de caja negra (redes neuronales, ALS con factores latentes), cada recomendación incluye la justificación explícita (`because_you_bought`), lo que permite al personal del supermercado comunicar la recomendación al cliente de forma natural: *"Clientes que compraron X también suelen llevar Y"*.

---

## 5. Conclusiones y Posibles Aplicaciones Empresariales

### 5.1 Conclusiones técnicas

1. **PySpark en modo local es suficiente** para procesar 1.1M de transacciones con tiempos razonables (~4 min ETL). La arquitectura está lista para escalar a un clúster real sin cambios de código.

2. **El análisis confirmó patrones clásicos de retail:** distribución de Pareto en productos, comportamiento cíclico semanal, y fuerte correlación entre frecuencia y volumen total.

3. **K-Means con k=4 produce segmentos interpretables** (Silhouette = 0.61) con perfiles de negocio claramente diferenciados. La normalización previa con StandardScaler fue determinante para evitar que el volumen dominara la segmentación.

4. **FPGrowth generó 843 reglas robustas** con soporte ≥5% (mínimo 55K transacciones), lo que garantiza su validez estadística. Los lifts promedio de 3x indican asociaciones genuinas y no aleatorias.

5. **La correlación baja entre frecuencia y tamaño de canasta** (r=0.17) es el hallazgo más accionable del análisis: existen dos tipos de clientes frecuentes — los que compran mucho por visita y los que compran poco pero vienen a menudo — requiriendo estrategias diferenciadas.

### 5.2 Aplicaciones empresariales

**A. Gestión de inventario por tienda**
La Tienda 103 requiere niveles de stock 3× superiores a la Tienda 110 y mayor capacidad de absorción de picos (máximo de 62K unidades/día vs 23K). Las tiendas 102 y 107 pueden operar con políticas de reposición similares dado su comportamiento análogo.

**B. Marketing y fidelización por segmento**
- **Ocasionales (40%):** campañas de reactivación vía canales externos (email, app). El costo por adquisición debe ser bajo dado el volumen esperado de compra.
- **Regulares (37%):** programas de puntos o descuentos acumulados. Son el segmento con mayor potencial de migración hacia Frecuente.
- **Frecuentes (18%):** beneficios exclusivos (descuentos en top productos, acceso anticipado a ofertas). Su pérdida tiene alto impacto en el volumen.
- **VIP/Institucionales (5%):** atención personalizada, precios por volumen, crédito comercial. Aunque son pocos, su volumen individual es 79× el de un comprador ocasional.

**C. Personalización de canasta (Cross-selling)**
Las reglas de FPGrowth permiten recomendaciones en tiempo real: si un cliente lleva Producto 20 y Producto 6 al carrito, recomendar Producto 3 con 79% de confianza. Esta lógica puede implementarse en el punto de venta digital o en sistemas de auto-checkout.

**D. Planificación de temporada**
Los domingos y lunes de junio y marzo concentran los picos de transacciones. El supermercado debería reforzar personal, caja y stock de los 10 productos más vendidos en esas fechas.

**E. Detección de compradores institucionales**
El segmento VIP (6,641 clientes) con comportamiento de compra sistemático y alto volumen puede ser contactado para convertirlos en clientes B2B formales con contratos de suministro, facturación electrónica y descuentos por volumen.

### 5.3 Trabajo futuro

- Incorporar datos de precio para pasar de análisis de volumen a análisis de ingresos y margen.
- Implementar el endpoint de ingesta de nuevos datos (`POST /api/upload`) para actualización incremental del pipeline completo.
- Explorar segmentación temporal (¿los clusters cambian por temporada?) para detectar clientes en transición entre segmentos.
- Enriquecer las reglas de asociación cruzando con categorías para recomendaciones semánticas (ej: "quien compra verduras también compra carnes").

---

## Anexo — Estructura del Proyecto

```
ProyectoFinal/
├── app/
│   ├── etl/
│   │   ├── pipeline.py                  # ETL distribuido con PySpark
│   │   └── build_customer_products.py   # Historial cliente→producto (pandas)
│   ├── api/
│   │   └── main.py                      # API REST con FastAPI (15 endpoints)
│   ├── ml/
│   │   ├── kmeans.py                    # Segmentación K-Means (PySpark MLlib)
│   │   └── fpgrowth.py                  # Reglas de asociación FPGrowth (PySpark MLlib)
│   └── dashboard/
│       └── app.py                       # Dashboard Streamlit (3 módulos)
├── data/
│   └── supermarket.db                   # SQLite (13 tablas)
├── DataSet/
│   ├── Products/
│   │   ├── Categories.csv
│   │   └── ProductCategory.csv
│   └── Transactions/
│       ├── 102_Tran.csv  (314,286 transacciones)
│       ├── 103_Tran.csv  (407,130 transacciones)
│       ├── 107_Tran.csv  (254,633 transacciones)
│       └── 110_Tran.csv  (132,938 transacciones)
├── run_etl.sh
├── run_ml.sh
├── run_api.sh
└── run_dashboard.sh
```

## Anexo — Instrucciones de Ejecución

```bash
# Paso 1 — Solo si se parte desde cero (data/supermarket.db no existe)
bash run_etl.sh         # ~4 min — ETL con PySpark

# Paso 2 — Modelos ML y recomendaciones (solo una vez)
bash run_ml.sh          # ~8 min — K-Means + FPGrowth + historial cliente-producto

# Paso 3 — API REST (Terminal 1, dejar abierta)
bash run_api.sh         # http://localhost:8000/docs

# Paso 4 — Dashboard (Terminal 2, dejar abierta)
bash run_dashboard.sh   # http://localhost:8501
```
