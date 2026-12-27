# Extractor de facturas con control de calidad

[![pruebas](https://github.com/alvaro-correa-gastelo/extractor-facturas/actions/workflows/pruebas.yml/badge.svg)](https://github.com/alvaro-correa-gastelo/extractor-facturas/actions/workflows/pruebas.yml)

Lee facturas en PDF, saca 8 datos de cada una y revisa que cuadren antes de darlas por buenas. Lo dudoso queda marcado para revisión, con el motivo. El resultado se guarda en SQLite y Excel.

![Tres diseños de factura inventados](docs/tres_disenios.png)

Los tres diseños del repositorio. Las dos primeras llevan un error a propósito: el total no cuadra en la primera y al RUC de la segunda le falta un dígito.

Todas las facturas son inventadas: empresas, montos y RUC. Los RUC llevan mal el dígito verificador a propósito, para que no coincidan con los de una empresa real.

## Cómo funciona

```mermaid
flowchart LR
    A[PDF] --> B{¿Ya se procesó?}
    B -- sí --> C[Se omite]
    B -- no --> D[Extraer: reglas o Gemini]
    D --> E{¿Los datos cuadran?}
    E -- sí --> F[ok]
    E -- no --> G[revisar, con el motivo]
    F --> H[(SQLite y Excel)]
    G --> H
```

Hay dos formas de extraer, con la misma validación después:

- **`reglas`**: busca cada dato por su etiqueta. Es gratis y funciona sin internet.
- **`gemini`**: envía el PDF a Gemini y pide los datos en un formato JSON fijo.

## Pruébalo

Necesitas Python 3.12.

```
git clone https://github.com/alvaro-correa-gastelo/extractor-facturas
cd extractor-facturas
pip install -r requirements.txt
python -m extractor procesar
python -m extractor evaluar
```

Para usar Gemini, copia `.env.example` como `.env`, pon tu clave y agrega `--motor gemini` a los dos últimos comandos.

## Resultados

Medidos con el motor de reglas sobre las 20 facturas del repositorio:

| Diseño de factura | Datos correctos |
|---|---:|
| A: etiquetas claras | 100 % |
| B: otros nombres para los mismos datos | 100 % |
| C: títulos en una fila y valores debajo | 25 % |
| **Total** | **73.8 %** |

- De las 17 facturas sin problema, 10 se aprobaron solas. Las otras 7 son del diseño C y quedaron en revisión.
- Las 3 facturas con un error puesto a propósito se detectaron: un total que no cuadra, un RUC de 10 dígitos y una fecha futura.
- **Ningún dato equivocado pasó como aprobado.**

Las reglas se escribieron conociendo los diseños A y B, así que ese 100 % no se puede esperar en facturas de otro formato. El diseño C muestra dónde se quedan cortas, y ahí es donde tiene sentido probar un modelo.

**Pendiente:** el motor de Gemini está escrito y probado con respuestas simuladas, pero todavía no lo medí con la API real.

## Qué controla

| Situación | Qué hace |
|---|---|
| El mismo archivo llega dos veces, aunque cambie de nombre | Lo omite |
| Otro archivo trae el mismo RUC y número | `revisar` |
| Subtotal más IGV no da el total | `revisar` |
| Falta un dato o la fecha no existe | `revisar` |
| La API falla o no devuelve JSON | Reintenta 3 veces, esperando 1, 2 y 4 segundos |
| Un PDF está dañado | Queda como `error` y sigue con el resto |

Se comprueba con `python -m pytest`.

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `extractor/generar.py` | Crea las facturas y sus respuestas correctas |
| `extractor/reglas.py` y `gemini.py` | Los dos motores |
| `extractor/validar.py` | Las reglas de control |
| `extractor/almacen.py` | SQLite y Excel |
| `extractor/evaluar.py` | Mide aciertos y costo |

## Límites

- Solo facturas con texto. Con las reglas, un PDF escaneado no se puede leer.
- Asume IGV de 18 % en toda la factura; no maneja productos exonerados, descuentos ni detracciones.
- Veinte facturas inventadas sirven para probar el proceso, no para prometer un porcentaje con documentos reales.

## Autoría

Proyecto de Álvaro Correa, desarrollado con asistencia de IA (Claude Code). Licencia MIT.
