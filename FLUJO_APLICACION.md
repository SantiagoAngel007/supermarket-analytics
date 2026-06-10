# Flujo completo de la aplicación — Supermarket Analytics

## Procesos en ejecución

En tiempo de ejecución solo existen **dos servicios permanentes**:

| Proceso | Cómo se inicia | Puerto |
|---|---|---|
| FastAPI | `bash run_api.sh` | 8000 |
| Streamlit | `bash run_dashboard.sh` | 8501 |

El usuario abre el navegador en `http://localhost:8501` y **nunca interactúa directamente con FastAPI**. Todo pasa por Streamlit.

---

## Flujo normal — consulta de datos

```
Usuario (browser)
    │
    │  navega entre módulos del sidebar
    ▼
Streamlit (app.py :8501)
    │
    │  requests.get("http://localhost:8000/api/...")
    │  (caché de 60 segundos por endpoint)
    ▼
FastAPI (main.py :8000)
    │
    │  sqlite3.connect("data/supermarket.db")
    │  ejecuta SQL y devuelve JSON
    ▼
SQLite (supermarket.db)
    │
    │  devuelve filas
    ▼
FastAPI  →  JSON  →  Streamlit  →  Plotly/tabla  →  browser
```

### Qué consulta cada módulo del dashboard

**Módulo 1 — Resumen Ejecutivo**
- `/api/metrics` → tabla `global_metrics` (1 fila: totales globales)
- `/api/top-products` → tabla `top_products`
- `/api/top-clients` → tabla `top_clients`

**Módulo 2 — Visualizaciones Analíticas**
- `/api/time-series` → `daily_sales` (agrupado por día o semana)
- `/api/time-series/store` → `daily_sales` (por tienda)
- `/api/peak-days` → `peak_days`
- `/api/boxplot/category` → `customer_category`
- `/api/boxplot/store` → `daily_sales`
- `/api/heatmap` → `features_cliente` (calcula correlación en Python)
- `/api/categories` → `category_stats`

**Módulo 3 — Análisis Avanzado**
- `/api/segments` → `cluster_summary` (4 filas: perfil K-Means)
- `/api/segments/scatter` → JOIN entre `features_cliente` + `cluster_segments` + `cluster_summary`
- `/api/recommendations/top` → `association_rules` (top por confianza)
- `/api/recommendations/{product_id}` → `association_rules` (filtrado por producto)
- `/api/recommendations/client/{customer_id}` → `customer_products` + `association_rules` (lógica en Python dentro de FastAPI)

**Módulo 4 — Ingesta de Datos**
- flujo especial descrito en la sección siguiente

---

## Flujo de ingesta de nuevos datos

Este flujo se activa cuando el usuario sube un CSV desde el módulo "Ingesta de Datos".

```
Usuario sube archivo CSV desde el browser
    │
    ▼
Streamlit
    │  POST /api/upload  (multipart/form-data)
    ▼
FastAPI
    │  1. Valida que el archivo sea .csv
    │  2. Verifica que no haya una ingesta ya corriendo
    │     (lee ingest_status.json, si status == "running" → HTTP 409)
    │  3. Guarda el archivo en:
    │     DataSet/Transactions/uploaded.csv
    │  4. Lanza ingest.py como subprocess background:
    │     subprocess.Popen([python, ingest.py])
    │     (FastAPI NO espera — devuelve respuesta inmediatamente)
    ▼
FastAPI responde: {"status": "started", ...}
    │
    ▼
Streamlit muestra botón "Actualizar estado"
    │  el usuario presiona el botón periódicamente
    │  GET /api/upload/status
    ▼
FastAPI lee data/ingest_status.json y devuelve el estado actual
```

### Qué hace ingest.py internamente

`ingest.py` corre cuatro scripts en secuencia. Entre cada paso escribe el estado en `data/ingest_status.json` para que la API pueda reportarlo.

