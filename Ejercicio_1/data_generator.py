"""
data_generator.py
Genera tres archivos Excel con estructuras de columnas completamente diferentes,
simulando como cada sucursal registra sus ventas de forma independiente.
Cada archivo inyecta errores intencionales distintos.
"""

import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

DIRECTORIO_ACTUAL = os.path.dirname(os.path.abspath(__file__))
DIRECTORIO_SALIDA = os.path.join(DIRECTORIO_ACTUAL, "datos_sucios")
os.makedirs(DIRECTORIO_SALIDA, exist_ok=True)

random.seed(42)
np.random.seed(42)


def guardar_excel_seguro(df, ruta):
    try:
        df.to_excel(ruta, index=False, engine="openpyxl")
        return ruta
    except PermissionError:
        pass

    base, ext = os.path.splitext(ruta)
    ruta_alt = f"{base}_nuevo{ext}"
    try:
        if os.path.exists(ruta_alt):
            os.remove(ruta_alt)
    except PermissionError:
        pass
    try:
        df.to_excel(ruta_alt, index=False, engine="openpyxl")
        return ruta_alt
    except PermissionError:
        raise PermissionError(
            f"No se pudo escribir '{os.path.basename(ruta)}' ni '{os.path.basename(ruta_alt)}'. "
            f"Cierra el archivo si esta abierto en Excel y vuelve a intentarlo."
        )

PRODUCTOS = [
    ("Laptop HP 15", "Tecnologia"),
    ("Monitor Samsung 24", "Tecnologia"),
    ("Teclado Mecanico RGB", "Tecnologia"),
    ("Mouse Inalambrico Logitech", "Tecnologia"),
    ("Audifonos Bluetooth Sony", "Tecnologia"),
    ("Impresora Multifuncional Epson", "Tecnologia"),
    ("Silla Ergonomica Oficina", "Muebles"),
    ("Escritorio de Madera", "Muebles"),
    ("Mochila Para Laptop", "Accesorios"),
    ("Cable HDMI 2 Metros", "Accesorios"),
]

CLIENTES = [
    ("C001", "Carlos Mendoza"),
    ("C002", "Maria Fernandez"),
    ("C003", "Jose Ramirez"),
    ("C004", "Ana Gutierrez"),
    ("C005", "Luis Torres"),
    ("C006", "Rosa Castillo"),
    ("C007", "Pedro Vasquez"),
    ("C008", "Carmen Rojas"),
    ("C009", "Jorge Chavez"),
    ("C010", "Diana Paredes"),
    ("C011", "Roberto Quispe"),
    ("C012", "Sofia Huaman"),
    ("C013", "Miguel Sanchez"),
    ("C014", "Valeria Leon"),
    ("C015", "Fernando Cruz"),
]


def generar_registros_base(n):
    registros = []
    fecha_base = datetime(2025, 1, 2)
    for i in range(n):
        id_venta = f"V-{i+1:04d}"
        fecha_dt = fecha_base + timedelta(days=random.randint(0, 180))
        cliente = random.choice(CLIENTES)
        producto, categoria = random.choice(PRODUCTOS)
        cantidad = random.randint(1, 5)
        precio_unitario = round(random.uniform(25.0, 1500.0), 2)
        total = round(cantidad * precio_unitario, 2)
        registros.append({
            "id_venta": id_venta,
            "fecha_dt": fecha_dt,
            "id_cliente": cliente[0],
            "nombre_cliente": cliente[1],
            "producto": producto,
            "categoria": categoria,
            "cantidad": cantidad,
            "precio_unitario": precio_unitario,
            "total": total,
        })
    return registros


def inyectar_duplicados(registros):
    n_dup = random.randint(3, 6)
    indices = random.sample(range(len(registros)), n_dup)
    extras = [registros[i].copy() for i in indices]
    registros.extend(extras)
    random.shuffle(registros)
    return registros


def inyectar_nulos(df, columnas_objetivo):
    n_nulos = random.randint(3, 7)
    cols = [c for c in columnas_objetivo if c in df.columns]
    for _ in range(n_nulos):
        idx = random.randint(0, len(df) - 1)
        col = random.choice(cols)
        df.loc[idx, col] = np.nan
    return df


def generar_excel_lima():
    """
    Estilo Lima: nombres corporativos con guion bajo. Fechas YYYY-MM-DD. IDs C001.
    Errores: categorias con mayusculas/minusculas mezcladas, duplicados, nulos.
    """
    registros = generar_registros_base(50)
    registros = inyectar_duplicados(registros)

    df = pd.DataFrame(registros)
    df["fecha"] = df["fecha_dt"].apply(lambda d: d.strftime("%Y-%m-%d"))
    df["sucursal"] = "Lima"

    columnas = {
        "id_venta": "id_venta",
        "fecha": "fecha_venta",
        "sucursal": "sucursal",
        "id_cliente": "codigo_cliente",
        "nombre_cliente": "nombre_cliente",
        "producto": "producto",
        "categoria": "categoria",
        "cantidad": "cantidad",
        "precio_unitario": "precio_unitario",
        "total": "total",
    }
    df = df[list(columnas.keys())].copy()
    df.rename(columns=columnas, inplace=True)

    df = inyectar_nulos(df, ["nombre_cliente", "categoria", "cantidad"])

    mascara = df["categoria"].notna()
    indices = df[mascara].sample(n=min(5, mascara.sum()), random_state=45).index
    mezclas = ["TECNOLOGIA", "tecnologia", "Tecnologia ", "MUEBLES", "accesorios"]
    for i, idx in enumerate(indices):
        df.loc[idx, "categoria"] = mezclas[i % len(mezclas)]

    ruta = os.path.join(DIRECTORIO_SALIDA, "ventas_lima.xlsx")
    guardar_excel_seguro(df, ruta)
    return len(df)


