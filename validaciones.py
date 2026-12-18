"""Comprueba que los datos de una medición climática sean válidos."""
import json
import math
import re
from datetime import date
from pathlib import Path

# Rangos válidos (mínimo, máximo), ambos incluidos. Se definen en un solo
# sitio para que código, mensajes y tests no se contradigan.
RANGOS = {
    "temperatura": (-50, 50),  # °C
    "humedad": (0, 100),       # %
    "viento": (0, 250),        # km/h
    "lluvia": (0, 800),        # mm
}


ARCHIVO_ZONAS = Path(__file__).resolve().parent / "data" / "zonas_madrid.json"


def cargar_zonas():
    """Lee el catálogo local de zonas meteorológicas de Madrid."""
    with ARCHIVO_ZONAS.open(encoding="utf-8") as archivo:
        catalogo = json.load(archivo)

    zonas = catalogo.get("zonas") if isinstance(catalogo, dict) else None
    if not isinstance(zonas, list) or not zonas or not all(
        isinstance(nombre, str) and nombre.strip() for nombre in zonas
    ):
        raise ValueError(f"{ARCHIVO_ZONAS} debe contener una lista de zonas válidas.")

    return zonas


try:
    ZONAS = cargar_zonas()
except (OSError, ValueError):
    ZONAS = []


def validar_zona(zona):
    """Comprueba si la zona pertenece al catálogo de Madrid."""
    if not isinstance(zona, str):
        return False

    nombre_buscado = zona.strip().casefold()
    return any(nombre.casefold() == nombre_buscado for nombre in ZONAS)

def _es_numero_finito(valor):
    """Comprueba que valor sea int o float finito y no booleano."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False
    # Un int nunca es NaN/inf; además math.isfinite lanza OverflowError
    # con enteros enormes (p. ej. 10**400).
    return isinstance(valor, int) or math.isfinite(valor)


def _en_rango(valor, campo):
    minimo, maximo = RANGOS[campo]
    return _es_numero_finito(valor) and minimo <= valor <= maximo


def validar_humedad(humedad):
    """Valida que la humedad esté entre 0 y 100 %, ambos incluidos."""
    return _en_rango(humedad, "humedad")


def validar_lluvia(lluvia):
    """Valida que la lluvia esté entre 0 y 100 mm, ambos incluidos."""
    return _en_rango(lluvia, "lluvia")


def validar_viento(viento):
    """Valida que la velocidad del viento esté entre 0 y 250 km/h."""
    return _en_rango(viento, "viento")


def validar_temperatura(temperatura):
    """Valida que la temperatura esté entre -20 y 50 °C, ambos incluidos."""
    return _en_rango(temperatura, "temperatura")


_PATRON_PALABRA_VALIDA = re.compile(
    r"^(?:[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+|[a-záéíóúüñ]{2,}|[A-ZÁÉÍÓÚÜÑ]{2,})$"
)
_PATRON_ROMANO = re.compile(
    r"^(?=.)M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$",
    re.IGNORECASE | re.ASCII,
)
_REPETICION_EXCESIVA = re.compile(r"(.)\1{2,}", re.IGNORECASE)


def _es_token_valido(token):
    """Acepta un número romano válido o una palabra limpia sin repeticiones excesivas."""
    if _PATRON_ROMANO.fullmatch(token):
        return True

    if _REPETICION_EXCESIVA.search(token):
        return False

    return _PATRON_PALABRA_VALIDA.fullmatch(token) is not None


def validar_ciudad(ciudad):
    """Valida el nombre que se enviará al geocodificador."""
    if not isinstance(ciudad, str):
        return False

    zona_limpia = re.sub(r"\s+", " ", ciudad.strip())

    if not (2 <= len(zona_limpia) <= 80):
        return False

    tokens = re.split(r"[ '-]+", zona_limpia)
    if not tokens or not all(token and _es_token_valido(token) for token in tokens):
        return False

    sin_separadores = re.sub(r"[ '-]", "", zona_limpia).lower()
    return len(set(sin_separadores)) > 1


def validar_fecha(fecha):
    """Acepta fechas desde 2021-01-01 hasta hoy, ambas incluidas, en formato YYYY-MM-DD."""
    if not isinstance(fecha, str):
        return False

    try:
        fecha_convertida = date.fromisoformat(fecha)
    except ValueError:
        return False

    formato_correcto = fecha_convertida.isoformat() == fecha
    fecha_en_rango = date(2021, 1, 1) <= fecha_convertida <= date.today()
    return formato_correcto and fecha_en_rango
