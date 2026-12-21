"""Carga y valida la configuración externa de EcoClima."""
import json
import logging
import math
import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

logger = logging.getLogger(__name__)
ARCHIVO_CONFIG = Path(__file__).resolve().parents[1] / "config.json"
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class ErrorConfiguracion(ValueError):
    """Indica que la configuración del proyecto falta o no es válida."""


def _error(mensaje):
    """Registra un error sin incluir secretos y lo devuelve como excepción."""
    logger.error("Configuración inválida: %s", mensaje)
    raise ErrorConfiguracion(mensaje)


def _es_numero_finito(valor):
    """Comprueba que un valor sea numérico, finito y no booleano."""
    return (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and math.isfinite(valor)
    )


def cargar_configuracion(ruta=ARCHIVO_CONFIG):
    """Lee y valida URLs, zonas, coordenadas, umbrales y nombres de secretos.

    Args:
        ruta: Ruta al archivo JSON de configuración.

    Returns:
        Un diccionario validado listo para usar por la aplicación.

    Raises:
        ErrorConfiguracion: Si el archivo o cualquiera de sus valores no es válido.
    """
    try:
        with Path(ruta).open(encoding="utf-8") as archivo:
            config = json.load(archivo)
    except FileNotFoundError:
        _error(f"no se encuentra {ruta}; restaura el archivo config.json de ejemplo.")
    except json.JSONDecodeError as error:
        _error(f"{ruta} no contiene JSON válido (línea {error.lineno}, columna {error.colno}).")
    except OSError:
        _error(f"no se puede leer {ruta}; comprueba la ruta y los permisos.")

    if not isinstance(config, dict):
        _error("la raíz debe ser un objeto JSON.")
    api = config.get("api")
    if not isinstance(api, dict):
        _error("'api' debe ser un objeto.")
    if not isinstance(api.get("provider"), str) or not api["provider"].strip():
        _error("'api.provider' debe ser un nombre no vacío.")
    for campo in ("forecast_url", "archive_url", "geocoding_url"):
        url = api.get(campo)
        partes = urlparse(url) if isinstance(url, str) else None
        if not partes or partes.scheme != "https" or not partes.netloc:
            _error(f"'api.{campo}' debe ser una URL HTTPS válida.")
    timeout = api.get("timeout_seconds")
    if not _es_numero_finito(timeout) or timeout <= 0:
        _error("'api.timeout_seconds' debe ser un número mayor que cero.")

    zonas = config.get("zonas")
    if not isinstance(zonas, list) or not zonas:
        _error("'zonas' debe ser una lista no vacía.")
    nombres = []
    for indice, zona in enumerate(zonas, start=1):
        if not isinstance(zona, dict):
            _error(f"la zona {indice} debe ser un objeto.")
        nombre = zona.get("nombre")
        latitud, longitud = zona.get("latitud"), zona.get("longitud")
        if not isinstance(nombre, str) or not nombre.strip():
            _error(f"la zona {indice} necesita un nombre no vacío.")
        if not _es_numero_finito(latitud) or not -90 <= latitud <= 90:
            _error(f"la latitud de la zona '{nombre}' debe estar entre -90 y 90.")
        if not _es_numero_finito(longitud) or not -180 <= longitud <= 180:
            _error(f"la longitud de la zona '{nombre}' debe estar entre -180 y 180.")
        nombres.append(nombre.strip())
    if len({nombre.casefold() for nombre in nombres}) != len(nombres):
        _error("los nombres de las zonas deben ser únicos.")

    umbrales = config.get("umbrales")
    campos_umbrales = ("calor", "calor_extremo_trabajadores", "viento", "lluvia")
    if not isinstance(umbrales, dict) or any(
        not _es_numero_finito(umbrales.get(campo)) or umbrales[campo] < 0
        for campo in campos_umbrales
    ):
        _error("'umbrales' debe incluir valores numéricos no negativos para calor, calor_extremo_trabajadores, viento y lluvia.")

    credenciales = config.get("credenciales_entorno", [])
    if not isinstance(credenciales, list) or not all(
        isinstance(nombre, str) and nombre.isidentifier() and nombre.upper() == nombre
        for nombre in credenciales
    ):
        _error("'credenciales_entorno' debe ser una lista de nombres de variables de entorno.")

    return config


CONFIGURACION = cargar_configuracion()


def obtener_credencial(nombre, configuracion=None):
    """Lee un secreto permitido desde el entorno sin registrar su contenido."""
    config = configuracion or CONFIGURACION
    if nombre not in config.get("credenciales_entorno", []):
        raise ErrorConfiguracion(f"'{nombre}' no está declarado como credencial de entorno.")
    return os.environ.get(nombre)
