"""Une los pasos: leer, extraer, validar y guardar."""
from pathlib import Path

from . import almacen, gemini, reglas
from .campos import vacia
from .validar import validar

MOTORES = {"reglas": reglas.extraer, "gemini": gemini.extraer}


def procesar(carpeta, base, motor="reglas", extraer=None):
    extraer = extraer or MOTORES[motor]
    cuenta = {"ok": 0, "revisar": 0, "error": 0, "repetidas": 0}
    for ruta in sorted(Path(carpeta).glob("*.pdf")):
        huella = almacen.huella(ruta)
        if almacen.ya_procesada(base, huella, motor):
            cuenta["repetidas"] += 1
            continue
        try:
            datos, uso = extraer(ruta)
            motivos = validar(datos)
            if almacen.numero_repetido(base, datos, motor):
                motivos.append("ya existe una factura con ese RUC y número")
            estado = "revisar" if motivos else "ok"
        except Exception as error:  # un archivo dañado no debe frenar al resto
            datos, uso, motivos, estado = vacia(), {}, [f"no se pudo leer: {error}"], "error"
        almacen.guardar(base, huella, {**datos, **uso, "archivo": ruta.name, "motor": motor,
                                       "estado": estado, "motivos": "; ".join(motivos)})
        cuenta[estado] += 1
    return cuenta
