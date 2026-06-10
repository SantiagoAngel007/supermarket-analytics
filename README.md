# Análisis y Modelado Analítico de Transacciones de Supermercado

Proyecto final — Sistemas Distribuidos, Universidad ICESI  
Autor: Santiago Angel Ordoñez

---

## Descripción

Sistema de análisis de transacciones de supermercado construido con procesamiento distribuido. Incluye un pipeline ETL con PySpark, modelos de machine learning (K-Means y FPGrowth), una API REST con FastAPI y un dashboard interactivo con Streamlit.

---

## Requisitos previos

| Requisito | Versión mínima | Cómo verificar |
|-----------|----------------|----------------|
| Python | 3.10+ | `python3 --version` |
| Java (JDK) | 11+ | `java -version` |
| pip | cualquiera | `pip3 --version` |

> Java es obligatorio para PySpark. Si no lo tienes instalado:
> - **Ubuntu/Debian:** `sudo apt install default-jdk`
> - **macOS:** `brew install openjdk@11`
> - **Windows:** descargar desde https://adoptium.net

---

## Estructura del proyecto

```
ProyectoFinal/
├── app/
│   ├── etl/
│   │   └── pipeline.py          # ETL con PySpark
│   ├── api/
│   │   └── main.py              # API REST con FastAPI (13 endpoints)
│   ├── dashboard/
│   │   └── app.py               # Dashboard con Streamlit
│   └── ml/
│       ├── kmeans.py            # Segmentación K-Means (PySpark MLlib)
│       └── fpgrowth.py          # Reglas de asociación FPGrowth (PySpark MLlib)
├── data/
│   └── supermarket.db           # Base de datos SQLite (generada por el ETL)
├── DataSet/
│   ├── Products/
│   │   ├── Categories.csv       # Catálogo de 28 categorías
│   │   └── ProductCategory.csv  # Mapeo producto → categoría
│   └── Transactions/
│       ├── 102_Tran.csv         # Transacciones tienda 102 (314,285 filas)
│       ├── 103_Tran.csv         # Transacciones tienda 103 (407,129 filas)
│       ├── 107_Tran.csv         # Transacciones tienda 107 (254,632 filas)
│       └── 110_Tran.csv         # Transacciones tienda 110 (132,937 filas)
├── run_etl.sh                   # Script ETL
├── run_ml.sh                    # Script modelos ML
├── run_api.sh                   # Script API
├── run_dashboard.sh             # Script dashboard
├── requirements.txt             # Dependencias Python
├── INFORME_TECNICO.md           # Informe técnico completo
└── README.md                    # Este archivo
```

---

## Dataset

El dataset debe estar ubicado en `DataSet/` con la siguiente estructura exacta:

```
DataSet/
├── Products/
│   ├── Categories.csv
│   └── ProductCategory.csv
└── Transactions/
    ├── 102_Tran.csv
    ├── 103_Tran.csv
    ├── 107_Tran.csv
    └── 110_Tran.csv
```

**Formato de los archivos de transacciones** (`fecha|tienda|cliente|productos`):
```
2013-01-01|102|530|20 3 1
2013-01-01|102|587|6 29 43 21 34 2 10 32
```
Cada fila representa una canasta de compra: fecha, código de tienda, ID de cliente y los IDs de productos separados por espacios.

**Estadísticas del dataset:**
- 1,108,951 transacciones totales · periodo 2013-01-01 → 2013-06-30
- 4 tiendas: 102, 103, 107, 110
- 131,186 clientes únicos · 449 productos · 28 categorías
- ~55 MB en total

> Si el dataset no está disponible, contactar al docente del curso para obtener los archivos originales. Los archivos de transacciones **no se incluyen en el repositorio** por su tamaño.

---

## Instalación

Desde la carpeta raíz del proyecto, instalar todas las dependencias:

```bash
pip3 install -r requirements.txt
```

Si usas un sistema con restricciones de permisos (Ubuntu 23.04+):

```bash
pip3 install -r requirements.txt --break-system-packages
```

---

## Ejecución paso a paso

El sistema tiene cuatro componentes que se ejecutan en orden. Los pasos 1 y 2 solo se necesitan **una vez**; los pasos 3 y 4 se repiten cada vez que se quiera usar el sistema.

---

### Paso 1 — ETL (una sola vez)

Procesa los archivos del dataset y genera la base de datos SQLite.

```bash
bash run_etl.sh
```

**Tiempo estimado:** 3–5 minutos.

**Salida esperada:**
```
=== ETL Pipeline ===
  ✓ global_metrics: 1 filas
  ✓ top_products: 100 filas
  ✓ top_clients: 100 filas
  ✓ category_stats: 29 filas
  ✓ daily_sales: 724 filas
  ✓ peak_days: 42 filas
  ✓ features_cliente: 131,186 filas
  ✓ customer_category: 1,113,502 filas
ETL completado.
Listo. DB en data/supermarket.db
```

