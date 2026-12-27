"""Crea 20 facturas inventadas en PDF y la respuesta correcta de cada una.

Los RUC tienen el dígito verificador mal a propósito, para que no puedan
coincidir con los de una empresa real.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .campos import TASA_IGV

EMPRESAS = ["Papelería El Trazo S.A.C.", "Ferretería Doña Tuerca E.I.R.L.", "Café Neblina S.A.C.",
            "Transportes Pasito a Paso S.A.", "Imprenta La Tinta Feliz S.A.C.", "Botica Luna Verde E.I.R.L."]
PRODUCTOS = [("Papel bond A4", 14.5), ("Tornillos x 100", 9.9), ("Café molido 1 kg", 38.0),
             ("Flete local", 120.0), ("Impresión a color", 1.2), ("Alcohol 1 L", 11.8)]


def ruc_inventado(rng):
    base = "20" + "".join(str(rng.randint(0, 9)) for _ in range(8))
    pesos = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    correcto = (11 - sum(int(d) * p for d, p in zip(base, pesos)) % 11) % 10
    return base + str((correcto + 1) % 10)


def plata(monto):
    return f"{monto:,.2f}"


def disenio_a(c, f, items):
    """Etiquetas claras, una por línea."""
    c.setFont("Helvetica-Bold", 15); c.drawString(50, 780, f["razon_social"])
    c.setFont("Helvetica", 11)
    c.drawString(50, 760, f"RUC: {f['ruc']}")
    c.drawString(50, 740, f"FACTURA ELECTRÓNICA N° {f['numero']}")
    c.drawString(50, 720, f"Fecha de emisión: {f['fecha_texto']}")
    c.drawString(50, 700, f"Moneda: {'SOLES' if f['moneda'] == 'PEN' else 'DÓLARES'}")
    y = tabla(c, items, 660)
    for texto, clave in (("Subtotal", "subtotal"), ("IGV (18%)", "igv"), ("Total", "total")):
        c.drawString(350, y, f"{texto}:"); c.drawRightString(540, y, plata(f[clave])); y -= 18


def disenio_b(c, f, items):
    """Otros nombres para lo mismo y el RUC del cliente también a la vista."""
    c.setFont("Helvetica-Bold", 13); c.drawString(50, 790, "FACTURA"); c.drawRightString(540, 790, f["numero"])
    c.setFont("Helvetica", 10)
    c.drawString(50, 770, f"Emisor: {f['razon_social']}"); c.drawString(50, 755, f"R.U.C. {f['ruc']}")
    c.drawString(320, 770, "Cliente: Empresa Ficticia S.A.C."); c.drawString(320, 755, "R.U.C. 20999999990")
    c.drawString(50, 735, f"Emitida el {f['fecha_texto']}")
    y = tabla(c, items, 700)
    simbolo = "S/" if f["moneda"] == "PEN" else "US$"
    for texto, clave in (("Op. gravada", "subtotal"), ("I.G.V.", "igv"), ("Importe total", "total")):
        c.drawString(330, y, texto); c.drawRightString(540, y, f"{simbolo} {plata(f[clave])}"); y -= 16


def disenio_c(c, f, items):
    """Sin etiquetas junto a cada dato: los títulos van en una fila y los valores debajo."""
    c.setFont("Helvetica", 10)
    c.drawString(50, 790, f["razon_social"]); c.drawRightString(540, 790, f"{f['ruc']}")
    for x, t in ((50, "Documento"), (230, "Fecha"), (400, "Mon.")):
        c.drawString(x, 760, t)
    for x, t in ((50, f["numero"]), (230, f["fecha_texto"]), (400, f["moneda"])):
        c.drawString(x, 745, t)
    y = tabla(c, items, 710)
    for x, t in ((300, "Valor venta"), (400, "Impuesto"), (490, "A pagar")):
        c.drawString(x, y, t)
    for x, k in ((300, "subtotal"), (400, "igv"), (490, "total")):
        c.drawString(x, y - 15, plata(f[k]))


def tabla(c, items, y):
    c.drawString(50, y, "Descripción"); c.drawRightString(400, y, "Cant."); c.drawRightString(540, y, "Importe")
    for nombre, cantidad, importe in items:
        y -= 16
        c.drawString(50, y, nombre); c.drawRightString(400, y, str(cantidad)); c.drawRightString(540, y, plata(importe))
    return y - 35


def generar(carpeta, cantidad=20, semilla=7):
    carpeta = Path(carpeta)
    (carpeta / "facturas").mkdir(parents=True, exist_ok=True)
    rng = random.Random(semilla)
    respuestas = {}
    for i in range(1, cantidad + 1):
        items = []
        for nombre, precio in rng.sample(PRODUCTOS, rng.randint(1, 4)):
            n = rng.randint(1, 30)
            items.append((nombre, n, round(n * precio, 2)))
        subtotal = round(sum(x[2] for x in items), 2)
        igv = round(subtotal * TASA_IGV, 2)
        dia = date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))
        f = {"ruc": ruc_inventado(rng), "razon_social": rng.choice(EMPRESAS), "numero": f"F{rng.randint(1, 9):03d}-{rng.randint(1, 99999):08d}",
             "fecha": dia.isoformat(), "moneda": rng.choice(["PEN", "PEN", "PEN", "USD"]),
             "subtotal": subtotal, "igv": igv, "total": round(subtotal + igv, 2)}
        problema = None
        if i == 6:
            f["total"] = round(f["total"] + 100, 2); problema = "el total no cuadra"
        elif i == 10:
            f["ruc"] = f["ruc"][:10]; problema = "RUC de 10 dígitos"
        elif i == 15:
            f["fecha"] = "2031-03-15"; problema = "fecha futura"
        a, m, d = f["fecha"].split("-")
        nombre = f"factura_{i:02d}.pdf"
        # invariant: el mismo contenido da siempre el mismo PDF
        c = canvas.Canvas(str(carpeta / "facturas" / nombre), pagesize=A4, invariant=1)
        [disenio_a, disenio_b, disenio_c][i % 3](c, {**f, "fecha_texto": f"{d}/{m}/{a}"}, items)
        c.setFont("Helvetica-Oblique", 8); c.drawString(50, 40, "Documento inventado para una demostración. Sin valor tributario.")
        c.save()
        respuestas[nombre] = {"datos": f, "problema": problema, "disenio": "ABC"[i % 3]}
    (carpeta / "respuestas.json").write_text(json.dumps(respuestas, ensure_ascii=False, indent=2), encoding="utf-8")
    return respuestas
