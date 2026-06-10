# Guía de Ejecución — Supermercado Analytics

---

## Requisitos previos

| Requisito | Versión mínima | Verificar con |
|---|---|---|
| Python | 3.10+ | `python3 --version` |
| Java (JDK) | 11+ | `java -version` |
| pip | cualquiera | `pip3 --version` |

> Java es necesario para PySpark. En Ubuntu/Debian: `sudo apt install default-jdk`

---

## Instalación de dependencias

Desde la carpeta raíz del proyecto:

```bash
pip3 install -r requirements.txt --break-system-packages
```

El archivo `requirements.txt` instala:

```
pyspark==3.5.1      # Motor de procesamiento distribuido
fastapi==0.111.0    # API REST
uvicorn             # Servidor ASGI para FastAPI
streamlit==1.35.0   # Dashboard interactivo
plotly==5.22.0      # Gráficos interactivos
pandas==2.2.2       # Manipulación de datos
numpy==1.26.4       # Cálculos numéricos
scipy==1.13.1       # Correlaciones estadísticas
sqlalchemy==2.0.30  # ORM para SQLite
requests==2.32.3    # Llamadas HTTP desde Streamlit a la API
```

---

## Ejecución paso a paso

### Paso 1 — ETL (solo la primera vez)

El ETL procesa el dataset y genera la base de datos SQLite. Solo es necesario ejecutarlo una vez, o cuando el dataset cambie.

```bash
bash run_etl.sh
```

**Tiempo estimado:** 3–5 minutos dependiendo del hardware.

**Qué hace:**
1. Lee los 4 archivos de transacciones con PySpark
2. Explota los productos de cada transacción (una fila por producto)
3. Une con los archivos de categorías
4. Calcula 8 tablas de métricas agregadas
5. Guarda todo en `data/supermarket.db`

**Salida esperada:**
```
Iniciando ETL con PySpark...
Cargando datos de referencia...
Construyendo DataFrame de transacciones (modo lazy)...
Calculando metricas globales...
  ✓ global_metrics: 1 filas
  ✓ top_products: 100 filas
  ✓ top_clients: 100 filas
  ✓ category_stats: 29 filas
  ✓ daily_sales: 724 filas
  ✓ peak_days: 42 filas
  ✓ features_cliente: 131,186 filas
  ✓ customer_category: 1,113,502 filas
ETL completado.
```

> Si el archivo `data/supermarket.db` ya existe, no es necesario re-ejecutar el ETL.

---

### Paso 2 — API REST

Abre una terminal y ejecuta:

```bash
bash run_api.sh
```

**Salida esperada:**
```
=== FastAPI en http://localhost:8000 ===
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

Deja esta terminal abierta mientras usas el sistema.

---

### Paso 3 — Dashboard

Abre **otra terminal** y ejecuta:

```bash
bash run_dashboard.sh
```

**Salida esperada:**
```
=== Streamlit en http://localhost:8501 ===
  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

Abre el navegador en **http://localhost:8501**.

---

## Estructura de terminales

Para que el sistema funcione necesitas **2 terminales abiertas simultáneamente**:

```
Terminal 1                          Terminal 2
──────────────────────────────      ──────────────────────────────
$ bash run_api.sh                   $ bash run_dashboard.sh
  → API corriendo en :8000            → Dashboard en :8501
  (dejar abierta)                     (dejar abierta)
```

---

## Puertos utilizados

| Servicio | Puerto | URL |
|---|---|---|
| FastAPI | 8000 | http://localhost:8000 |
| Streamlit | 8501 | http://localhost:8501 |
| Swagger UI (docs) | 8000 | http://localhost:8000/docs |

---

## Solución de problemas frecuentes

### "Address already in use" al iniciar la API o el dashboard

El puerto ya está ocupado por una sesión anterior. Libéralo con:

```bash
# Liberar puerto 8000 (API)
kill $(lsof -t -i:8000)

# Liberar puerto 8501 (Streamlit)
kill $(lsof -t -i:8501)
```

Luego vuelve a ejecutar el script correspondiente.

---

### El dashboard muestra "Error conectando a la API"

La API no está corriendo. Verifica que `bash run_api.sh` esté activo en otra terminal antes de abrir el dashboard.

---

### El ETL falla con "Java heap space" o "OutOfMemoryError"

PySpark necesita memoria suficiente. El pipeline está diseñado para no materializar las tablas crudas en memoria, pero si el equipo tiene poca RAM puedes reducir los workers:

En `app/etl/pipeline.py`, cambia `local[*]` por `local[2]` para limitar a 2 núcleos:

```python
.master("local[2]")
```

---

### Los gráficos no aparecen o aparecen vacíos

1. Verifica que el ETL se ejecutó correctamente y que `data/supermarket.db` existe
2. Verifica que la API responde: abre http://localhost:8000/api/metrics en el navegador
3. Si la API responde pero el dashboard no, espera 60 segundos para que el cache de Streamlit expire y recarga la página

---

### Streamlit pide un email al iniciar

Presiona **Enter** para saltarlo. Es un prompt opcional de telemetría.

Para desactivarlo permanentemente:

```bash
mkdir -p ~/.streamlit
echo '[browser]
gatherUsageStats = false' >> ~/.streamlit/config.toml
```

---

## Verificar que todo funciona

Con la API corriendo, prueba estos endpoints desde el navegador o con curl:

```bash
# Métricas globales
curl http://localhost:8000/api/metrics

# Top 10 productos
curl http://localhost:8000/api/top-products

# Serie de tiempo diaria
curl "http://localhost:8000/api/time-series?granularity=daily"

# Documentación interactiva (Swagger)
# Abrir en el navegador: http://localhost:8000/docs
```

---

## Estructura de archivos del proyecto

```
ProyectoFinal/
├── app/
│   ├── etl/
│   │   └── pipeline.py      # ETL con PySpark — leer y procesar el dataset
│   ├── api/
│   │   └── main.py          # API REST con FastAPI — servir los datos
│   └── dashboard/
│       └── app.py           # Dashboard con Streamlit — visualizar
├── data/
│   └── supermarket.db       # Base de datos SQLite (generada por el ETL)
├── DataSet/
│   ├── Products/            # Categorías y mapeo producto → categoría
│   └── Transactions/        # Archivos de transacciones por tienda
├── run_etl.sh               # Script para ejecutar el ETL
├── run_api.sh               # Script para iniciar la API
├── run_dashboard.sh         # Script para iniciar el dashboard
├── requirements.txt         # Dependencias de Python
├── RESUMEN_TECNICO.md       # Descripción técnica del sistema
└── COMO_EJECUTAR.md         # Este archivo
```

---

## Referencia rápida

```bash
# 1. Instalar dependencias (una sola vez)
pip3 install -r requirements.txt --break-system-packages

# 2. Generar la base de datos (una sola vez o cuando cambien los datos)
bash run_etl.sh

# 3. Iniciar API (Terminal 1)
bash run_api.sh

# 4. Iniciar dashboard (Terminal 2)
bash run_dashboard.sh

# 5. Abrir en el navegador
#    Dashboard: http://localhost:8501
#    API docs:  http://localhost:8000/docs
```
