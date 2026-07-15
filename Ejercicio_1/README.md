# Andes Retail Peru S.A.C. - Pipeline ETL y Dashboard

**Curso:** Tecnologias de Informacion
**Laboratorio:** 11
**Ejercicio:** 1 - ETL, Visualizacion de Datos y Data Warehouse
**Caso:** Andes Retail Peru S.A.C.

---

## Descripcion

Sistema completo de ETL con las siguientes caracteristicas:

1. **Generador de datos sucios** - Crea 3 archivos Excel con estructuras de columnas completamente diferentes, simulando como cada sucursal registra sus ventas de forma independiente
2. **Pipeline ETL inteligente** - Detecta automaticamente la correspondencia de columnas por patrones regex. Funciona incluso si el usuario modifica los Excel
3. **Carga en Data Warehouse** - Consolida los datos limpios en una base SQLite (`andes_retail_dw.db`) que simula el Data Warehouse. Incluye indices para optimizar consultas
4. **Exportacion a CSV** - Genera `ventas_consolidadas.csv` listo para importar en Power BI
5. **Dashboard Streamlit** - Visualizacion interactiva con 4 pestañas de graficos Plotly + verificacion de carga en el DW

---

## Estructura del Proyecto

```
Ejercicio_1/
├── data_generator.py      # Genera 3 Excel con columnas diferentes
├── etl_pipeline.py        # Pipeline ETL con deteccion inteligente de columnas
├── app.py                 # Interfaz Streamlit (3 pasos + verificacion DW)
├── requirements.txt       # Dependencias
├── README.md              # Este archivo
├── datos_sucios/          # [Generado] Archivos Excel con errores
│   ├── ventas_lima.xlsx           # Lima: columnas corporativas
│   ├── ventas_arequipa.xlsx       # Arequipa: columnas en espanol con espacios
│   └── ventas_cusco.xlsx          # Cusco: columnas CamelCase
└── datos_limpios/         # [Generado] Datos consolidados
    ├── andes_retail_dw.db         # Data Warehouse (SQLite)
    └── ventas_consolidadas.csv    # CSV para Power BI
```

---

## Requisitos e Instalacion

```bash
cd Lab11/Ejercicio_1
python3 -m venv venv
source venv/bin/activate        # Linux / macOS / WSL
# venv\Scripts\activate         # Windows

pip install -r requirements.txt
streamlit run app.py
```

---

## Data Warehouse (SQLite)

El laboratorio pide cargar los datos en SQL Server. Como SQL Server requiere instalacion y credenciales, se utiliza **SQLite** como simulacion del Data Warehouse. La estructura es identica: base de datos relacional con tabla `ventas` e indices de busqueda.

### Verificar la carga

**Desde la app:** Despues de ejecutar el ETL, la seccion "Verificacion de Carga en Data Warehouse (SQLite)" muestra:
- Estado de la base de datos y archivo CSV
- Rutas de salida
- Conteo de registros, sucursales, categorias y ventas totales
- Indices creados en la base
- Consulta de ejemplo con los primeros 5 registros desde SQLite

**Desde Python:**
```python
import sqlite3, pandas as pd

conn = sqlite3.connect("datos_limpios/andes_retail_dw.db")
df = pd.read_sql("SELECT * FROM ventas", conn)
print(f"Registros: {len(df)}")
print(df.head())
conn.close()
```

**Con DB Browser for SQLite:**
1. Descargar desde https://sqlitebrowser.org/
2. Abrir `datos_limpios/andes_retail_dw.db`
3. Ir a la pestaña "Browse Data" y seleccionar la tabla `ventas`

**Con Power BI:**
1. Abrir Power BI Desktop
2. Obtener datos > Base de datos SQLite
3. Seleccionar `datos_limpios/andes_retail_dw.db`
4. Cargar la tabla `ventas`
5. Alternativa: importar `datos_limpios/ventas_consolidadas.csv`

### Estructura de la tabla `ventas`

| Columna | Tipo | Descripcion |
|---|---|---|
| `id_venta` | TEXT | Identificador unico de venta (V-0001) |
| `fecha` | TEXT | Fecha en formato YYYY-MM-DD |
| `sucursal` | TEXT | Lima, Arequipa o Cusco |
| `id_cliente` | TEXT | ID formateado CLI-XXXX |
| `nombre_cliente` | TEXT | Nombre completo del cliente |
| `producto` | TEXT | Nombre homologado del producto |
| `categoria` | TEXT | Tecnologia, Muebles o Accesorios |
| `cantidad` | INTEGER | Unidades vendidas |
| `precio_unitario` | REAL | Precio unitario en soles |
| `total` | REAL | Total de la venta en soles |

### Indices