```
ingest.py arranca
    │
    │  escribe: {"status": "running", "message": "Ejecutando ETL..."}
    ▼
pipeline.py  (PySpark ETL — ~2-3 min)
    │  Lee: 102_Tran.csv, 103_Tran.csv, 107_Tran.csv, 110_Tran.csv
    │        + uploaded.csv (si existe)
    │        + Categories.csv, ProductCategory.csv
    │  Procesa dentro de Spark (explode, join, aggregate)
    │  Escribe en SQLite:
    │    global_metrics, top_products, top_clients, category_stats
    │    daily_sales, peak_days, features_cliente, customer_category
    │
    │  escribe: {"status": "running", "message": "Construyendo historial..."}
    ▼
build_customer_products.py  (pandas — ~1 min)
    │  Lee: los mismos CSV de transacciones
    │  Genera historial cliente → producto (4.1M filas)
    │  Escribe en SQLite: customer_products
    │
    │  escribe: {"status": "running", "message": "Entrenando K-Means..."}
    ▼
kmeans.py  (PySpark MLlib — ~1-2 min)
    │  Lee de SQLite: features_cliente
    │  Aplica StandardScaler + KMeans (k=4)
    │  Escribe en SQLite: cluster_segments, cluster_summary
    │
    │  escribe: {"status": "running", "message": "Entrenando FPGrowth..."}
    ▼
fpgrowth.py  (PySpark MLlib — ~2-3 min)
    │  Lee de SQLite: customer_products
    │  Aplica FPGrowth (minSupport=0.05, minConfidence=0.30)
    │  Escribe en SQLite: association_rules, frequent_itemsets
    │
    │  escribe: {"status": "completed", "message": "Pipeline completado."}
    ▼
ingest.py termina (el proceso muere)
```

Duración total del pipeline: **~4-8 minutos**.

---

## SQLite como punto central

SQLite es el único componente compartido entre el pipeline de procesamiento y la API. No hay comunicación directa entre ellos; todo pasa por el archivo `data/supermarket.db`.

```
pipeline.py ──┐
              │  escribe
build_cp.py ──┤
              │           ┌── FastAPI lee y sirve como JSON
kmeans.py ────┼──► SQLite ┤
              │           └── (Streamlit nunca toca SQLite directamente)
fpgrowth.py ──┘
```

### Las 13 tablas y quién las escribe

| Tabla | Escrita por | Leída por endpoint |
|---|---|---|
| `global_metrics` | pipeline.py | `/api/metrics` |
| `top_products` | pipeline.py | `/api/top-products` |
| `top_clients` | pipeline.py | `/api/top-clients` |
| `category_stats` | pipeline.py | `/api/categories` |
| `daily_sales` | pipeline.py | `/api/time-series`, `/api/time-series/store`, `/api/peak-days`, `/api/boxplot/store` |
| `peak_days` | pipeline.py | `/api/peak-days` |
| `features_cliente` | pipeline.py | `/api/heatmap`, `/api/features`, `/api/segments/scatter` |
| `customer_category` | pipeline.py | `/api/boxplot/category` |
| `customer_products` | build_cp.py | `/api/recommendations/client/{id}` |
| `cluster_segments` | kmeans.py | `/api/segments/scatter` |
| `cluster_summary` | kmeans.py | `/api/segments`, `/api/segments/scatter` |
| `association_rules` | fpgrowth.py | `/api/recommendations/top`, `/api/recommendations/{id}`, `/api/recommendations/client/{id}` |
| `frequent_itemsets` | fpgrowth.py | (no expuesta en la API actualmente) |

---

## Archivos del filesystem que actúan como canal de comunicación

Además de SQLite, hay dos archivos en disco que sirven de canal entre procesos:

| Archivo | Escrito por | Leído por | Propósito |
|---|---|---|---|
| `DataSet/Transactions/uploaded.csv` | FastAPI (POST /api/upload) | pipeline.py, build_cp.py | Nuevos datos que se unen al dataset base |
| `data/ingest_status.json` | ingest.py | FastAPI (GET /api/upload/status) | Estado actual del pipeline (running / completed / error) |

---

## Resumen de la arquitectura en una línea por capa

1. **Datos crudos** — CSV en disco (4 tiendas + referencias + opcional uploaded)
2. **ETL** — PySpark lee CSV, agrega dentro de Spark, escribe tablas compactas en SQLite
3. **Historial** — pandas lee CSV, genera tabla cliente→producto en SQLite
4. **ML** — PySpark MLlib lee SQLite, escribe resultados de K-Means y FPGrowth en SQLite
5. **API** — FastAPI lee SQLite con sqlite3, expone 17 endpoints HTTP en puerto 8000
6. **Dashboard** — Streamlit llama a FastAPI con requests, renderiza con Plotly en puerto 8501
7. **Orquestador** — ingest.py coordina los pasos 2→3→4 como subproceso lanzado por la API
