"""
etl_pipeline.py
Pipeline ETL robusto para Andes Retail Peru S.A.C.
Soporta archivos Excel con diferentes estructuras de columnas, orden y nombres.
Detecta automaticamente la correspondencia de columnas por patrones de nombre y contenido.
"""

import pandas as pd
import numpy as np
import sqlite3
import os
import re
from datetime import datetime

DIRECTORIO_ACTUAL = os.path.dirname(os.path.abspath(__file__))
DIRECTORIO_SUCIOS = os.path.join(DIRECTORIO_ACTUAL, "datos_sucios")
DIRECTORIO_LIMPIOS = os.path.join(DIRECTORIO_ACTUAL, "datos_limpios")
os.makedirs(DIRECTORIO_LIMPIOS, exist_ok=True)

RUTA_SQLITE = os.path.join(DIRECTORIO_LIMPIOS, "andes_retail_dw.db")
RUTA_CSV = os.path.join(DIRECTORIO_LIMPIOS, "ventas_consolidadas.csv")

PATRONES_COLUMNAS = {
    "id_venta": [
        r"^id.?venta$", r"^numero.?venta$", r"^num.?venta$", r"^venta.?id$",
        r"^numeroventa$", r"^idventa$", r"^codigo.?venta$",
    ],
    "fecha": [
        r"^fecha", r"^date", r"^dia$", r"^fecha.?venta$", r"^fecha.?transaccion$",
        r"^fechatransaccion$",
    ],
    "sucursal": [
        r"^sucursal$", r"^ciudad$", r"^city$", r"^ubicacion$", r"^tienda$",
        r"^branch$", r"^local$", r"^sede$", r"^oficina$",
    ],
    "id_cliente": [
        r"^id.?cliente$", r"^codigo.?cliente$", r"^cliente.?id$", r"^clienteid$",
        r"^customer.?id$", r"^cod.?cliente$", r"^idcliente$",
    ],
    "nombre_cliente": [
        r"^nombre", r"^name$", r"^cliente.?nombre$", r"^clientenombre$",
        r"^customer$", r"^razon.?social$",
    ],
    "producto": [
        r"^producto", r"^descripcion$", r"^description$", r"^item$",
        r"^articulo$", r"^producto.?desc$", r"^productodescripcion$",
    ],
    "categoria": [
        r"^categoria", r"^tipo$", r"^category$", r"^type$", r"^rubro$",
        r"^categoria.?producto$", r"^categoriaproducto$", r"^familia$",
    ],
    "cantidad": [
        r"^cantidad$", r"^unidades$", r"^qty$", r"^quantity$", r"^cant$",
        r"^volumen$", r"^piezas$",
    ],
    "precio_unitario": [
        r"^precio$", r"^price$", r"^valor$", r"^precio.?unit", r"^precio.?unitario$",
        r"^unit.?price$", r"^importe.?unitario$",
    ],
    "total": [
        r"^total", r"^importe$", r"^monto$", r"^amount$", r"^total.?venta$",
        r"^totalventa$", r"^venta.?total$",
    ],
}

MAPA_PRODUCTOS = {
    "laptop hp 15": "Laptop HP 15",
    "laptop hp 15 pro": "Laptop HP 15 Pro",
    "laptop hp": "Laptop HP 15",
    "laptop-hp-15": "Laptop HP 15",
    "laptop-hp-15-pro": "Laptop HP 15 Pro",
    "monitor samsung 24": "Monitor Samsung 24",
    "monitor samsung": "Monitor Samsung 24",
    "monitor-samsung-24": "Monitor Samsung 24",
    "teclado mecanico rgb": "Teclado Mecanico RGB",
    "teclado-mecanico-rgb": "Teclado Mecanico RGB",
    "mouse inalambrico logitech": "Mouse Inalambrico Logitech",
    "mouse-inalambrico-logitech": "Mouse Inalambrico Logitech",
    "audifonos bluetooth sony": "Audifonos Bluetooth Sony",
    "audifonos-bluetooth-sony": "Audifonos Bluetooth Sony",
    "impresora multifuncional epson": "Impresora Multifuncional Epson",
    "impresora-multifuncional-epson": "Impresora Multifuncional Epson",
    "silla ergonomica oficina": "Silla Ergonomica Oficina",
    "silla-ergonomica-oficina": "Silla Ergonomica Oficina",
    "escritorio de madera": "Escritorio de Madera",
    "escritorio-de-madera": "Escritorio de Madera",
    "mochila para laptop": "Mochila Para Laptop",
    "mochila-para-laptop": "Mochila Para Laptop",
    "cable hdmi 2 metros": "Cable HDMI 2 Metros",
    "cable-hdmi-2-metros": "Cable HDMI 2 Metros",
}

