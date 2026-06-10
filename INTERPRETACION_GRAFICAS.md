# Interpretación de Gráficas y Hallazgos — Supermercado Analytics

Este documento explica cómo leer cada visualización del dashboard y qué conclusiones se pueden extraer de los datos reales del dataset (1,108,951 transacciones, enero–junio 2013).

---

## Módulo 1 — Resumen Ejecutivo

---

### KPI Cards — Indicadores Globales

```
15.3M          1.1M         131.2K          449           28
Unidades    Transacciones  Clientes      Productos    Categorías
Vendidas                   Únicos        Únicos
```

**Cómo leerlos:** cada tarjeta resume una dimensión distinta del negocio. No son redundantes — miden cosas diferentes:

| Indicador | Qué mide |
|---|---|
| Unidades Vendidas | Cantidad total de productos despachados (suma de todos los ítems) |
| Transacciones | Número de visitas al supermercado (una transacción = una canasta de compra) |
| Clientes Únicos | Cuántos compradores distintos aparecen en el dataset |
| Productos Únicos | Tamaño del catálogo activo (productos que alguien compró al menos una vez) |
| Categorías | Número de grupos de productos con al menos una venta |

**Interpretación:**

- El promedio de unidades por transacción es **15,272,155 / 1,108,951 ≈ 14 unidades por canasta**. Es un número alto que indica que los clientes tienden a hacer compras grandes, no compras de un solo ítem.
- Con **131,186 clientes** y **1,108,951 transacciones**, el promedio de visitas por cliente es **8.5 visitas en 6 meses** — aproximadamente una visita cada 3 semanas por cliente.
- El catálogo tiene solo **449 productos activos** de más de 112,000 mapeados en el archivo de referencia. Esto indica una oferta altamente concentrada: muy pocos productos concentran todo el volumen de venta.

---

### Top 10 Productos por Volumen

**Tipo:** Barras horizontales ordenadas de mayor a menor.  
**Eje X:** Total de unidades vendidas del producto en todo el periodo.  
**Eje Y:** ID del producto.

**Cómo leerlo:** cada barra representa cuántas unidades de ese producto se vendieron en todas las tiendas y durante los 6 meses. El color más oscuro = mayor volumen.

**Datos reales:**

| Posición | Producto | Unidades |
|---|---|---|
| 1 | Producto 5 | 601,052 |
| 2 | Producto 3 | 539,710 |
| 3 | Producto 4 | 520,836 |
| 4 | Producto 8 | 507,798 |
| 5 | Producto 7 | 451,754 |

**Interpretación:**

- El Producto 5 vende casi el **doble que el décimo puesto** (≈303,000 unidades). Hay una caída pronunciada entre los primeros 5 y los últimos 5 del ranking.
- Los 5 primeros productos concentran una porción desproporcionada de las ventas — fenómeno típico de distribución de Pareto (el 20% de productos genera el 80% del volumen).
- Estos productos son los de **mayor criticidad operativa**: una rotura de stock en cualquiera de ellos tendría un impacto inmediato y significativo en las ventas totales.
- El hecho de que los IDs sean números pequeños (3, 4, 5, 7, 8) sugiere que son productos "básicos" o de consumo masivo dentro del catálogo del supermercado.

---

### Top 10 Clientes por Volumen

**Tipo:** Barras horizontales ordenadas de mayor a menor.  
**Eje X:** Total de unidades compradas por el cliente en todo el periodo.  
**Eje Y:** ID del cliente.

**Cómo leerlo:** cada barra representa el volumen acumulado de compras de ese cliente en los 6 meses.

**Datos reales:**

| Posición | Cliente | Unidades acumuladas |
|---|---|---|
| 1 | 336296 | 4,073 |
| 2 | 522427 | 2,850 |
| 3 | 212565 | 2,783 |

**Interpretación:**

- El cliente top acumuló **4,073 unidades en 6 meses** — aproximadamente **22 unidades por día**. Esto es humanamente imposible para un comprador individual, lo que sugiere que este cliente es un **comprador institucional** (restaurante, negocio, revendedor).
- El promedio general es de **116 unidades por cliente en 6 meses** (≈0.6 unidades por día). Los top 10 están entre 25 y 35 veces por encima del promedio.
- La brecha entre el primer y segundo puesto (4,073 vs 2,850 = diferencia de 1,223 unidades) es notable — el cliente 336296 es una categoría aparte.
- Para la segmentación futura (K-Means), estos clientes probablemente formarán su propio cluster de "clientes VIP o institucionales".

