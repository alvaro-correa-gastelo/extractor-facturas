"""Los datos que se sacan de cada factura."""

CAMPOS = ["ruc", "razon_social", "numero", "fecha", "moneda", "subtotal", "igv", "total"]
MONTOS = ["subtotal", "igv", "total"]
TASA_IGV = 0.18


def vacia():
    """Una factura sin datos: lo que no se encuentra queda en None, no se inventa."""
    return {campo: None for campo in CAMPOS}
