"""Guarda en SQLite y exporta a Excel."""
import hashlib
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .campos import CAMPOS

COLUMNAS = ["archivo", *CAMPOS, "estado", "motivos", "motor", "tokens_entrada", "tokens_salida"]


def huella(ruta):
    """Identifica el archivo por su contenido, no por su nombre."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def abrir(ruta):
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    base = sqlite3.connect(ruta)
    base.row_factory = sqlite3.Row
    base.execute(f"""CREATE TABLE IF NOT EXISTS facturas (
        huella TEXT, {', '.join(COLUMNAS)}, PRIMARY KEY (huella, motor))""")
    return base


def ya_procesada(base, huella_archivo, motor):
    return base.execute("SELECT 1 FROM facturas WHERE huella = ? AND motor = ? AND estado != 'error'",
                        (huella_archivo, motor)).fetchone() is not None


def numero_repetido(base, datos, motor):
    """La misma factura en otro archivo, por ejemplo escaneada dos veces."""
    if not (datos["ruc"] and datos["numero"]):
        return False
    return base.execute("SELECT 1 FROM facturas WHERE ruc = ? AND numero = ? AND motor = ?",
                        (datos["ruc"], datos["numero"], motor)).fetchone() is not None


def guardar(base, huella_archivo, fila):
    marcas = ", ".join("?" * (len(COLUMNAS) + 1))
    base.execute(f"INSERT OR REPLACE INTO facturas (huella, {', '.join(COLUMNAS)}) VALUES ({marcas})",
                 [huella_archivo] + [fila.get(c) for c in COLUMNAS])
    base.commit()


def exportar(base, ruta, motor):
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Facturas"
    hoja.append(COLUMNAS)
    for celda in hoja[1]:
        celda.font = Font(bold=True)
    amarillo = PatternFill("solid", fgColor="FFF2CC")
    for fila in base.execute(f"SELECT {', '.join(COLUMNAS)} FROM facturas WHERE motor = ? ORDER BY archivo", (motor,)):
        # Un texto que empieza con "=" no debe convertirse en fórmula
        hoja.append(["'" + v if isinstance(v, str) and v[:1] in "=+-@" and v else v for v in fila])
        if fila["estado"] != "ok":
            for celda in hoja[hoja.max_row]:
                celda.fill = amarillo
    hoja.freeze_panes = "B2"
    hoja.auto_filter.ref = hoja.dimensions
    for columna, ancho in zip("ABCDEFGHIJK", (18, 14, 34, 16, 12, 9, 11, 11, 11, 10, 46)):
        hoja.column_dimensions[columna].width = ancho
    libro.save(ruta)
