"""Comandos: generar, procesar y evaluar."""
import argparse
import os
from pathlib import Path

from . import almacen
from .evaluar import costo, evaluar, informe
from .generar import generar
from .proceso import MOTORES, procesar


def cargar_env(ruta=".env"):
    if Path(ruta).exists():
        for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
            clave, signo, valor = linea.partition("=")
            if signo and valor.strip() and not clave.lstrip().startswith("#"):
                os.environ.setdefault(clave.strip(), valor.strip())


def main():
    p = argparse.ArgumentParser(prog="extractor", description="Extrae y valida datos de facturas en PDF")
    p.add_argument("accion", choices=["generar", "procesar", "evaluar"])
    p.add_argument("--motor", choices=list(MOTORES), default="reglas")
    p.add_argument("--datos", default="datos", help="carpeta con facturas/ y respuestas.json")
    p.add_argument("--salida", default="salida")
    a = p.parse_args()
    cargar_env()

    if a.accion == "generar":
        print(f"{len(generar(a.datos))} facturas inventadas en {a.datos}/facturas")
        return
    if a.accion == "procesar" and a.motor == "gemini" and not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit("Falta GEMINI_API_KEY. Copia .env.example como .env o usa --motor reglas.")
    base = almacen.abrir(Path(a.salida) / "facturas.db")
    if a.accion == "procesar":
        cuenta = procesar(Path(a.datos) / "facturas", base, a.motor)
        excel = Path(a.salida) / f"facturas_{a.motor}.xlsx"
        almacen.exportar(base, excel, a.motor)
        print(" · ".join(f"{k}: {v}" for k, v in cuenta.items()), f"\nExcel: {excel}")
    else:
        r = evaluar(base, Path(a.datos) / "respuestas.json", a.motor)
        print(informe(r, a.motor))
        entrada, salida = os.environ.get("PRECIO_ENTRADA"), os.environ.get("PRECIO_SALIDA")
        if r["tokens_entrada"] and entrada and salida:
            total = costo(r, float(entrada), float(salida))
            print(f"- Costo: US$ {total:.4f} en total, US$ {total / r['facturas'] * 1000:.2f} por cada 1 000 facturas")


if __name__ == "__main__":
    main()
