# Resumen Técnico — Análisis y Modelado Analítico de Transacciones de Supermercado

**Universidad ICESI · Sistemas Distribuidos**  
**Estudiante:** Santiago Angel Ordoñez  
**Fecha:** Mayo 2026

---

## 1. Objetivo

Diseñar y desarrollar una solución tecnológica integral que permita analizar y visualizar el comportamiento de las transacciones de un supermercado, generando valor a partir de los datos mediante analítica descriptiva y diagnóstica.

La solución es completamente funcional con interfaz visual — no se limita a consola o notebooks.

---

## 2. Dataset

| Atributo | Detalle |
|---|---|
| Fuente | 4 archivos CSV (uno por tienda: 102, 103, 107, 110) |
| Formato | `fecha\|tienda\|cliente\|producto1 producto2 ...` |
| Transacciones totales | 1,108,951 |
| Periodo cubierto | 2013-01-01 → 2013-06-30 (6 meses) |
| Clientes únicos | 131,186 |
| Productos únicos | 449 |
| Categorías | 28 categorías activas (de 49 disponibles) |
| Unidades totales | 15,272,155 |

**Restricción del dataset:** no contiene precios. Todo el análisis se basa en volumen (cantidad de productos), frecuencia de compra y diversidad de categorías.

El dataset incluye dos archivos de referencia:
- `Categories.csv` — 49 categorías con su nombre
- `ProductCategory.csv` — mapeo de 112,010 productos a categorías

---

## 3. Arquitectura del Sistema

El sistema sigue una arquitectura de 4 capas desacopladas:

```
Dataset CSV
    │
    ▼
[ ETL — PySpark ]           app/etl/pipeline.py
    │  Limpieza, explosión de productos, joins con categorías,
    │  cálculo de 8 tablas agregadas
    ▼
[ Almacenamiento — SQLite ]  data/supermarket.db
    │  8 tablas: global_metrics, top_products, top_clients,
    │  category_stats, daily_sales, peak_days,
    │  features_cliente, customer_category
    ▼
[ Backend — FastAPI ]        app/api/main.py
    │  9 endpoints REST que sirven los datos agregados
    ▼
[ Dashboard — Streamlit ]    app/dashboard/app.py
       2 módulos visuales con descripciones e insights dinámicos
```

### Decisiones de diseño

- **PySpark en modo local:** permite procesar los 1.1M de registros de forma distribuida en particiones paralelas sin necesitar un clúster externo. Si el volumen crece, escala horizontalmente añadiendo nodos sin cambiar el código.
- **SQLite en lugar de PostgreSQL:** para el entorno local elimina la dependencia de Docker o servicios externos, manteniendo la misma interfaz SQL. La migración a PostgreSQL solo requiere cambiar la cadena de conexión.
- **FastAPI como capa intermedia:** desacopla el dashboard del almacenamiento. Streamlit consume la API vía HTTP igual que cualquier cliente externo, lo que permite reemplazar el frontend sin tocar la lógica de datos.
- **Streamlit para el frontend:** permite construir el dashboard interactivo completamente en Python, sin HTML/CSS/JS, con integración nativa con Plotly.

---

## 4. ETL — Pipeline PySpark

**Archivo:** `app/etl/pipeline.py`  
**Líneas de código:** 205

### Proceso

1. Carga los 4 archivos de transacciones con `SparkSession` en modo `local[*]`
2. Une los archivos en un único DataFrame distribuido
3. Explota la columna de productos (un string `"3 7 21"` → 3 filas individuales)
4. Realiza joins con `ProductCategory.csv` y `Categories.csv` para obtener el nombre de categoría por producto
5. Calcula 8 tablas agregadas y las persiste en SQLite

### Tablas generadas

| Tabla | Filas | Descripción |
|---|---|---|
| `global_metrics` | 1 | KPIs globales del dataset |
| `top_products` | 100 | Productos más vendidos por unidades |
| `top_clients` | 100 | Clientes con mayor volumen acumulado |
| `category_stats` | 29 | Unidades y transacciones por categoría |
| `daily_sales` | 724 | Ventas y transacciones por fecha y tienda |
| `peak_days` | 42 | Actividad por combinación mes × día de semana |
| `features_cliente` | 131,186 | Frecuencia, volumen, diversidad por cliente |
| `customer_category` | 1,113,502 | Unidades por cliente × categoría |

**Tiempo de ejecución:** ~4 minutos en hardware estándar.

---

## 5. API REST — FastAPI

**Archivo:** `app/api/main.py`  
**Líneas de código:** 121  
**Base URL:** `http://localhost:8000`  
**Documentación interactiva:** `http://localhost:8000/docs`

