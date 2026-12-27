import json
import shutil
from datetime import date

import pytest
from openpyxl import load_workbook

from extractor import almacen, gemini
from extractor.evaluar import costo, evaluar
from extractor.generar import generar
from extractor.proceso import procesar
from extractor.validar import validar

BUENA = {"ruc": "20123456789", "razon_social": "Prueba S.A.C.", "numero": "F001-00000001", "fecha": "2026-05-10",
         "moneda": "PEN", "subtotal": 100.0, "igv": 18.0, "total": 118.0}
USO = {"tokens_entrada": 1000, "tokens_salida": 100}
HOY = date(2026, 12, 26)


@pytest.fixture
def datos(tmp_path):
    generar(tmp_path / "datos")
    return tmp_path / "datos"


@pytest.fixture
def base(tmp_path):
    b = almacen.abrir(tmp_path / "f.db")
    yield b
    b.close()


def test_factura_correcta_pasa():
    assert validar(BUENA, HOY) == []


@pytest.mark.parametrize("cambio, motivo", [
    ({"total": 218.0}, "subtotal más IGV no da el total"),
    ({"igv": 10.0, "total": 110.0}, "el IGV no es el 18 %"),
    ({"ruc": "2012345678"}, "el RUC no tiene 11 dígitos o empieza mal"),
    ({"fecha": "2026-02-30"}, "la fecha no existe"),
    ({"fecha": "2031-01-01"}, "la fecha es futura"),
    ({"numero": None}, "falta numero"),
    ({"total": "118"}, "algún monto no es un número"),
])
def test_cada_error_da_su_motivo(cambio, motivo):
    assert motivo in validar({**BUENA, **cambio}, HOY)


def test_procesar_dos_veces_no_duplica(datos, base):
    procesar(datos / "facturas", base)
    segunda = procesar(datos / "facturas", base)
    assert segunda["repetidas"] == 20
    assert base.execute("SELECT COUNT(*) FROM facturas").fetchone()[0] == 20


def test_mismo_archivo_con_otro_nombre_no_duplica(datos, base):
    shutil.copy(datos / "facturas" / "factura_01.pdf", datos / "facturas" / "copia.pdf")
    assert procesar(datos / "facturas", base)["repetidas"] == 1


def test_mismo_numero_en_otro_archivo_va_a_revision(datos, base):
    procesar(datos / "facturas", base, extraer=lambda ruta: (dict(BUENA), USO))
    estados = [f["estado"] for f in base.execute("SELECT estado FROM facturas ORDER BY archivo")]
    assert estados.count("ok") == 1 and estados.count("revisar") == 19


def test_archivo_danado_no_frena_al_resto(datos, base):
    (datos / "facturas" / "rota.pdf").write_bytes(b"esto no es un pdf")
    cuenta = procesar(datos / "facturas", base)
    assert cuenta["error"] == 1 and cuenta["ok"] + cuenta["revisar"] == 20


def test_la_api_se_corta_y_se_recupera():
    respuestas = [ConnectionError(), ConnectionError(), (json.dumps(BUENA), USO)]
    esperas = []

    def llamar(_):
        r = respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    datos, uso = gemini.extraer("x.pdf", llamar, esperar=esperas.append)
    assert datos == BUENA and uso == USO and esperas == [1, 2]


def test_respuesta_que_no_es_json_se_rinde_tras_tres_reintentos():
    llamadas = []

    def llamar(_):
        llamadas.append(1)
        return "Claro, aquí tienes la factura", USO

    with pytest.raises(RuntimeError, match="3 reintentos"):
        gemini.extraer("x.pdf", llamar, esperar=lambda s: None)
    assert len(llamadas) == 4


def test_una_falla_de_la_api_se_reintenta_en_la_siguiente_corrida(datos, base):
    def falla(_):
        raise RuntimeError("sin conexión")

    assert procesar(datos / "facturas", base, extraer=falla)["error"] == 20
    assert procesar(datos / "facturas", base)["repetidas"] == 0


def test_ningun_error_pasa_como_aprobado(datos, base):
    procesar(datos / "facturas", base)
    r = evaluar(base, datos / "respuestas.json")
    assert r["errores_colados"] == 0 and r["problemas_detectados"] == 3
    motivos = {f["archivo"]: f["motivos"] for f in base.execute("SELECT archivo, motivos FROM facturas")}
    assert motivos["factura_06.pdf"] == "subtotal más IGV no da el total"
    assert motivos["factura_10.pdf"] == "el RUC no tiene 11 dígitos o empieza mal"
    assert motivos["factura_15.pdf"] == "la fecha es futura"


def test_excel_marca_las_que_hay_que_revisar(datos, base, tmp_path):
    procesar(datos / "facturas", base)
    almacen.exportar(base, tmp_path / "f.xlsx", "reglas")
    hoja = load_workbook(tmp_path / "f.xlsx").active
    assert hoja.max_row == 21
    assert hoja["A7"].fill.fgColor.rgb.endswith("FFF2CC")  # factura_06: el total no cuadra


def test_costo_por_tokens():
    assert costo({"tokens_entrada": 1_000_000, "tokens_salida": 500_000}, 0.30, 2.50) == pytest.approx(1.55)