MAPA_CATEGORIAS = {
    "tecnologia": "Tecnologia",
    "tecnología": "Tecnologia",
    "muebles": "Muebles",
    "accesorios": "Accesorios",
    "cat_tecnologia": "Tecnologia",
    "cat_muebles": "Muebles",
    "cat_accesorios": "Accesorios",
}

CANONICAL_COLUMNS = [
    "id_venta", "fecha", "sucursal", "id_cliente", "nombre_cliente",
    "producto", "categoria", "cantidad", "precio_unitario", "total",
]


class PipelineETL:
    def __init__(self):
        self.reporte = {
            "registros_antes": 0,
            "registros_despues": 0,
            "registros_eliminados": 0,
            "duplicados_detectados": 0,
            "duplicados_eliminados": 0,
            "nulos_por_columna": {},
            "fechas_no_convertibles": 0,
            "productos_normalizados": 0,
            "categorias_corregidas": 0,
            "ids_formateados": 0,
            "mapeos_columnas": {},
            "archivos_procesados": [],
        }
        self.df_consolidado = None
        self.df_raw = None

    def normalizar_nombre(self, nombre):
        return re.sub(r"[^a-z0-9]", "", str(nombre).strip().lower())

    def detectar_columna(self, nombre_col, patrones):
        nombre_norm = self.normalizar_nombre(nombre_col)
        for patron in patrones:
            if re.match(patron, nombre_norm, re.IGNORECASE):
                return True
        return False

    def mapear_columnas(self, df, nombre_archivo):
        mapeo = {}
        columnas_originales = list(df.columns)
        for canonica, patrones in PATRONES_COLUMNAS.items():
            for col in columnas_originales:
                if col in mapeo.values():
                    continue
                if self.detectar_columna(col, patrones):
                    mapeo[canonica] = col
                    break

        columnas_faltantes = [c for c in CANONICAL_COLUMNS if c not in mapeo]
        if columnas_faltantes:
            for col in columnas_faltantes:
                df[col] = None
                mapeo[col] = col

        self.reporte["mapeos_columnas"][nombre_archivo] = {
            "columnas_originales": columnas_originales,
            "mapeo": dict(mapeo),
            "faltantes": columnas_faltantes,
        }
        return mapeo

    def extraer(self):
        todos = [f for f in os.listdir(DIRECTORIO_SUCIOS)
                 if f.endswith(".xlsx") and not f.startswith("~$")]
        excluidos = set()
        for archivo in todos:
            if "_nuevo" in archivo:
                original = archivo.replace("_nuevo.xlsx", ".xlsx")
                excluidos.add(original)
        archivos_finales = [f for f in todos if f not in excluidos]
        archivos_finales.sort()

        dataframes = []
        total_antes = 0

        for archivo in archivos_finales:
            ruta = os.path.join(DIRECTORIO_SUCIOS, archivo)
            nombre_base = archivo.replace(".xlsx", "").replace("_nuevo", "")
            try:
                df_original = pd.read_excel(ruta, engine="openpyxl")
            except PermissionError:
                raise PermissionError(
                    f"No se pudo leer '{archivo}'. "
                    f"Cierra el archivo si esta abierto en Excel y vuelve a intentarlo."
                )

            mapeo = self.mapear_columnas(df_original, nombre_base)

            columnas_finales = {}
            for canonica, original in mapeo.items():
                if original in df_original.columns:
                    columnas_finales[original] = canonica

            df = df_original[list(columnas_finales.keys())].copy()
            df.rename(columns=columnas_finales, inplace=True)
            df = df[CANONICAL_COLUMNS]

            if "sucursal" not in df.columns or df["sucursal"].isna().all():
                sucursal_detectada = self.detectar_sucursal_por_nombre(nombre_base)
                df["sucursal"] = sucursal_detectada

            n = len(df)
            total_antes += n
            self.reporte["archivos_procesados"].append(nombre_base)
            dataframes.append(df)

        self.reporte["registros_antes"] = total_antes
        df_raw = pd.concat(dataframes, ignore_index=True)
        self.df_raw = df_raw

    def detectar_sucursal_por_nombre(self, nombre_archivo):
        nombre = nombre_archivo.lower()
        if "lima" in nombre:
            return "Lima"
        elif "arequipa" in nombre:
            return "Arequipa"
        elif "cusco" in nombre or "cuzco" in nombre:
            return "Cusco"
        return "Desconocida"

    def reportar_calidad_inicial(self):
        nulos = self.df_raw.isnull().sum()
        nulos = {k: int(v) for k, v in nulos.items() if v > 0}
        self.reporte["nulos_por_columna"] = nulos

        duplicados = self.df_raw.duplicated(subset=["id_venta", "sucursal"], keep=False)
        self.reporte["duplicados_detectados"] = int(duplicados.sum())

    def limpiar_duplicados(self):
        antes = len(self.df_raw)
        self.df_raw = self.df_raw.drop_duplicates(subset=["id_venta", "sucursal"])
        self.reporte["duplicados_eliminados"] = antes - len(self.df_raw)

    def estandarizar_fechas(self):
        def parse_fecha(valor):
            if pd.isna(valor):
                return pd.NaT
            valor_str = str(valor).strip()
            formatos = [
                "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d",
                "%d-%m-%Y", "%m/%d/%Y", "%d.%m.%Y",
                "%Y.%m.%d", "%d %m %Y", "%Y %m %d",
            ]
            for fmt in formatos:
                try:
                    return pd.to_datetime(valor_str, format=fmt)
                except ValueError:
                    continue
            try:
                return pd.to_datetime(valor_str, dayfirst=True)
            except Exception:
                return pd.NaT

        self.df_raw["fecha"] = self.df_raw["fecha"].apply(parse_fecha)
        self.reporte["fechas_no_convertibles"] = int(self.df_raw["fecha"].isna().sum())
        self.df_raw["fecha"] = self.df_raw["fecha"].dt.strftime("%Y-%m-%d")

    def homologar_productos(self):
        def normalizar(texto):
            if pd.isna(texto):
                return None
            t = str(texto).strip().lower()
            t = re.sub(r"[-_]+", " ", t)
            t = re.sub(r"\s+", " ", t)
            return t

        originales = self.df_raw["producto"].copy()
        self.df_raw["producto_norm"] = self.df_raw["producto"].apply(normalizar)
        self.df_raw["producto_limpio"] = self.df_raw["producto_norm"].map(MAPA_PRODUCTOS)

        sin_mapeo = self.df_raw["producto_limpio"].isna()
        self.df_raw.loc[sin_mapeo, "producto_limpio"] = (
            self.df_raw.loc[sin_mapeo, "producto_norm"].str.title()
        )

        cambiados = (
            self.df_raw["producto_limpio"] != self.df_raw["producto"]
        ).sum()
        self.reporte["productos_normalizados"] = int(cambiados)

        self.df_raw["producto"] = self.df_raw["producto_limpio"]
        self.df_raw.drop(columns=["producto_norm", "producto_limpio"], inplace=True)

    def corregir_categorias(self):
        def limpiar_categoria(valor):
            if pd.isna(valor):
                return None
            t = str(valor).strip()
            t = re.sub(r"^cat_", "", t, flags=re.IGNORECASE)
            t = t.lower()
            if t in MAPA_CATEGORIAS:
                return MAPA_CATEGORIAS[t]
            for clave, cat in MAPA_CATEGORIAS.items():
                if clave in t:
                    return cat
            return t.title()

        originales = self.df_raw["categoria"].copy()
        self.df_raw["categoria"] = self.df_raw["categoria"].apply(limpiar_categoria)

        self.reporte["categorias_corregidas"] = int(
            (self.df_raw["categoria"] != originales).sum()
        )

    def formatear_ids(self):
        def limpiar_id(valor):
            if pd.isna(valor):
                return None
            val_str = str(valor).strip().upper()
            val_str = re.sub(r"[^A-Z0-9]", "", val_str)
            digitos = re.sub(r"[^0-9]", "", val_str)
            if not digitos:
                return f"CLI-{abs(hash(val_str)) % 10000:04d}"
            num = int(digitos) % 10000
            return f"CLI-{num:04d}"

        originales = self.df_raw["id_cliente"].copy()
        self.df_raw["id_cliente"] = self.df_raw["id_cliente"].apply(limpiar_id)
        self.reporte["ids_formateados"] = int(
            (self.df_raw["id_cliente"] != originales).sum()
        )

    def consolidar(self):
        self.df_raw["cantidad"] = pd.to_numeric(
            self.df_raw["cantidad"], errors="coerce"
        ).fillna(1).astype(int)
        self.df_raw["precio_unitario"] = pd.to_numeric(
            self.df_raw["precio_unitario"], errors="coerce"
        ).fillna(0.0)
        self.df_raw["total"] = pd.to_numeric(
            self.df_raw["total"], errors="coerce"
        )

        mascara_total_nulo = self.df_raw["total"].isna()
        self.df_raw.loc[mascara_total_nulo, "total"] = (
            self.df_raw.loc[mascara_total_nulo, "cantidad"]
            * self.df_raw.loc[mascara_total_nulo, "precio_unitario"]
        )

        self.df_consolidado = self.df_raw[CANONICAL_COLUMNS].copy()
        self.reporte["registros_despues"] = len(self.df_consolidado)
        self.reporte["registros_eliminados"] = (
            self.reporte["registros_antes"] - self.reporte["registros_despues"]
        )

    def cargar_sqlite(self):
        try:
            conn = sqlite3.connect(RUTA_SQLITE)
            self.df_consolidado.to_sql("ventas", conn, if_exists="replace", index=False)
            for col in ["sucursal", "fecha", "categoria", "id_cliente"]:
                conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{col} ON ventas({col})")
            conn.close()
        except PermissionError:
            pass

    def exportar_csv(self):
        try:
            self.df_consolidado.to_csv(RUTA_CSV, index=False, encoding="utf-8-sig")
        except PermissionError:
            pass

    def ejecutar(self):
        self.extraer()
        self.reportar_calidad_inicial()
        self.limpiar_duplicados()
        self.estandarizar_fechas()
        self.homologar_productos()
        self.corregir_categorias()
        self.formatear_ids()
        self.consolidar()
        self.cargar_sqlite()
        self.exportar_csv()
        return self.reporte, self.df_consolidado


if __name__ == "__main__":
    pipeline = PipelineETL()
    reporte, df = pipeline.ejecutar()
    print("Pipeline ETL completado.")
    print("Reporte de calidad de datos:")
    for k, v in reporte.items():
        print(f"  {k}: {v}")
    print(f"\nDataFrame consolidado: {len(df)} registros")
    print(f"SQLite: {RUTA_SQLITE}")
    print(f"CSV: {RUTA_CSV}")