- `idx_sucursal` - Optimiza consultas por sucursal
- `idx_fecha` - Optimiza consultas por fecha
- `idx_categoria` - Optimiza consultas por categoria
- `idx_id_cliente` - Optimiza consultas por cliente

---

## Como funciona la deteccion inteligente de columnas

Cada sucursal usa nombres de columna completamente distintos. El ETL no asume ningun nombre fijo. En su lugar, usa un **mapeo por patrones regex** que normaliza el nombre de cada columna y lo compara contra variantes conocidas:

| Columna canonica | Patrones que reconoce |
|---|---|
| `id_venta` | `id_venta`, `ID VENTA`, `NumeroVenta`, `numero_venta` |
| `fecha` | `fecha_venta`, `FECHA`, `FechaTransaccion`, `date` |
| `sucursal` | `sucursal`, `CIUDAD`, `Sucursal`, `tienda`, `city` |
| `id_cliente` | `codigo_cliente`, `ID CLIENTE`, `ClienteID`, `customer_id` |
| `nombre_cliente` | `nombre_cliente`, `NOMBRE`, `ClienteNombre`, `name` |
| `producto` | `producto`, `DESCRIPCION`, `ProductoDescripcion`, `item` |
| `categoria` | `categoria`, `TIPO`, `CategoriaProducto`, `type` |
| `cantidad` | `cantidad`, `UNIDADES`, `Cantidad`, `qty` |
| `precio_unitario` | `precio_unitario`, `PRECIO`, `Precio`, `price` |
| `total` | `total`, `IMPORTE`, `TotalVenta`, `amount` |

Si una columna no existe en el archivo, el ETL la crea como `None` y continua sin errores. Si el archivo tiene columnas extra, las ignora.

---

## Diferencias entre los 3 archivos Excel generados

| Caracteristica | Lima | Arequipa | Cusco |
|---|---|---|---|
| **Columnas** | `id_venta`, `fecha_venta`, `codigo_cliente`... | `ID VENTA`, `FECHA`, `CIUDAD`, `ID CLIENTE`... | `NumeroVenta`, `FechaTransaccion`, `ClienteID`... |
| **Formato fecha** | `2025-05-17` | `28/03/2025` | `2025/05/28` |
| **Formato ID cliente** | `C014` | `13` (solo numero) | `5` (truncado) |
| **Formato producto** | `Cable HDMI 2 Metros` | `teclado mecanico rgb` | `ESCRITORIO-DE-MADERA` |
| **Formato categoria** | `Accesorios` | `TECNOLOGIA` | `CAT_MUEBLES` |
| **Errores inyectados** | Duplicados, nulos, categorias mezcladas | Duplicados, nulos, categorias invertidas | Duplicados, nulos, categorias con prefijos |

---

## Pipeline ETL (7 etapas)

1. **Extraer** - Lee todos los `.xlsx` en `datos_sucios/`, detecta columnas automaticamente, ignora `~$` temporales de Excel
2. **Reportar calidad** - Cuenta nulos por columna, duplicados, registros por sucursal
3. **Limpiar duplicados** - Elimina filas con mismo `id_venta` + `sucursal`
4. **Estandarizar fechas** - Convierte cualquier formato a `YYYY-MM-DD` (soporta 9 formatos distintos)
5. **Homologar productos** - Normaliza nombres (minusculas, quita guiones, mapea variantes)
6. **Corregir categorias** - Normaliza a `Tecnologia`, `Muebles`, `Accesorios`
7. **Formatear IDs** - Convierte cualquier formato a `CLI-XXXX`
8. **Cargar en DW (SQLite)** - Crea tabla `ventas` con indices
9. **Exportar CSV** - Archivo optimizado para Power BI

---

## Dashboard (4 pestañas Plotly)

| Pestana | Visualizaciones |
|---|---|
| Ventas por Ciudad | Barras, pie chart, tabla con ticket promedio |
| Ventas por Categoria | Barras, pie chart, barras agrupadas por sucursal |
| Productos mas Vendidos | Barras generales, top 5, tabla de unidades vendidas |
| Clientes Top | Top 10 por volumen, top 10 por frecuencia, tabla completa |

---

## Guia de Uso

1. **Paso 1** - Clic en "Generar Datos Sucios" en el panel lateral
2. **Paso 2** - Clic en "Ejecutar Proceso ETL" (muestra metricas de calidad + verificacion de carga en SQLite)
3. **Paso 3** - El dashboard se habilita automaticamente con los 4 tabs

Si modificas manualmente los archivos Excel en `datos_sucios/`, el ETL los leera y detectara las columnas automaticamente siempre que los nombres sigan alguno de los patrones reconocidos. Si el archivo original esta bloqueado (abierto en Excel), el generador crea automaticamente una copia `_nuevo.xlsx`.