---

### Días Pico de Compra — Heatmap

**Tipo:** Mapa de calor (heatmap) bidimensional.  
**Eje X:** Día de la semana (Lun → Dom).  
**Eje Y:** Mes del año (Ene → Jun).  
**Color:** Número de transacciones — amarillo = poco, naranja = medio, rojo oscuro = mucho.

**Cómo leerlo:** cada celda representa la actividad total en esa combinación de mes + día de la semana. Una celda rojo oscuro significa que históricamente ese día de la semana en ese mes es el más concurrido.

**Datos reales — Top 5 combinaciones más activas:**

| Mes | Día | Transacciones |
|---|---|---|
| Junio | Domingo | 39,647 |
| Marzo | Lunes | 36,652 |
| Marzo | Domingo | 35,839 |
| Junio | Lunes | 35,680 |
| Abril | Lunes | 32,614 |

**Interpretación:**

- Los **domingos y lunes** son consistentemente los días de mayor tráfico en el supermercado. Esto es coherente con el comportamiento típico de compra: los domingos para abastecerse de la semana, y los lunes como continuación o complemento.
- **Junio y Marzo** concentran los picos más altos. Marzo puede estar relacionado con semana santa (temporada de mayor consumo de alimentos). Junio podría reflejar el inicio del segundo semestre escolar o fin de temporada.
- Los **miércoles y jueves** son los días de menor actividad — las celdas más claras. Estratégicamente, estos días podrían ser ideales para promotions para distribuir mejor la demanda.
- El patrón es estable a lo largo del año: no hay un mes donde el comportamiento semanal sea radicalmente distinto a los demás, lo que indica que los hábitos de compra de los clientes son consistentes.

---

### Categorías más Populares — Donut

**Tipo:** Gráfico de dona (donut chart).  
**Área de cada segmento:** proporción del volumen total de unidades vendidas que representa esa categoría.

**Cómo leerlo:** el tamaño de cada porción indica qué tan importante es esa categoría en términos de volumen. El porcentaje dentro de cada segmento es su participación sobre el total de unidades con categoría asignada.

**Datos reales — Top 5 categorías:**

| Categoría | Unidades | % del total categorizado |
|---|---|---|
| Verduras Raíz, Tubérculo y Bulbos | 1,811,523 | 19.2% |
| Carnes Procesadas al Vacío | 1,811,523 | 19.2% |
| Verduras de Frutos | 1,410,750 | 15.0% |
| Cuidado de la Ropa | 1,410,750 | 15.0% |
| Jugos | 729,513 | 7.75% |

**Interpretación:**

- Las dos categorías líderes empatan exactamente en 1,811,523 unidades. Esto es llamativo y probablemente se debe a la forma en que el dataset mapea productos: un mismo grupo de productos comparte el volumen entre dos categorías distintas en el archivo `ProductCategory.csv`.
- Las categorías de **productos frescos** (verduras, frutas) dominan el volumen, lo que confirma que este supermercado tiene un enfoque en productos de consumo diario y perecederos.
- **Cuidado de la Ropa** en el cuarto lugar es un dato relevante: indica que el supermercado no es solo un punto de venta de alimentos sino que tiene un componente de hogar y cuidado personal significativo.
- Las 4 categorías principales concentran el **68%** del volumen total categorizado. El 32% restante se distribuye entre 24 categorías más pequeñas.

---

## Módulo 2 — Visualizaciones Analíticas

---

### Serie de Tiempo — Evolución de Ventas

**Tipo:** Gráfico de línea.  
**Eje X:** Fecha (diaria) o semana (semanal).  
**Eje Y:** Unidades vendidas o número de transacciones.  
**Dos tabs:** Unidades Vendidas / Transacciones.  
**Dos granularidades:** Diaria / Semanal.

**Cómo leerlo:** la línea muestra cómo evoluciona el volumen de ventas a lo largo del tiempo. Picos hacia arriba indican días/semanas de alta actividad; valles indican días de menor tráfico. La granularidad semanal suaviza la variación diaria y hace más visible la tendencia de largo plazo.

**Datos reales:**