def generar_excel_arequipa():
    """
    Estilo Arequipa: columnas en espanol con espacios y mayusculas.
    Fechas DD/MM/YYYY. IDs numericos sin prefijo. Productos en minusculas.
    Orden de columnas diferente.
    Errores: categorias invertidas (mayus/minus), duplicados, nulos.
    """
    registros = generar_registros_base(45)
    registros = inyectar_duplicados(registros)

    df = pd.DataFrame(registros)
    df["fecha"] = df["fecha_dt"].apply(lambda d: d.strftime("%d/%m/%Y"))
    df["sucursal"] = "Arequipa"
    df["id_cliente"] = df["id_cliente"].str.replace("C", "")
    df["producto"] = df["producto"].str.lower()
    df["categoria"] = df["categoria"].str.upper()

    columnas = {
        "sucursal": "CIUDAD",
        "fecha": "FECHA",
        "id_venta": "ID VENTA",
        "id_cliente": "ID CLIENTE",
        "nombre_cliente": "NOMBRE",
        "producto": "DESCRIPCION",
        "categoria": "TIPO",
        "cantidad": "UNIDADES",
        "precio_unitario": "PRECIO",
        "total": "IMPORTE",
    }
    df = df[list(columnas.keys())].copy()
    df.rename(columns=columnas, inplace=True)

    df = inyectar_nulos(df, ["NOMBRE", "UNIDADES", "PRECIO"])

    mascara = df["TIPO"].notna()
    indices = df[mascara].sample(n=min(4, mascara.sum()), random_state=46).index
    for idx in indices:
        val = str(df.loc[idx, "TIPO"])
        df.loc[idx, "TIPO"] = val.lower() if val.isupper() else val.upper()

    ruta = os.path.join(DIRECTORIO_SALIDA, "ventas_arequipa.xlsx")
    guardar_excel_seguro(df, ruta)
    return len(df)


def generar_excel_cusco():
    """
    Estilo Cusco: columnas CamelCase. Fechas YYYY/MM/DD. IDs truncados (sin C0).
    Productos con guiones en vez de espacios. Orden de columnas distinto.
    Errores: categorias con prefijos, duplicados, nulos.
    """
    registros = generar_registros_base(48)
    registros = inyectar_duplicados(registros)

    df = pd.DataFrame(registros)
    df["fecha"] = df["fecha_dt"].apply(lambda d: d.strftime("%Y/%m/%d"))
    df["sucursal"] = "Cusco"
    df["id_cliente"] = df["id_cliente"].str.replace("C0", "")
    df["producto"] = df["producto"].str.upper().str.replace(" ", "-")
    df["categoria"] = df["categoria"].apply(lambda x: f"CAT_{x.upper()}")

    columnas = {
        "id_venta": "NumeroVenta",
        "fecha": "FechaTransaccion",
        "sucursal": "Sucursal",
        "id_cliente": "ClienteID",
        "nombre_cliente": "ClienteNombre",
        "producto": "ProductoDescripcion",
        "categoria": "CategoriaProducto",
        "cantidad": "Cantidad",
        "precio_unitario": "Precio",
        "total": "TotalVenta",
    }
    df = df[list(columnas.keys())].copy()
    df.rename(columns=columnas, inplace=True)

    df = inyectar_nulos(df, ["ClienteNombre", "Cantidad", "Precio"])

    mascara = df["CategoriaProducto"].notna()
    indices = df[mascara].sample(n=min(3, mascara.sum()), random_state=47).index
    prefijos_erroneos = ["TECNOLOGIA ", "tecnologia", "TECNOLOGiA"]
    for i, idx in enumerate(indices):
        df.loc[idx, "CategoriaProducto"] = prefijos_erroneos[i % len(prefijos_erroneos)]

    ruta = os.path.join(DIRECTORIO_SALIDA, "ventas_cusco.xlsx")
    guardar_excel_seguro(df, ruta)
    return len(df)


def generar_todos():
    n_lima = generar_excel_lima()
    n_arequipa = generar_excel_arequipa()
    n_cusco = generar_excel_cusco()
    return {
        "lima": n_lima,
        "arequipa": n_arequipa,
        "cusco": n_cusco,
        "total": n_lima + n_arequipa + n_cusco,
    }


if __name__ == "__main__":
    resultado = generar_todos()
    print("Archivos generados en:", DIRECTORIO_SALIDA)
    for k, v in resultado.items():
        print(f"  {k}: {v} registros")
    print()
    for archivo in ["ventas_lima.xlsx", "ventas_arequipa.xlsx", "ventas_cusco.xlsx"]:
        ruta = os.path.join(DIRECTORIO_SALIDA, archivo)
        df = pd.read_excel(ruta, engine="openpyxl")
        print(f"{archivo}: {len(df)} filas, columnas: {list(df.columns)}")
