"""Motor sin IA: busca cada dato por su etiqueta. Gratis y sin internet.

Sirve de punto de comparación: muestra hasta dónde llegan las reglas fijas
y en qué tipo de factura hace falta un modelo.
"""
import re

import pdfplumber

from .campos import vacia

MONTO = r"(?:S/|US\$)?\s*([\d,]+\.\d{2})"
PATRONES = {
    "ruc": r"R\.?U\.?C\.?\s*:?\s*(\d+)",
    "numero": r"\b([FB]\d{3}-\d{8})\b",
    "fecha": r"(?:emisión:|Emitida el)\s*(\d{2}/\d{2}/\d{4})",
    "subtotal": r"(?:Subtotal:|Op\. gravada)\s*" + MONTO,
    "igv": r"(?:IGV \(18%\):|I\.G\.V\.)\s*" + MONTO,
    "total": r"^(?:Total:|Importe total)\s*" + MONTO,
}


def leer_texto(ruta):
    with pdfplumber.open(ruta) as pdf:
        return "\n".join(pagina.extract_text() or "" for pagina in pdf.pages)


def extraer(ruta):
    texto = leer_texto(ruta)
    datos = vacia()
    for campo, patron in PATRONES.items():
        hallado = re.search(patron, texto, re.MULTILINE)
        if hallado:
            datos[campo] = hallado.group(1)
    for campo in ("subtotal", "igv", "total"):
        if datos[campo]:
            datos[campo] = float(datos[campo].replace(",", ""))
    if datos["fecha"]:
        d, m, a = datos["fecha"].split("/")
        datos["fecha"] = f"{a}-{m}-{d}"
    emisor = re.search(r"Emisor: (.+?)(?: Cliente:|$)", texto, re.MULTILINE)
    datos["razon_social"] = emisor.group(1) if emisor else texto.split("\n")[0].strip()
    if re.search(r"SOLES|S/|\bPEN\b", texto):
        datos["moneda"] = "PEN"
    elif re.search(r"DÓLARES|US\$|\bUSD\b", texto):
        datos["moneda"] = "USD"
    return datos, {"tokens_entrada": 0, "tokens_salida": 0}
