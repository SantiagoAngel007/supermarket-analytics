"""
Dashboard — Streamlit
Módulos: Resumen Ejecutivo + Visualizaciones Analíticas
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

API = "http://localhost:8000"

st.set_page_config(
    page_title="Supermercado Analytics",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.metric-card {
    background: #f8fafc; border: 1px solid #e2e8f0;
    border-radius: 12px; padding: 20px 24px; text-align: center;
}
.metric-value { font-size: 2rem; font-weight: 800; color: #0f172a; }
.metric-label { font-size: 0.85rem; color: #64748b; margin-top: 4px; }
.chart-desc {
    font-size: 0.88rem; color: #475569; margin-bottom: 8px; line-height: 1.5;
}
.insight-box {
    background: #f1f5f9; border-left: 3px solid #6366F1;
    border-radius: 0 8px 8px 0; padding: 10px 16px;
    font-size: 0.85rem; color: #334155; margin-top: 8px; line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=60)
def fetch(endpoint: str) -> dict | list:
    try:
        r = requests.get(f"{API}{endpoint}", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"Error conectando a la API ({endpoint}): {e}")
        return {}


def fmt(n) -> str:
    if n is None:
        return "—"
    n = float(n)
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return f"{n:,.0f}"


def desc(text: str):
    st.markdown(f'<div class="chart-desc">{text}</div>', unsafe_allow_html=True)


def insight(text: str):
    st.markdown(f'<div class="insight-box">{text}</div>', unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("Supermercado Analytics")
    st.caption("Universidad ICESI · Sistemas Distribuidos")
    st.divider()
    page = st.radio(
        "Modulo",
        ["Resumen Ejecutivo", "Visualizaciones Analiticas", "Analisis Avanzado", "Ingesta de Datos"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Stack: PySpark · FastAPI · SQLite · Streamlit")


# ══════════════════════════════════════════════════════════════════════════════
# MODULO 1 — RESUMEN EJECUTIVO
# ══════════════════════════════════════════════════════════════════════════════

if page == "Resumen Ejecutivo":
    st.title("Resumen Ejecutivo")
    st.caption("Indicadores clave sobre el volumen, alcance y actividad del supermercado a partir del dataset de transacciones.")

    # KPIs
    metrics = fetch("/api/metrics")
    if metrics:
        c1, c2, c3, c4, c5 = st.columns(5)
        cards = [
            (c1, fmt(metrics.get("total_units")),        "Total Unidades Vendidas"),
            (c2, fmt(metrics.get("total_transactions")), "Total Transacciones"),
            (c3, fmt(metrics.get("total_clients")),      "Clientes Unicos"),
            (c4, fmt(metrics.get("total_products")),     "Productos Unicos"),
            (c5, fmt(metrics.get("total_categories")),   "Categorias"),
        ]
        for col, val, label in cards:
            with col:
                st.markdown(f"""
                <div class="metric-card">
                  <div class="metric-value">{val}</div>
                  <div class="metric-label">{label}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        insight(
            f"El dataset cubre <strong>{fmt(metrics.get('total_transactions'))}</strong> transacciones "
            f"generadas por <strong>{fmt(metrics.get('total_clients'))}</strong> clientes distintos, "
            f"con un catálogo de <strong>{fmt(metrics.get('total_products'))}</strong> productos "
            f"distribuidos en <strong>{fmt(metrics.get('total_categories'))}</strong> categorías. "
            f"El volumen total acumulado es de <strong>{fmt(metrics.get('total_units'))}</strong> unidades, "
            f"lo que equivale a un promedio de aproximadamente "
            f"<strong>{fmt(float(metrics.get('total_units', 0)) / max(float(metrics.get('total_transactions', 1)), 1))}</strong> "
            f"unidades por transacción."
        )

    st.divider()

    # Top 10 productos + Top 10 clientes
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Top 10 Productos por Volumen")
        desc("Productos con mayor número de unidades vendidas en el periodo. "
             "Cada barra representa el total de unidades de ese producto sumado en todas las tiendas y transacciones.")
        data = fetch("/api/top-products")
        if data:
            df = pd.DataFrame(data)
            df["product_id"] = "Producto " + df["product_id"].astype(str)
            fig = px.bar(
                df.sort_values("total_units"),
                x="total_units", y="product_id",
                orientation="h",
                labels={"total_units": "Unidades vendidas", "product_id": "Producto"},
                color="total_units",
                color_continuous_scale="Blues",
            )
            fig.update_layout(
                showlegend=False, coloraxis_showscale=False,
                margin=dict(l=0, r=0, t=10, b=0), height=340,
            )
            st.plotly_chart(fig, use_container_width=True)
            if data:
                top = data[0]
                insight(
                    f"El producto <strong>{top['product_id']}</strong> es el mas vendido con "
                    f"<strong>{fmt(top['total_units'])}</strong> unidades. La diferencia entre el primero "
                    f"y el décimo puesto es de <strong>{fmt(data[0]['total_units'] - data[9]['total_units'])}</strong> unidades, "
                    f"lo que indica una demanda concentrada en pocos productos de alta rotación."
                )

    with col_right:
        st.subheader("Top 10 Clientes por Volumen")
        desc("Clientes con mayor cantidad de unidades compradas en total. "
             "Permite identificar los compradores de mayor valor según volumen acumulado.")
        data = fetch("/api/top-clients")
        if data:
            df = pd.DataFrame(data)
            df["customer_id"] = "Cliente " + df["customer_id"].astype(str)
            fig = px.bar(
                df.sort_values("total_units"),
                x="total_units", y="customer_id",
                orientation="h",
                labels={"total_units": "Unidades compradas", "customer_id": "Cliente"},
                color="total_units",
                color_continuous_scale="Purples",
            )
            fig.update_layout(
                showlegend=False, coloraxis_showscale=False,
                margin=dict(l=0, r=0, t=10, b=0), height=340,
            )
            st.plotly_chart(fig, use_container_width=True)
            if data:
                top = data[0]
                avg_all = float(metrics.get("total_units", 0)) / max(float(metrics.get("total_clients", 1)), 1)
                insight(
                    f"El cliente mas activo acumuló <strong>{fmt(top['total_units'])}</strong> unidades, "
                    f"muy por encima del promedio general de <strong>{fmt(avg_all)}</strong> unidades por cliente. "
                    f"Esto sugiere la existencia de un segmento pequeño de clientes de altísima frecuencia "
                    f"(posiblemente compradores institucionales o revendedores)."
                )

    st.divider()

    # Días pico + Categorías
    col_left2, col_right2 = st.columns(2)

    with col_left2:
        st.subheader("Dias Pico de Compra")
        desc("Mapa de calor que cruza el mes del año con el día de la semana. "
             "La intensidad del color indica el número de transacciones registradas en esa combinación. "
             "Los colores más oscuros representan mayor actividad.")
        data = fetch("/api/peak-days")
        if data:
            df = pd.DataFrame(data)
            df["weekday"] = df["weekday"].astype(int)
            day_names = {1: "Lun", 2: "Mar", 3: "Mie", 4: "Jue", 5: "Vie", 6: "Sab", 7: "Dom"}
            month_names = {
                "01": "Ene", "02": "Feb", "03": "Mar", "04": "Abr",
                "05": "May", "06": "Jun", "07": "Jul", "08": "Ago",
                "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dic",
            }
            df["day_name"]   = df["weekday"].map(day_names)
            df["month_name"] = df["month"].map(month_names)
            pivot = df.pivot_table(index="month_name", columns="day_name",
                                   values="total_transactions", aggfunc="sum")
            month_order = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"]
            day_order   = ["Lun","Mar","Mie","Jue","Vie","Sab","Dom"]
            pivot = pivot.reindex(
                [m for m in month_order if m in pivot.index], axis=0
            ).reindex(
                [d for d in day_order if d in pivot.columns], axis=1
            )
            fig = px.imshow(
                pivot,
                labels=dict(x="Dia de la semana", y="Mes", color="Transacciones"),
                color_continuous_scale="YlOrRd",
                aspect="auto",
            )
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=320)
            st.plotly_chart(fig, use_container_width=True)

            # Encontrar el día y mes pico
            if not pivot.empty:
                max_val = pivot.max().max()
                max_pos = pivot.stack().idxmax()
                insight(
                    f"El pico maximo de actividad se registra en <strong>{max_pos[0]}</strong> los días "
                    f"<strong>{max_pos[1]}</strong> con <strong>{fmt(max_val)}</strong> transacciones. "
                    f"El patrón general muestra mayor actividad entre semana (lunes a viernes) "
                    f"con un incremento progresivo del volumen a lo largo del periodo analizado."
                )

    with col_right2:
        st.subheader("Categorias mas Populares")
        desc("Distribución del volumen total de unidades vendidas por categoría de producto. "
             "Muestra qué segmentos del negocio concentran la mayor demanda.")
        data = fetch("/api/categories")
        if data:
            df = pd.DataFrame(data)
            df = df[df["category_name"].notna() & (df["category_name"] != "null")].head(10)
            fig = px.pie(
                df,
                values="total_units",
                names="category_name",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set3,
            )
            fig.update_traces(textposition="inside", textinfo="percent+label")
            fig.update_layout(
                showlegend=False,
                margin=dict(l=0, r=0, t=10, b=0), height=320,
            )
            st.plotly_chart(fig, use_container_width=True)
            if len(df) >= 2:
                top1 = df.iloc[0]
                top2 = df.iloc[1]
                total_cat = df["total_units"].sum()
                top2_pct = round(100 * (top1["total_units"] + top2["total_units"]) / total_cat)
                insight(
                    f"Las dos categorias lideres — <strong>{top1['category_name']}</strong> y "
                    f"<strong>{top2['category_name']}</strong> — concentran el <strong>{top2_pct}%</strong> "
                    f"del volumen total entre las categorías mapeadas. "
                    f"Esto refleja que el supermercado tiene una orientación fuerte hacia productos "
                    f"frescos y procesados de consumo diario."
                )


