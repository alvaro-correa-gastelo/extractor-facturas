"""Compara lo extraído con la respuesta correcta y mide los aciertos."""
import json
from pathlib import Path

from .campos import CAMPOS, MONTOS


def igual(campo, obtenido, correcto):
    if obtenido is None:
        return False
    if campo in MONTOS:
        return isinstance(obtenido, (int, float)) and abs(obtenido - correcto) < 0.005
    return " ".join(str(obtenido).split()).casefold() == " ".join(str(correcto).split()).casefold()


def evaluar(base, respuestas, motor="reglas"):
    respuestas = json.loads(Path(respuestas).read_text(encoding="utf-8"))
    filas = {f["archivo"]: f for f in base.execute("SELECT * FROM facturas WHERE motor = ?", (motor,))}
    if not filas:
        raise SystemExit(f"No hay facturas procesadas con el motor {motor}. Corre primero: procesar --motor {motor}")
    por_campo = dict.fromkeys(CAMPOS, 0)
    por_disenio = {}
    limpias = aprobadas = errores_colados = problemas = problemas_detectados = 0
    for archivo, esperado in respuestas.items():
        fila = filas.get(archivo)
        aciertos = [bool(fila) and igual(c, fila[c], esperado["datos"][c]) for c in CAMPOS]
        for campo, bien in zip(CAMPOS, aciertos):
            por_campo[campo] += bien
        grupo = por_disenio.setdefault(esperado["disenio"], [0, 0])
        grupo[0] += sum(aciertos); grupo[1] += len(aciertos)
        aprobada = bool(fila) and fila["estado"] == "ok"
        aprobadas += aprobada
        errores_colados += aprobada and (not all(aciertos) or esperado["problema"] is not None)
        if esperado["problema"]:
            problemas += 1
            problemas_detectados += bool(fila) and fila["estado"] == "revisar"
        else:
            limpias += 1
    n = len(respuestas)
    return {"facturas": n, "por_campo": {c: v / n for c, v in por_campo.items()},
            "por_disenio": {d: a / t for d, (a, t) in sorted(por_disenio.items())},
            "total": sum(por_campo.values()) / (n * len(CAMPOS)),
            "aprobadas": aprobadas, "limpias": limpias, "errores_colados": errores_colados,
            "problemas": problemas, "problemas_detectados": problemas_detectados,
            "tokens_entrada": sum(f["tokens_entrada"] or 0 for f in filas.values()),
            "tokens_salida": sum(f["tokens_salida"] or 0 for f in filas.values())}


def costo(resultado, precio_entrada, precio_salida):
    """Costo en dólares, con el precio por millón de tokens."""
    return (resultado["tokens_entrada"] * precio_entrada + resultado["tokens_salida"] * precio_salida) / 1_000_000


def informe(r, motor):
    lineas = [f"Motor: {motor} · {r['facturas']} facturas", "", "| Campo | Aciertos |", "|---|---:|"]
    lineas += [f"| {c} | {v:.0%} |" for c, v in r["por_campo"].items()]
    lineas += [f"| **Todos** | **{r['total']:.1%}** |", "", "| Diseño de factura | Aciertos |", "|---|---:|"]
    lineas += [f"| {d} | {v:.0%} |" for d, v in r["por_disenio"].items()]
    lineas += ["", f"- Aprobadas sin intervención: {r['aprobadas']} de {r['limpias']} facturas sin problema",
               f"- Facturas con un problema puesto a propósito y detectado: {r['problemas_detectados']} de {r['problemas']}",
               f"- Errores que pasaron como aprobados: {r['errores_colados']}"]
    return "\n".join(lineas)