| Endpoint | Método | Descripción |
|---|---|---|
| `/api/metrics` | GET | KPIs globales |
| `/api/top-products` | GET | Top N productos (`?limit=10`) |
| `/api/top-clients` | GET | Top N clientes (`?limit=10`) |
| `/api/categories` | GET | Volumen por categoría |
| `/api/time-series` | GET | Serie diaria o semanal (`?granularity=daily\|weekly`) |
| `/api/time-series/store` | GET | Serie temporal desglosada por tienda |
| `/api/peak-days` | GET | Actividad por mes y día de semana |
| `/api/boxplot/category` | GET | Distribución por cliente y categoría |
| `/api/boxplot/store` | GET | Distribución diaria por tienda |
| `/api/heatmap` | GET | Matriz de correlación de variables del cliente |

---

## 6. Dashboard — Streamlit

**Archivo:** `app/dashboard/app.py`  
**Líneas de código:** 494  
**URL:** `http://localhost:8501`

### Módulo 1 — Resumen Ejecutivo

| Visualización | Tipo | Fuente |
|---|---|---|
| 5 KPI cards | Indicadores numéricos | `/api/metrics` |
| Top 10 Productos | Barras horizontales (azul) | `/api/top-products` |
| Top 10 Clientes | Barras horizontales (morado) | `/api/top-clients` |
| Días Pico de Compra | Heatmap mes × día semana | `/api/peak-days` |
| Categorías más Populares | Gráfico donut | `/api/categories` |

### Módulo 2 — Visualizaciones Analíticas

| Visualización | Tipo | Fuente |
|---|---|---|
| Serie de Tiempo | Línea diaria/semanal con tabs | `/api/time-series` |
| Desglose por Tienda | Líneas múltiples (expandible) | `/api/time-series/store` |
| Boxplot por Categoría | Box plot — top 12 | `/api/boxplot/category` |
| Boxplot por Tienda | Box plot — unidades diarias | `/api/boxplot/store` |
| Heatmap de Correlaciones | Mapa de calor 5×5 | `/api/heatmap` |

Cada visualización incluye:
- **Descripción** (texto en azul): qué muestra el gráfico y cómo leerlo
- **Insight dinámico** (cuadro con borde morado): análisis calculado desde los datos reales del dataset

---

## 7. Hallazgos principales

- El **Producto 5** es el más vendido con 601,052 unidades — más del doble que el décimo puesto (303,506).
- El **Cliente 336,296** acumula 4,073 unidades, muy por encima del promedio general de 116 unidades por cliente, sugiriendo compradores institucionales.
- **Tienda 103** tiene la mayor mediana de ventas diarias, mientras que **Tienda 110** es la de menor actividad.
- Los **lunes y sábados de junio** concentran los picos de transacciones según el heatmap mes × día.
- Las categorías **Verduras Raíz/Tubérculo y Bulbos** y **Carnes Procesadas al Vacío** lideran el volumen entre las categorías mapeadas (19.2% cada una).
- La correlación más fuerte entre variables del cliente es entre **Volumen Total** y **Productos Distintos** (r = 0.85), lo que indica que comprar más unidades y comprar más variedad van de la mano.
- La correlación baja entre **Tamaño de Canasta** y **Frecuencia** (r = 0.17) revela que visitar más el supermercado no implica llevar más productos por visita.

---

## 8. Estructura de archivos

```
ProyectoFinal/
├── app/
│   ├── etl/
│   │   └── pipeline.py          # ETL distribuido con PySpark
│   ├── api/
│   │   └── main.py              # API REST con FastAPI
│   └── dashboard/
│       └── app.py               # Dashboard interactivo con Streamlit
├── data/
│   └── supermarket.db           # Base de datos SQLite (generada por el ETL)
├── DataSet/
│   ├── Products/
│   │   ├── Categories.csv
│   │   └── ProductCategory.csv
│   └── Transactions/
│       ├── 102_Tran.csv
│       ├── 103_Tran.csv
│       ├── 107_Tran.csv
│       └── 110_Tran.csv
├── run_etl.sh
├── run_api.sh
├── run_dashboard.sh
├── requirements.txt
├── RESUMEN_TECNICO.md           # Este archivo
└── COMO_EJECUTAR.md
```

---

## 9. Pendiente — Próximas entregas

| Entrega | Fecha | Componentes |
|---|---|---|
| Código fuente + Informe técnico | 5 Jun 2026 | Código ejecutable + PDF/Markdown |
| Análisis Avanzado | 9–10 Jun 2026 | K-Means, FPGrowth, ingesta de nuevos datos |

### Análisis Avanzado planeado

**A. Segmentación de Clientes (K-Means — PySpark MLlib)**
- Variables: frecuencia, volumen total, productos distintos, categorías distintas
- Entrega: visualización de clusters + descripción de cada segmento

**B. Recomendador de Productos (FPGrowth — PySpark MLlib)**
- Dado un cliente: sugerir productos complementarios
- Dado un producto: recomendar productos que se compran juntos

**C. Ingesta de Nuevos Datos**
- Upload de CSV desde el dashboard
- Re-ejecución automática del pipeline ETL
- Actualización de todos los análisis sin reiniciar el sistema
