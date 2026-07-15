"""
app.py
Interfaz interactiva con Streamlit para el pipeline ETL de Andes Retail Peru S.A.C.
Tres pasos: Generar datos sucios, Ejecutar ETL, Visualizar Dashboard.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import sys
import sqlite3

DIRECTORIO_ACTUAL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIRECTORIO_ACTUAL)

from data_generator import generar_todos
from etl_pipeline import PipelineETL, RUTA_SQLITE, RUTA_CSV, DIRECTORIO_LIMPIOS

st.set_page_config(
    page_title="Andes Retail Peru S.A.C. - ETL Pipeline",
    page_icon="=",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "datos_generados" not in st.session_state:
    st.session_state.datos_generados = False
if "etl_ejecutado" not in st.session_state:
    st.session_state.etl_ejecutado = False
if "reporte_etl" not in st.session_state:
    st.session_state.reporte_etl = None
if "df_limpio" not in st.session_state:
    st.session_state.df_limpio = None


def main():
    st.title("Andes Retail Peru S.A.C. - Pipeline ETL y Dashboard")
    st.caption("Sistema de extraccion, transformacion, carga y visualizacion de datos de ventas")

    with st.sidebar:
        st.markdown("## Control del Pipeline")
        st.markdown("---")

        st.markdown("### Paso 1: Generar Datos")
        if st.button("Generar Datos Sucios", use_container_width=True):
            with st.spinner("Generando archivos Excel con datos inconsistentes..."):
                resultado = generar_todos()
            st.session_state.datos_generados = True
            st.session_state.etl_ejecutado = False
            st.session_state.reporte_etl = None
            st.session_state.df_limpio = None
            st.success("Datos generados correctamente.")
            st.info(
                f"Lima: {resultado['lima']} reg. | "
                f"Arequipa: {resultado['arequipa']} reg. | "
                f"Cusco: {resultado['cusco']} reg. | "
                f"Total: {resultado['total']} reg."
            )

        st.markdown("---")

        st.markdown("### Paso 2: Ejecutar ETL")
        boton_etl = st.button("Ejecutar Proceso ETL", use_container_width=True)
        if boton_etl:
            if not st.session_state.datos_generados:
                st.warning("Primero debes generar los datos en el Paso 1.")
            else:
                with st.spinner("Ejecutando pipeline ETL..."):
                    pipeline = PipelineETL()
                    reporte, df_limpio = pipeline.ejecutar()
                st.session_state.etl_ejecutado = True
                st.session_state.reporte_etl = reporte
                st.session_state.df_limpio = df_limpio
                st.success("Pipeline ETL completado.")

        st.markdown("---")

        st.markdown("### Paso 3: Dashboard")
        if not st.session_state.etl_ejecutado:
            st.caption("Ejecuta los pasos 1 y 2 para habilitar el dashboard.")

        st.markdown("---")
        st.caption("Andes Retail Peru S.A.C. - Lab 11 - Ejercicio 1")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Paso 1",
            "Completado" if st.session_state.datos_generados else "Pendiente",
        )
    with col2:
        st.metric(
            "Paso 2",
            "Completado" if st.session_state.etl_ejecutado else "Pendiente",
        )
    with col3:
        st.metric(
            "Paso 3",
            "Disponible" if st.session_state.etl_ejecutado else "Pendiente",
        )

    st.markdown("---")

    if st.session_state.reporte_etl is not None:
        mostrar_metricas_etl()
        st.markdown("---")
        mostrar_verificacion_sqlite()
    else:
        st.info("Pantalla inicial. Usa los botones del panel lateral para comenzar el flujo: Paso 1 -> Paso 2 -> Paso 3.")

    if st.session_state.etl_ejecutado and st.session_state.df_limpio is not None:
        st.markdown("---")
        mostrar_dashboard()


def mostrar_metricas_etl():
    reporte = st.session_state.reporte_etl
    st.markdown("## Metricas de Calidad de Datos")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Registros antes", reporte.get("registros_antes", 0))
    col2.metric("Registros despues", reporte.get("registros_despues", 0))
    col3.metric("Duplicados eliminados", reporte.get("duplicados_eliminados", 0))
    col4.metric("Registros eliminados", reporte.get("registros_eliminados", 0))

    st.markdown("---")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Inconsistencias detectadas")
        datos_metricas = []
        for k, v in reporte.items():
            if k not in ["registros_antes", "registros_despues", "registros_eliminados",
                         "duplicados_eliminados", "detalle_por_sucursal"]:
                datos_metricas.append({"Inconsistencia": k, "Cantidad": v})
        if datos_metricas:
            st.dataframe(pd.DataFrame(datos_metricas), use_container_width=True, hide_index=True)

    with col_b:
        st.markdown("#### Registros por sucursal (antes de limpieza)")
        detalle = reporte.get("detalle_por_sucursal", {})
        if detalle:
            df_suc = pd.DataFrame(
                {"Sucursal": list(detalle.keys()), "Registros crudos": list(detalle.values())}
            )
            fig = px.bar(df_suc, x="Sucursal", y="Registros crudos", color="Sucursal",
                         color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4"])
            fig.update_layout(showlegend=False, height=300)
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown("#### Muestra de datos consolidados")
    st.dataframe(st.session_state.df_limpio.head(10), use_container_width=True)


def mostrar_verificacion_sqlite():
    st.markdown("## Verificacion de Carga en Data Warehouse (SQLite)")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Motor", "SQLite")
    with col2:
        existe_db = os.path.exists(RUTA_SQLITE)
        st.metric("Base de datos", "Creada" if existe_db else "No encontrada")
    with col3:
        existe_csv = os.path.exists(RUTA_CSV)
        st.metric("Archivo CSV", "Exportado" if existe_csv else "No encontrado")

    st.markdown("#### Rutas de salida")
    st.code(f"SQLite: {RUTA_SQLITE}\nCSV:    {RUTA_CSV}")

    try:
        conn = sqlite3.connect(RUTA_SQLITE)
        total_registros = conn.execute("SELECT COUNT(*) FROM ventas").fetchone()[0]
        total_sucursales = conn.execute(
            "SELECT COUNT(DISTINCT sucursal) FROM ventas"
        ).fetchone()[0]
        total_categorias = conn.execute(
            "SELECT COUNT(DISTINCT categoria) FROM ventas"
        ).fetchone()[0]
        ventas_totales = conn.execute("SELECT SUM(total) FROM ventas").fetchone()[0]
        indices = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='ventas'"
        ).fetchall()
        conn.close()
    except Exception as e:
        st.error(f"Error al leer SQLite: {e}")
        return

    col_a, col_b, col_c, col_d = st.columns(4)
    col_a.metric("Registros en DW", total_registros)
    col_b.metric("Sucursales", total_sucursales)
    col_c.metric("Categorias", total_categorias)
    col_d.metric("Ventas totales", f"S/ {ventas_totales:,.0f}")

    st.markdown("#### Indices creados en la base de datos")
    if indices:
        nombres_indices = [i[0] for i in indices]
        st.code(", ".join(nombres_indices))
    else:
        st.warning("No se encontraron indices.")

    st.markdown("#### Consulta de ejemplo desde SQLite")
    try:
        conn = sqlite3.connect(RUTA_SQLITE)
        muestra = pd.read_sql(
            "SELECT id_venta, fecha, sucursal, id_cliente, producto, total FROM ventas LIMIT 5",
            conn,
        )
        conn.close()
        st.dataframe(muestra, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"Error en consulta: {e}")

    st.markdown("#### Como verificar la carga manualmente")
    st.code(
        "import sqlite3, pandas as pd\n"
        "conn = sqlite3.connect('datos_limpios/andes_retail_dw.db')\n"
        "df = pd.read_sql('SELECT * FROM ventas', conn)\n"
        "print(f'Registros: {len(df)}')\n"
        "print(df.head())\n"
        "conn.close()",
        language="python",
    )


def mostrar_dashboard():
    df = st.session_state.df_limpio
    st.markdown("## Dashboard de Ventas - Andes Retail Peru S.A.C.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Ventas por Ciudad",
        "Ventas por Categoria",
        "Productos mas Vendidos",
        "Clientes Top",
    ])

    with tab1:
        st.markdown("### Ventas por Ciudad")
        col1, col2 = st.columns(2)
        ventas_ciudad = df.groupby("sucursal")["total"].sum().reset_index()
        ventas_ciudad.columns = ["Sucursal", "Total Ventas (S/)"]
        with col1:
            fig = px.bar(
                ventas_ciudad, x="Sucursal", y="Total Ventas (S/)", color="Sucursal",
                color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4"],
                title="Total de Ventas por Sucursal",
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig = px.pie(
                ventas_ciudad, values="Total Ventas (S/)", names="Sucursal",
                title="Distribucion de Ventas por Sucursal",
                color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4"],
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Detalle de ventas por ciudad")
        ventas_detalle = df.groupby("sucursal").agg(
            Total_Ventas=("total", "sum"),
            Transacciones=("id_venta", "count"),
            Ticket_Promedio=("total", "mean"),
        ).reset_index()
        ventas_detalle["Total Ventas (S/)"] = ventas_detalle["Total_Ventas"].round(2)
        ventas_detalle["Ticket Promedio (S/)"] = ventas_detalle["Ticket_Promedio"].round(2)
        st.dataframe(
            ventas_detalle[["sucursal", "Transacciones", "Total Ventas (S/)", "Ticket Promedio (S/)"]],
            use_container_width=True, hide_index=True,
        )

    with tab2:
        st.markdown("### Ventas por Categoria")
        col1, col2 = st.columns(2)
        ventas_cat = df.groupby("categoria")["total"].sum().reset_index()
        ventas_cat.columns = ["Categoria", "Total Ventas (S/)"]
        with col1:
            fig = px.bar(
                ventas_cat, x="Categoria", y="Total Ventas (S/)", color="Categoria",
                color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4"],
                title="Total de Ventas por Categoria",
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig = px.pie(
                ventas_cat, values="Total Ventas (S/)", names="Categoria",
                title="Distribucion de Ventas por Categoria",
                color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4"],
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Ventas por Categoria y Sucursal")
        ventas_cat_ciu = df.groupby(["sucursal", "categoria"])["total"].sum().reset_index()
        fig = px.bar(
            ventas_cat_ciu, x="sucursal", y="total", color="categoria",
            barmode="group", title="Ventas por Categoria y Sucursal",
            color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4"],
            labels={"sucursal": "Sucursal", "total": "Total Ventas (S/)", "categoria": "Categoria"},
        )
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.markdown("### Productos mas Vendidos")
        col1, col2 = st.columns(2)
        ventas_prod = df.groupby("producto")["total"].sum().sort_values(ascending=False).reset_index()
        ventas_prod.columns = ["Producto", "Total Ventas (S/)"]
        with col1:
            fig = px.bar(
                ventas_prod, x="Producto", y="Total Ventas (S/)",
                title="Ventas por Producto",
                color_discrete_sequence=["#1a3a5c"],
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig = px.bar(
                ventas_prod.head(5), x="Producto", y="Total Ventas (S/)",
                title="Top 5 Productos mas Vendidos",
                color="Producto",
                color_discrete_sequence=["#1a3a5c", "#2e6b8f", "#4a90c4", "#6aacd4", "#8cc8e8"],
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Unidades vendidas por producto")
        unidades_prod = df.groupby("producto")["cantidad"].sum().sort_values(ascending=False).reset_index()
        unidades_prod.columns = ["Producto", "Unidades Vendidas"]
        st.dataframe(unidades_prod, use_container_width=True, hide_index=True)

    with tab4:
        st.markdown("### Clientes Top")
        col1, col2 = st.columns(2)
        ventas_cliente = df.groupby(["id_cliente", "nombre_cliente"])["total"].sum().sort_values(ascending=False).reset_index()
        ventas_cliente.columns = ["ID Cliente", "Nombre", "Total Compras (S/)"]

        with col1:
            fig = px.bar(
                ventas_cliente.head(10), x="Nombre", y="Total Compras (S/)",
                title="Top 10 Clientes por Volumen de Compra",
                color="Nombre",
                color_discrete_sequence=px.colors.sequential.Blues_r,
            )
            fig.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            frec_cliente = df.groupby(["id_cliente", "nombre_cliente"]).size().sort_values(ascending=False).reset_index()
            frec_cliente.columns = ["ID Cliente", "Nombre", "Transacciones"]
            fig = px.bar(
                frec_cliente.head(10), x="Nombre", y="Transacciones",
                title="Top 10 Clientes por Frecuencia de Compra",
                color="Nombre",
                color_discrete_sequence=px.colors.sequential.Blues_r,
            )
            fig.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Detalle de todos los clientes")
        st.dataframe(ventas_cliente, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