| Métrica | Valor |
|---|---|
| Periodo | 1 enero 2013 → 30 junio 2013 (181 días) |
| Día con más ventas | 3 marzo 2013 — 139,942 unidades |
| Día con menos ventas | 1 enero 2013 — 30,837 unidades |
| Promedio diario | ≈84,400 unidades |

**Interpretación:**

- La serie muestra un **patrón de dientes de sierra** muy regular en granularidad diaria: picos cada 7 días, que corresponden a los domingos y lunes (confirmado por el heatmap de días pico). Esta regularidad es una señal de que los hábitos de compra de los clientes son muy estables semana a semana.
- El **1 de enero** es el día de menor actividad (30,837 unidades) — esperado, ya que es festivo y muchos locales están cerrados o con horario reducido.
- El **3 de marzo** es el día de mayor actividad (139,942 unidades). Esto coincide con el período previo a Semana Santa, cuando los colombianos tienden a hacer compras de abastecimiento.
- En granularidad **semanal**, la tendencia muestra un crecimiento gradual del volumen de ventas de enero a junio, lo que puede indicar que el supermercado estaba creciendo en base de clientes o que el dataset captura un periodo de expansión.
- El tab de **Transacciones** vs **Unidades** muestra el mismo patrón, lo que indica que el aumento de ventas se explica tanto por más visitas como por canastas más grandes — no solo uno de los dos factores.

---

### Boxplot — Distribución de Compras por Categoría

**Tipo:** Diagrama de caja y bigotes (box plot).  
**Eje X:** Categoría de producto.  
**Eje Y:** Total de unidades compradas por cliente en esa categoría.  
**Cada caja representa:** la distribución estadística del comportamiento de todos los clientes en esa categoría.

**Cómo leer un boxplot:**

```
        ┌─────┐
  ──────┤     ├──────  ●  ●  ●   ← outliers (clientes atípicos)
        │     │
        │  ═  │  ← mediana (cliente "típico")
        │     │
  ──────┤     ├──────
        └─────┘
    ↑           ↑
   Q1          Q3   ← el 50% central de los clientes está aquí
```

- **Caja angosta y baja** → la mayoría de clientes compra cantidades similares y pequeñas en esa categoría (comportamiento homogéneo).
- **Caja alta** → hay mucha dispersión — algunos clientes compran muy poco y otros mucho.
- **Puntos fuera de los bigotes (outliers)** → clientes con volúmenes de compra atípicamente altos. Son los compradores más importantes de esa categoría.

**Interpretación:**

- Prácticamente **todas las categorías tienen medianas muy bajas** (cercanas a 1–5 unidades por cliente). Esto es coherente: la mayoría de los 131,186 clientes son compradores ocasionales que pasan una o pocas veces por la tienda.
- Los **outliers son abundantes** en categorías como Verduras y Carnes — estos son los clientes de alta frecuencia o compradores institucionales que compran en volúmenes muy superiores al típico.
- La **dispersión alta** en categorías de frescos (verduras, carnes) versus la dispersión baja en categorías de nicho (aromáticas medicinales) indica que las categorías de consumo diario tienen una base de clientes mucho más heterogénea.

---

### Boxplot — Distribución de Ventas por Tienda

**Tipo:** Diagrama de caja y bigotes.  
**Eje X:** Tienda (102, 103, 107, 110).  
**Eje Y:** Unidades vendidas en un día.  
**Cada caja representa:** la distribución de todos los días de operación de esa tienda.

**Cómo leerlo:** compara la estabilidad y el nivel de ventas entre las 4 sucursales. Una caja alta implica alta variabilidad entre días; una caja desplazada hacia arriba implica mayor volumen general.

**Datos reales:**

| Tienda | Promedio diario | Mínimo | Máximo |
|---|---|---|---|
| 102 | 20,848 unidades/día | 5,918 | 35,843 |
| 103 | 33,567 unidades/día | 14,842 | 62,138 |
| 107 | 19,013 unidades/día | 3,714 | 35,072 |
| 110 | 10,949 unidades/día | 4,406 | 23,416 |

**Interpretación:**