> Si `data/supermarket.db` ya existe y no quieres reprocesar, puedes saltar este paso.

---

### Paso 2 — Modelos ML (una sola vez)

Ejecuta K-Means y FPGrowth sobre los datos generados por el ETL.

```bash
bash run_ml.sh
```

**Tiempo estimado:** 4–8 minutos.

**Salida esperada:**
```
=== Análisis Avanzado — PySpark MLlib ===

[1/3] K-Means: segmentación de clientes...
[2/3] FPGrowth: reglas de asociación...
[3/3] Historial cliente-producto (recomendaciones personalizadas)...

Listo. Tablas generadas: cluster_segments, cluster_summary, association_rules, frequent_itemsets, customer_products
```

**Resultados:**
- K-Means: k=4 segmentos, Silhouette Score = 0.61
- FPGrowth: 843 reglas de asociación con minSupport=0.05 y minConfidence=0.30

> Si `data/supermarket.db` ya contiene las tablas `cluster_segments` y `association_rules`, puedes saltar este paso.

---

### Paso 3 — API REST (Terminal 1)

Levanta el backend. Debe permanecer abierto mientras se usa el sistema.

```bash
bash run_api.sh
```

**Salida esperada:**
```
=== FastAPI en http://localhost:8000 ===
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

Endpoints disponibles: http://localhost:8000/docs (Swagger UI con todos los endpoints)

---

### Paso 4 — Dashboard (Terminal 2)

Abre una **segunda terminal** y ejecuta:

```bash
bash run_dashboard.sh
```

**Salida esperada:**
```
=== Streamlit en http://localhost:8501 ===
  Local URL: http://localhost:8501
```

Abrir en el navegador: **http://localhost:8501**

> Streamlit puede pedir un email al iniciar — presionar **Enter** para saltarlo.

---

## Resumen de terminales

```
Terminal 1                         Terminal 2
─────────────────────────────      ─────────────────────────────
$ bash run_api.sh                  $ bash run_dashboard.sh
  → API en http://localhost:8000     → Dashboard en http://localhost:8501
  (mantener abierta)                 (mantener abierta)
```

---

## Módulos del dashboard

| Módulo | Contenido |
|--------|-----------|
| Resumen Ejecutivo | KPIs globales, top productos, top clientes, días pico |
| Visualizaciones Analíticas | Serie de tiempo, boxplot por categoría/tienda, heatmap de correlaciones |
| Análisis Avanzado | Segmentación K-Means (4 clusters), reglas de asociación FPGrowth |

---

## API — endpoints disponibles

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/metrics` | KPIs globales |
| GET | `/api/top-products` | Top 100 productos por volumen |
| GET | `/api/top-clients` | Top 100 clientes por volumen |
| GET | `/api/categories` | Estadísticas por categoría |
| GET | `/api/time-series` | Serie de tiempo diaria/semanal/mensual |
| GET | `/api/time-series/store` | Serie de tiempo por tienda |
| GET | `/api/peak-days` | Días pico de ventas |
| GET | `/api/boxplot/category` | Distribución de volumen por categoría |
| GET | `/api/boxplot/store` | Distribución de volumen por tienda |
| GET | `/api/heatmap` | Correlaciones entre categorías |
| GET | `/api/features` | Features por cliente |
| GET | `/api/segments` | Resumen de segmentos K-Means |
| GET | `/api/segments/scatter` | Datos scatter plot de clusters |
| GET | `/api/recommendations/top` | Top reglas de asociación |
| GET | `/api/recommendations/{product_id}` | Recomendaciones dado un producto |
| GET | `/api/recommendations/client/{customer_id}` | Recomendaciones personalizadas dado un cliente |

Documentación interactiva completa: http://localhost:8000/docs

---

## Solución de problemas

**"Address already in use" al iniciar API o dashboard**
```bash
kill $(lsof -t -i:8000)   # liberar puerto API
kill $(lsof -t -i:8501)   # liberar puerto dashboard
```

**El ETL falla con "Java heap space" o "OutOfMemoryError"**  
En `app/etl/pipeline.py`, cambiar `local[*]` por `local[2]` para limitar los núcleos usados.

**El dashboard muestra "Error conectando a la API"**  
La API no está corriendo. Verificar que `bash run_api.sh` esté activo en otra terminal.

**Los gráficos aparecen vacíos**  
Verificar que el ETL y el ML se ejecutaron correctamente: `data/supermarket.db` debe existir y tener las 12 tablas.

---

## Stack tecnológico

| Capa | Tecnología | Versión |
|------|-----------|---------|
| Procesamiento distribuido | PySpark | 3.5.1 |
| Machine Learning | PySpark MLlib | 3.5.1 |
| Almacenamiento | SQLite | — |
| API REST | FastAPI + Uvicorn | 0.111.0 |
| Dashboard | Streamlit | 1.35.0 |
| Visualizaciones | Plotly | 5.22.0 |
