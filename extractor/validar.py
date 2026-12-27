"""Revisa los datos extraídos. Si algo no cuadra, la factura va a revisión con el motivo."""
import re
from datetime import date

from .campos import CAMPOS, MONTOS, TASA_IGV

TOLERANCIA = 0.02  # céntimos de diferencia por redondeo


def validar(datos, hoy=None):
    hoy = hoy or date.today()
    motivos = [f"falta {campo}" for campo in CAMPOS if datos.get(campo) in (None, "")]

    if datos.get("ruc") and not re.fullmatch(r"(10|15|16|17|20)\d{9}", str(datos["ruc"])):
        motivos.append("el RUC no tiene 11 dígitos o empieza mal")
    if datos.get("moneda") and datos["moneda"] not in ("PEN", "USD"):
        motivos.append("moneda desconocida")
    if datos.get("fecha"):
        try:
            if date.fromisoformat(str(datos["fecha"])) > hoy:
                motivos.append("la fecha es futura")
        except ValueError:
            motivos.append("la fecha no existe")

    montos = [datos.get(c) for c in MONTOS]
    if all(isinstance(m, (int, float)) and not isinstance(m, bool) for m in montos):
        subtotal, igv, total = montos
        if min(montos) < 0:
            motivos.append("hay montos negativos")
        if abs(subtotal + igv - total) > TOLERANCIA:
            motivos.append("subtotal más IGV no da el total")
        if abs(subtotal * TASA_IGV - igv) > TOLERANCIA:
            motivos.append("el IGV no es el 18 %")
    elif all(m is not None for m in montos):
        motivos.append("algún monto no es un número")
    return motivos