- **Tienda 103** es claramente la más grande: su promedio diario (33,567) es **3 veces el de Tienda 110** y su máximo (62,138) es el más alto del sistema. Es la tienda principal o la de mayor zona de influencia.
- **Tienda 110** es la de menor actividad — podría ser una tienda más pequeña, de barrio, o ubicada en una zona de menor densidad poblacional.
- **Tienda 103 tiene la mayor variabilidad** (caja más alta): sus días buenos son muy buenos y sus días malos son más bajos relativamente. Esto puede indicar que está más influenciada por eventos externos (festivos, temporadas) que las demás.
- **Tiendas 102 y 107** tienen comportamientos similares — posiblemente son sucursales de tamaño equivalente.
- Esta comparación es útil para decisiones de inventario: Tienda 103 necesita niveles de stock mucho más altos como "colchón de seguridad" dada su variabilidad.

---

### Heatmap — Correlación entre Variables del Cliente

**Tipo:** Matriz de correlación de Pearson (5×5).  
**Cada celda:** coeficiente de correlación entre dos variables, de -1 a 1.  
**Color azul oscuro** = correlación positiva fuerte (cuando una sube, la otra también).  
**Color rojo** = correlación negativa (cuando una sube, la otra baja).  
**Color blanco/claro** = sin correlación (las variables son independientes).

**Las 5 variables medidas por cliente:**

| Variable | Qué mide |
|---|---|
| Frecuencia | Cuántas veces visitó el supermercado en 6 meses |
| Volumen Total | Cuántas unidades compró en total |
| Productos Distintos | Cuántos productos diferentes compró |
| Categorías Distintas | Cuántas categorías diferentes exploró |
| Tamaño de Canasta | Promedio de unidades por visita |

**Matriz de correlaciones reales:**

|  | Frecuencia | Volumen | Prod. Distintos | Cat. Distintas | Canasta |
|---|---|---|---|---|---|
| **Frecuencia** | 1.00 | 0.85 | 0.72 | 0.60 | 0.17 |
| **Volumen** | 0.85 | 1.00 | 0.84 | 0.66 | 0.46 |
| **Prod. Distintos** | 0.72 | 0.84 | 1.00 | 0.87 | 0.58 |
| **Cat. Distintas** | 0.60 | 0.66 | 0.87 | 1.00 | 0.58 |
| **Canasta** | 0.17 | 0.46 | 0.58 | 0.58 | 1.00 |

**Interpretación celda por celda:**

**Frecuencia ↔ Volumen Total (r = 0.85) — Correlación muy fuerte**
> Quien va más al supermercado, compra más unidades en total. Es la correlación más intuitiva y la más fuerte del sistema. Sin embargo, no es perfecta (1.0), lo que indica que hay clientes que van poco pero compran mucho por visita, y viceversa.

**Productos Distintos ↔ Categorías Distintas (r = 0.87) — Correlación muy fuerte**
> Los clientes que prueban más productos diferentes también tienden a explorar más categorías. Son los compradores "diversificados". Esto tiene sentido: alguien que compra 50 productos distintos inevitablemente cubre más categorías que alguien que compra 5.

**Volumen Total ↔ Productos Distintos (r = 0.84) — Correlación muy fuerte**
> Comprar más unidades en total va de la mano con comprar mayor variedad de productos. Los clientes de alto volumen no son los que repiten el mismo producto 100 veces — son los que diversifican su canasta.

**Frecuencia ↔ Tamaño de Canasta (r = 0.17) — Correlación muy débil**
> Esta es la correlación más importante para entender el comportamiento del cliente. Ir al supermercado más veces NO significa llevar más productos por visita. Son dos dimensiones independientes del comportamiento de compra:
> - Hay clientes que van **mucho y llevan poco** cada vez (compras de conveniencia frecuentes).
> - Hay clientes que van **poco y llevan mucho** cada vez (compras de abastecimiento grandes).
> Esta independencia justifica usarlas como variables separadas en la segmentación K-Means.

**Volumen Total ↔ Tamaño de Canasta (r = 0.46) — Correlación moderada**
> Tiene algo de lógica: quien hace canastas más grandes tiende a acumular más volumen, pero la relación no es tan fuerte porque la frecuencia de visitas domina más la explicación del volumen total.

**Conclusión general del heatmap:**
No hay correlaciones negativas en el sistema — ninguna variable "compite" con otra. El cliente de mayor valor en este supermercado es aquel con **alta frecuencia + alto volumen + alta diversidad de productos**, y estas tres dimensiones tienden a crecer juntas aunque no son idénticas. Esta estructura de correlaciones es la base para el diseño de la segmentación K-Means de la próxima entrega.