# ══════════════════════════════════════════════════════════════════════════════
# MODULO 2 — VISUALIZACIONES ANALITICAS
# ══════════════════════════════════════════════════════════════════════════════

else:
    st.title("Visualizaciones Analiticas")
    st.caption("Análisis gráfico de la estructura y el comportamiento temporal de las transacciones.")

    # ── Serie de tiempo ───────────────────────────────────────────────────────
    st.subheader("Serie de Tiempo — Evolucion de Ventas")
    desc("Muestra la evolución diaria o semanal del volumen de ventas y el número de transacciones. "
         "Permite identificar tendencias, estacionalidad y periodos atípicos a lo largo del tiempo.")

    granularity = st.radio(
        "Granularidad", ["Diaria", "Semanal"],
        horizontal=True, label_visibility="collapsed"
    )
    gran_key = "weekly" if granularity == "Semanal" else "daily"

    data = fetch(f"/api/time-series?granularity={gran_key}")
    if data:
        df = pd.DataFrame(data)
        if gran_key == "daily":
            df["period"] = pd.to_datetime(df["period"].str[:10])
        # semanal: mantener como string (formato "2013-W01") — no parseable por pandas

        tab1, tab2 = st.tabs(["Unidades Vendidas", "Transacciones"])

        with tab1:
            fig = px.line(
                df, x="period", y="total_units",
                labels={"period": "Fecha", "total_units": "Unidades vendidas"},
                color_discrete_sequence=["#6366F1"],
            )
            fig.update_traces(line_width=1.5)
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=300)
            st.plotly_chart(fig, use_container_width=True)

        with tab2:
            fig = px.line(
                df, x="period", y="total_transactions",
                labels={"period": "Fecha", "total_transactions": "Transacciones"},
                color_discrete_sequence=["#10B981"],
            )
            fig.update_traces(line_width=1.5)
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=300)
            st.plotly_chart(fig, use_container_width=True)

        # Calcular insight dinámico
        df_sorted = df.sort_values("total_units")
        min_row = df_sorted.iloc[0]
        max_row = df_sorted.iloc[-1]
        fmt_period = lambda p: p.strftime('%d %b %Y') if hasattr(p, 'strftime') else str(p)
        insight(
            f"El periodo analizado va de <strong>{fmt_period(df['period'].min())}</strong> a "
            f"<strong>{fmt_period(df['period'].max())}</strong>. "
            f"El periodo de mayor volumen fue <strong>{fmt_period(max_row['period'])}</strong> "
            f"con <strong>{fmt(max_row['total_units'])}</strong> unidades. "
            f"El periodo de menor actividad fue <strong>{fmt_period(min_row['period'])}</strong> "
            f"con <strong>{fmt(min_row['total_units'])}</strong> unidades. "
            f"La serie muestra una variación cíclica consistente, indicativa de patrones "
            f"de compra regulares vinculados al día de la semana."
        )

    with st.expander("Ver desglose por tienda"):
        desc("Comparación de la evolución de ventas entre las cuatro tiendas del dataset (102, 103, 107, 110). "
             "Permite detectar si una tienda tiene comportamiento atípico respecto a las demás.")
        data_s = fetch("/api/time-series/store")
        if data_s:
            df_s = pd.DataFrame(data_s)
            df_s["date"] = pd.to_datetime(df_s["date"])
            df_s["store_id"] = "Tienda " + df_s["store_id"].astype(str)
            fig = px.line(
                df_s, x="date", y="total_units",
                color="store_id",
                labels={"date": "Fecha", "total_units": "Unidades", "store_id": "Tienda"},
                color_discrete_sequence=px.colors.qualitative.Set1,
            )
            fig.update_traces(line_width=1.2)
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=280)
            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Boxplot ───────────────────────────────────────────────────────────────
    st.subheader("Boxplot — Distribucion de Compras por Cliente")
    desc("El boxplot muestra la distribución estadística del volumen de compra por cliente dentro de cada grupo. "
         "La caja central representa el 50% central de los datos (Q1–Q3), la línea interior es la mediana, "
         "y los puntos fuera de los bigotes son clientes con comportamiento atípico (outliers).")

    box_col1, box_col2 = st.columns(2)

    with box_col1:
        st.markdown("**Por Categoria — Top 12**")
        desc("Volumen total de unidades compradas por cliente, agrupado por las 12 categorías de mayor demanda. "
             "Categorías con cajas más altas tienen mayor dispersión en el comportamiento de sus compradores.")
        data_b = fetch("/api/boxplot/category")
        if data_b:
            df_b = pd.DataFrame(data_b)
            df_b = df_b[df_b["category_name"].notna() & (df_b["category_name"] != "null")]
            top_cats = (
                df_b.groupby("category_name")["total_units"]
                .sum().nlargest(12).index.tolist()
            )
            df_b = df_b[df_b["category_name"].isin(top_cats)]
            fig = px.box(
                df_b, x="category_name", y="total_units",
                labels={"category_name": "Categoria", "total_units": "Unidades / cliente"},
                color="category_name",
                color_discrete_sequence=px.colors.qualitative.Pastel,
            )
            fig.update_layout(
                showlegend=False,
                xaxis_tickangle=-40,
                margin=dict(l=0, r=0, t=10, b=80),
                height=400,
            )
            st.plotly_chart(fig, use_container_width=True)
            medians = df_b.groupby("category_name")["total_units"].median().sort_values(ascending=False)
            top_med = medians.index[0]
            insight(
                f"La categoría con mayor mediana de consumo por cliente es <strong>{top_med}</strong>. "
                f"La presencia de outliers en la mayoría de categorías indica que existe un subgrupo "
                f"de clientes con volúmenes de compra muy superiores al típico, posiblemente compradores "
                f"frecuentes o con necesidades especiales en esa categoría."
            )

    with box_col2:
        st.markdown("**Por Tienda — Unidades Diarias**")
        desc("Distribución del volumen diario de ventas en cada tienda. "
             "Permite comparar la estabilidad operativa entre sucursales e identificar "
             "si alguna tiene mayor variabilidad o días extremos.")
        data_bs = fetch("/api/boxplot/store")
        if data_bs:
            df_bs = pd.DataFrame(data_bs)
            df_bs["store_id"] = "Tienda " + df_bs["store_id"].astype(str)
            fig = px.box(
                df_bs, x="store_id", y="total_units",
                labels={"store_id": "Tienda", "total_units": "Unidades / dia"},
                color="store_id",
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig.update_layout(
                showlegend=False,
                margin=dict(l=0, r=0, t=10, b=0),
                height=400,
            )
            st.plotly_chart(fig, use_container_width=True)
            medians_s = df_bs.groupby("store_id")["total_units"].median().sort_values(ascending=False)
            top_store = medians_s.index[0]
            low_store = medians_s.index[-1]
            insight(
                f"<strong>{top_store}</strong> es la tienda con mayor mediana de unidades diarias, "
                f"mientras que <strong>{low_store}</strong> registra la menor. "
                f"Las tiendas con cajas más anchas tienen mayor variabilidad entre días, "
                f"lo que puede reflejar diferencias en afluencia según el día de la semana "
                f"o eventos locales."
            )

    st.divider()

    # ── Heatmap de correlaciones ───────────────────────────────────────────────
    st.subheader("Heatmap — Correlacion entre Variables del Cliente")
    desc(
        "Matriz de correlación de Pearson entre cinco variables de comportamiento calculadas por cliente: "
        "frecuencia de visitas, volumen total de unidades compradas, número de productos distintos, "
        "número de categorías distintas y tamaño promedio de la canasta por visita. "
        "Valores cercanos a 1 (azul oscuro) indican correlación positiva fuerte; "
        "cercanos a -1 (rojo) indican correlación negativa; cercanos a 0 indican independencia."
    )

    data_h = fetch("/api/heatmap")
    if data_h and "matrix" in data_h:
        cols_raw = data_h["columns"]
        label_map = {
            "frequency":           "Frecuencia",
            "total_volume":        "Volumen Total",
            "distinct_products":   "Prod. Distintos",
            "distinct_categories": "Cat. Distintas",
            "avg_basket_size":     "Tamanio Canasta",
        }
        labels = [label_map.get(c, c) for c in cols_raw]
        matrix = np.array(data_h["matrix"])

        fig = go.Figure(data=go.Heatmap(
            z=matrix,
            x=labels,
            y=labels,
            colorscale="RdBu",
            zmid=0,
            zmin=-1, zmax=1,
            text=np.round(matrix, 2),
            texttemplate="%{text}",
            textfont={"size": 13},
        ))
        fig.update_layout(
            margin=dict(l=0, r=0, t=10, b=0),
            height=420,
        )
        st.plotly_chart(fig, use_container_width=True)

        # Encontrar correlación más fuerte fuera de la diagonal
        mat = matrix.copy()
        np.fill_diagonal(mat, 0)
        idx = np.unravel_index(np.argmax(np.abs(mat)), mat.shape)
        strongest_val = round(mat[idx], 2)
        strongest_pair = (labels[idx[0]], labels[idx[1]])

        insight(
            f"La correlación mas fuerte entre variables distintas es entre "
            f"<strong>{strongest_pair[0]}</strong> y <strong>{strongest_pair[1]}</strong> "
            f"(r = <strong>{strongest_val}</strong>), lo que indica que ambas variables "
            f"crecen juntas de forma casi proporcional. "
            f"La correlación baja entre <strong>Tamanio Canasta</strong> y <strong>Frecuencia</strong> "
            f"sugiere que los clientes que compran con más frecuencia no necesariamente llevan "
            f"más productos por visita — son dos dimensiones independientes del comportamiento de compra. "
            f"Estas variables serán usadas como entrada para la segmentación K-Means."
        )


# ══════════════════════════════════════════════════════════════════════════════
# MODULO 3 — ANÁLISIS AVANZADO (K-Means + FPGrowth)
# ══════════════════════════════════════════════════════════════════════════════

if page == "Analisis Avanzado":
    st.title("Analisis Avanzado")
    st.caption(
        "Segmentacion de clientes con K-Means (PySpark MLlib) y "
        "reglas de asociacion con FPGrowth (PySpark MLlib)."
    )

    # ── K-Means ────────────────────────────────────────────────────────────────
    st.header("Segmentacion de Clientes — K-Means")

    desc(
        "K-Means agrupa los 131,186 clientes en 4 segmentos usando 4 variables: "
        "frecuencia de visitas, volumen total de compra, productos distintos y categorias distintas. "
        "Las variables fueron normalizadas con StandardScaler antes del entrenamiento. "
        f"Silhouette score: 0.61 (1.0 = clusters perfectos, 0.0 = aleatorio)."
    )

    data_seg = fetch("/api/segments")
    if data_seg:
        df_seg = pd.DataFrame(data_seg)

        # Cards de segmentos
        cols = st.columns(4)
        colors = ["#6366F1", "#10B981", "#F59E0B", "#EF4444"]
        icons  = ["", "", "", ""]
        for i, (col, row) in enumerate(zip(cols, df_seg.itertuples())):
            with col:
                st.markdown(f"""
                <div class="metric-card" style="border-left: 4px solid {colors[i]};">
                  <div style="font-size:1.5rem;">{icons[i]}</div>
                  <div style="font-weight:700; font-size:0.95rem; margin: 6px 0;">{row.cluster_label}</div>
                  <div class="metric-value" style="font-size:1.5rem;">{fmt(row.count)}</div>
                  <div class="metric-label">clientes</div>
                  <div style="margin-top:8px; font-size:0.8rem; color:#475569;">
                    Freq. media: <strong>{row.avg_frequency}</strong><br>
                    Volumen medio: <strong>{fmt(row.avg_volume)}</strong><br>
                    Prod. distintos: <strong>{row.avg_distinct_products}</strong>
                  </div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Scatter plot frecuencia vs volumen por cluster
        st.subheader("Distribucion de Clientes por Segmento")
        desc(
            "Muestra de 3,000 clientes posicionados segun su frecuencia de visitas (eje X) "
            "y su volumen total de compra (eje Y). El color indica el cluster asignado por K-Means."
        )

        data_sc = fetch("/api/segments/scatter?limit=3000")
        if data_sc:
            df_sc = pd.DataFrame(data_sc)
            color_map = {
                "Comprador VIP / Institucional": "#6366F1",
                "Comprador Frecuente":           "#10B981",
                "Comprador Regular":             "#F59E0B",
                "Comprador Ocasional":           "#EF4444",
            }
            fig = px.scatter(
                df_sc,
                x="frequency",
                y="total_volume",
                color="cluster_label",
                color_discrete_map=color_map,
                hover_data=["customer_id", "distinct_products", "distinct_categories"],
                labels={
                    "frequency":    "Frecuencia (visitas)",
                    "total_volume": "Volumen Total (unidades)",
                    "cluster_label": "Segmento",
                },
                opacity=0.55,
                height=460,
            )
            fig.update_traces(marker=dict(size=4))
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), legend_title_text="Segmento")
            st.plotly_chart(fig, use_container_width=True)

            insight(
                f"<strong>Comprador Ocasional ({fmt(df_seg[df_seg.cluster_label=='Comprador Ocasional']['count'].iloc[0])} clientes)</strong>: "
                f"baja frecuencia y volumen reducido. Representa el segmento más grande. "
                f"Son clientes esporadicos que compran pocas unidades por visita. "
                f"<br><strong>Comprador Regular ({fmt(df_seg[df_seg.cluster_label=='Comprador Regular']['count'].iloc[0])} clientes)</strong>: "
                f"frecuencia e interaccion moderadas. Base principal de clientes fieles. "
                f"<br><strong>Comprador Frecuente ({fmt(df_seg[df_seg.cluster_label=='Comprador Frecuente']['count'].iloc[0])} clientes)</strong>: "
                f"alta frecuencia y volumen significativo. Alta diversidad de productos. "
                f"<br><strong>Comprador VIP / Institucional ({fmt(df_seg[df_seg.cluster_label=='Comprador VIP / Institucional']['count'].iloc[0])} clientes)</strong>: "
                f"frecuencia y volumen muy superiores al promedio. Probablemente compradores institucionales "
                f"(restaurantes, revendedores). Aunque son pocos, concentran el mayor volumen individual."
            )

        # Tabla detallada
        st.subheader("Perfil Detallado de Segmentos")
        display_cols = {
            "cluster_label":          "Segmento",
            "count":                  "Clientes",
            "avg_frequency":          "Freq. Media",
            "avg_volume":             "Volumen Medio",
            "avg_distinct_products":  "Prod. Distintos",
            "avg_distinct_categories":"Categ. Distintas",
            "silhouette_score":       "Silhouette",
        }
        df_display = df_seg[list(display_cols.keys())].rename(columns=display_cols)
        st.dataframe(df_display, use_container_width=True, hide_index=True)

    st.divider()

    # ── FPGrowth ────────────────────────────────────────────────────────────────
    st.header("Reglas de Asociacion — FPGrowth")

    desc(
        "FPGrowth encuentra patrones de co-compra en las 1,108,987 transacciones. "
        "Soporte minimo: 5% (patron debe aparecer en al menos 55,449 transacciones). "
        "Confianza minima: 30% (si se compra el antecedente, hay 30%+ de probabilidad de comprar el consecuente). "
        "Se generaron 843 reglas de asociacion."
    )

    # Top reglas
    st.subheader("Top 20 Reglas por Confianza")
    data_rules = fetch("/api/recommendations/top?limit=20")
    if data_rules:
        rules_display = []
        for r in data_rules:
            rules_display.append({
                "Si compra...":        " + ".join([f"Prod.{p}" for p in r["antecedent"]]),
                "Tambien compra...":   " + ".join([f"Prod.{p}" for p in r["consequent"]]),
                "Confianza":           f"{r['confidence']*100:.1f}%",
                "Lift":                f"{r['lift']:.2f}x",
                "Soporte":             f"{r['support']*100:.2f}%",
            })
        st.dataframe(pd.DataFrame(rules_display), use_container_width=True, hide_index=True)

        best = data_rules[0]
        insight(
            f"La regla de mayor confianza es: quien compra "
            f"<strong>{' + '.join([f'Prod.{p}' for p in best['antecedent']])}</strong> "
            f"tambien compra <strong>{' + '.join([f'Prod.{p}' for p in best['consequent']])}</strong> "
            f"con una confianza del <strong>{best['confidence']*100:.1f}%</strong> y un lift de "
            f"<strong>{best['lift']:.2f}x</strong> sobre la probabilidad base. "
            f"Un lift > 1 confirma que la asociacion no es aleatoria — estos productos se compran "
            f"juntos con mucha mayor frecuencia de la que se esperaria por azar."
        )

    # Buscador por producto
    st.subheader("Recomendaciones por Producto")
    desc("Ingresa un ID de producto para ver los productos que se suelen comprar junto a el.")
    product_input = st.text_input("ID del producto (ej: 3, 7, 20)", value="3")
    if product_input.strip():
        data_rec = fetch(f"/api/recommendations/{product_input.strip()}")
        if data_rec:
            rec_display = []
            for r in data_rec:
                rec_display.append({
                    "Antecedente":   " + ".join([f"Prod.{p}" for p in r["antecedent"]]),
                    "Consecuente":   " + ".join([f"Prod.{p}" for p in r["consequent"]]),
                    "Confianza":     f"{r['confidence']*100:.1f}%",
                    "Lift":          f"{r['lift']:.2f}x",
                })
            st.dataframe(pd.DataFrame(rec_display), use_container_width=True, hide_index=True)
        else:
            st.info(f"No hay reglas con Producto {product_input} como antecedente con el soporte actual.")

    st.divider()

    # ── Recomendaciones por cliente ────────────────────────────────────────────
    st.subheader("Recomendaciones Personalizadas por Cliente")
    desc(
        "Dado un ID de cliente, el sistema busca en su historial de compras los productos que ya adquirio "
        "y aplica las reglas de asociacion para recomendar productos que aun no ha comprado, "
        "ordenados por confianza. Cada recomendacion explica que productos del historial la dispararon."
    )

    client_input = st.text_input("ID del cliente (ej: 530, 1508, 336296)", value="530")
    if client_input.strip():
        try:
            cid = int(client_input.strip())
        except ValueError:
            st.warning("El ID del cliente debe ser un numero entero.")
            cid = None

        if cid:
            data_client = fetch(f"/api/recommendations/client/{cid}")

            if isinstance(data_client, dict) and "recommendations" in data_client:
                col_info, col_spacer = st.columns([1, 2])
                with col_info:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">Cliente</div>
                        <div class="metric-value" style="font-size:1.4rem;">{cid}</div>
                        <div style="margin-top:8px; font-size:0.85rem; color:#475569;">
                            Productos comprados: <strong>{data_client['products_bought']}</strong><br>
                            Recomendaciones: <strong>{len(data_client['recommendations'])}</strong>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                recs = data_client["recommendations"]
                if recs:
                    rec_display = []
                    for r in recs:
                        rec_display.append({
                            "Producto recomendado":  " + ".join([f"Prod.{p}" for p in r["recommended_products"]]),
                            "Porque compro":         " + ".join([f"Prod.{p}" for p in r["because_you_bought"]]),
                            "Confianza":             f"{r['confidence']*100:.1f}%",
                            "Lift":                  f"{r['lift']:.2f}x",
                            "Soporte":               f"{r['support']*100:.2f}%",
                        })
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.dataframe(pd.DataFrame(rec_display), use_container_width=True, hide_index=True)

                    best = recs[0]
                    insight(
                        f"Para el cliente <strong>{cid}</strong> (historial de <strong>{data_client['products_bought']}</strong> productos distintos), "
                        f"la recomendacion principal es <strong>Prod.{' + Prod.'.join(best['recommended_products'])}</strong> "
                        f"basada en que ya compro <strong>Prod.{' + Prod.'.join(best['because_you_bought'])}</strong>. "
                        f"Confianza: <strong>{best['confidence']*100:.1f}%</strong> · "
                        f"Lift: <strong>{best['lift']:.2f}x</strong>. "
                        f"Clientes con mas productos en su historial reciben recomendaciones de mayor calidad."
                    )
                else:
                    st.info(
                        f"El cliente {cid} no tiene suficiente historial para generar recomendaciones "
                        f"con las reglas actuales (soporte minimo 5%)."
                    )


# ══════════════════════════════════════════════════════════════════════════════
# MODULO 4 — INGESTA DE NUEVOS DATOS
# ══════════════════════════════════════════════════════════════════════════════

if page == "Ingesta de Datos":
    st.title("Ingesta de Nuevos Datos")
    st.caption(
        "Carga un nuevo archivo CSV de transacciones. El sistema re-ejecuta automaticamente "
        "el ETL (PySpark), recalcula las tablas, y re-entrena K-Means y FPGrowth."
    )

    desc(
        "Formato esperado del CSV (separador |, sin encabezado): "
        "<code>fecha | tienda_id | cliente_id | prod1 prod2 prod3 ...</code>"
    )

    st.markdown("**Ejemplo de fila valida:**")
    st.code("2013-07-15|102|530|3 7 20 45", language="text")

    st.divider()

    uploaded_file = st.file_uploader(
        "Selecciona el archivo CSV de nuevas transacciones",
        type=["csv"],
        help="Mismo formato que los archivos originales: fecha|tienda|cliente|productos separados por espacio",
    )

    if uploaded_file is not None:
        preview_bytes = uploaded_file.read()
        uploaded_file.seek(0)

        lines = preview_bytes.decode("utf-8", errors="ignore").splitlines()
        st.markdown(f"**Archivo:** `{uploaded_file.name}` · **{len(lines):,} filas**")
        with st.expander("Vista previa (primeras 5 filas)"):
            for line in lines[:5]:
                st.code(line, language="text")

        col_btn, col_status = st.columns([1, 2])
        with col_btn:
            if st.button("Cargar y re-entrenar modelos", type="primary", use_container_width=True):
                try:
                    r = requests.post(
                        f"{API}/api/upload",
                        files={"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")},
                        timeout=15,
                    )
                    if r.status_code == 200:
                        st.success("Pipeline iniciado. Monitorea el estado abajo.")
                        st.rerun()
                    else:
                        st.error(f"Error {r.status_code}: {r.json().get('detail', r.text)}")
                except Exception as e:
                    st.error(f"No se pudo conectar a la API: {e}")

    st.divider()
    st.subheader("Estado del Pipeline")

    col_refresh, _ = st.columns([1, 3])
    with col_refresh:
        if st.button("Actualizar estado", use_container_width=True):
            st.rerun()

    try:
        r_status = requests.get(f"{API}/api/upload/status", timeout=5)
        status_data = r_status.json()
    except Exception:
        status_data = {"status": "idle", "message": "API no disponible.", "updated_at": None}

    estado = status_data.get("status", "idle")
    mensaje = status_data.get("message", "")
    actualizado = status_data.get("updated_at", "")

    if estado == "idle":
        st.info(f"Sin ingesta ejecutada. {mensaje}")
    elif estado == "running":
        st.warning(f"En progreso... {mensaje}")
        st.progress(0.5)
        desc("Presiona 'Actualizar estado' cada 30 segundos para ver el avance.")
    elif estado == "completed":
        st.success(f"{mensaje}")
        desc(
            "El dashboard se actualizara automaticamente con los nuevos datos. "
            "Navega a Resumen Ejecutivo o Analisis Avanzado para ver los resultados actualizados."
        )
    elif estado == "error":
        st.error(f"Error durante la ingesta: {mensaje}")
        desc("Verifica que el formato del CSV sea correcto e intenta de nuevo.")

    if actualizado:
        st.caption(f"Ultimo estado: {actualizado}")
