"""Consulta y transformación de datos meteorológicos de Open-Meteo."""

import requests

from .configuracion import CONFIGURACION
from .validaciones import (
    normalizar_zona,
    validar_fecha,
    validar_temperatura,
    validar_humedad,
    validar_viento,
    validar_lluvia,
)

TIEMPO_ESPERA = CONFIGURACION["api"]["timeout_seconds"]

# NUEVO (PB-03): identificación de ProMeteo en las peticiones HTTP.
CABECERAS = {"User-Agent": "ProMeteo/0.1 (ingesta-climatica)"}

# NUEVO (PB-07): campos y unidades del modelo meteorológico diario.
CAMPOS_DIARIOS = (
    "time",
    "temperature_2m_mean",
    "relative_humidity_2m_mean",
    "wind_speed_10m_max",
    "precipitation_sum",
)

UNIDADES_ESPERADAS = {
    "temperature_2m_mean": "°C",
    "relative_humidity_2m_mean": "%",
    "wind_speed_10m_max": "km/h",
    "precipitation_sum": "mm",
}


# MODIFICADO (PB-03): gestión específica de errores HTTP y timeout.
def _consultar_json(url):
    """Realiza una consulta HTTP y devuelve un diccionario JSON."""
    try:
        respuesta = requests.get(
            url, headers=CABECERAS, timeout=TIEMPO_ESPERA
        )
        codigo_estado = getattr(respuesta, "status_code", None)

        if codigo_estado == 429:
            print(
                "Límite de peticiones alcanzado en Open-Meteo "
                "(HTTP 429). Inténtalo más tarde."
            )
            return None

        if codigo_estado == 503:
            print(
                "Servicio de Open-Meteo no disponible "
                "temporalmente (HTTP 503)."
            )
            return None

        respuesta.raise_for_status()

    except requests.Timeout as error:
        print(f"Tiempo de espera agotado al consultar Open-Meteo: {error}")
        return None

    except (requests.RequestException, ImportError) as error:
        print(f"No se pudo consultar Open-Meteo: {error}")
        return None

    try:
        datos = respuesta.json()
    except ValueError:
        datos = None

    if not isinstance(datos, dict):
        print("Open-Meteo devolvió una respuesta no válida.")
        return None

    return datos


def obtener_coordenadas(ciudad):
    """Obtiene las coordenadas geográficas de una ciudad."""
    url = f"{CONFIGURACION['api']['geocoding_url']}?name={ciudad}"
    datos = _consultar_json(url)

    if datos is None:
        return None

    resultados = datos.get("results")

    if not resultados:
        print(
            "\nNo se encontraron datos para esa zona.\n"
            "Prueba con el nombre de una ciudad, municipio, "
            "provincia o país.\n"
            "Ejemplos: Getafe, Madrid, Toledo, España.\n"
        )
        return None

    if not isinstance(resultados, list) or not isinstance(
        resultados[0], dict
    ):
        print("Open-Meteo devolvió coordenadas no válidas.")
        return None

    lugar = resultados[0]

    if not all(
        isinstance(lugar.get(campo), (int, float))
        for campo in ("latitude", "longitude")
    ):
        print("Open-Meteo devolvió coordenadas no válidas.")
        return None

    return lugar["latitude"], lugar["longitude"]


# NUEVO (PB-07): validación común de la estructura de datos diarios.
def _obtener_datos_diarios(datos):
    """Comprueba la estructura de las listas de datos diarios."""
    if not isinstance(datos, dict):
        return None

    daily = datos.get("daily")

    if not isinstance(daily, dict):
        return None

    if not all(
        isinstance(daily.get(campo), list) for campo in CAMPOS_DIARIOS
    ):
        return None

    if not all(
        len(daily[campo]) == len(daily["time"]) for campo in CAMPOS_DIARIOS
    ):
        return None

    return daily


# MODIFICADO (PB-07): reutilización de la validación estructural.
def mostrar_datos_openmeteo(datos, ciudad):
    """Muestra los datos originales de Open-Meteo en consola."""
    daily = _obtener_datos_diarios(datos)

    if daily is None:
        print("Open-Meteo devolvió datos diarios incompletos.")
        return

    print(f"\n=== HISTÓRICO METEOROLÓGICO DE {ciudad.upper()} ===\n")

    print(
        f"{'Fecha':<12}"
        f"{'Temp (°C)':<12}"
        f"{'Humedad (%)':<14}"
        f"{'Viento':<12}"
        f"{'Lluvia':<12}"
    )

    print("-" * 62)

    for fila in zip(*(daily[campo] for campo in CAMPOS_DIARIOS)):
        textos = ["N/D" if valor is None else str(valor) for valor in fila]

        print(
            f"{textos[0]:<12}"
            f"{textos[1]:<12}"
            f"{textos[2]:<14}"
            f"{textos[3]:<12}"
            f"{textos[4]:<12}"
        )


# MODIFICADO (PB-03 / PB-07): zona horaria y unidades explícitas.
def obtener_datos_openmeteo(ciudad, fecha_inicio, fecha_fin):
    """Consulta datos meteorológicos históricos diarios."""
    coordenadas = obtener_coordenadas(ciudad)

    if coordenadas is None:
        return None

    latitud, longitud = coordenadas

    url = (
        f"{CONFIGURACION['api']['archive_url']}?"
        f"latitude={latitud}"
        f"&longitude={longitud}"
        f"&start_date={fecha_inicio}"
        f"&end_date={fecha_fin}"
        f"&daily=temperature_2m_mean,"
        f"precipitation_sum,"
        f"wind_speed_10m_max,"
        f"relative_humidity_2m_mean"
        f"&temperature_unit=celsius"
        f"&wind_speed_unit=kmh"
        f"&precipitation_unit=mm"
        f"&timezone=Europe/Madrid"
    )

    return _consultar_json(url)


# NUEVO (PB-07): transformación al modelo interno común de ProMeteo.
def transformar_datos_openmeteo(datos, ciudad):
    """Convierte los datos diarios al modelo interno de ProMeteo.

    Descarta mediciones incompletas o inválidas.
    Devuelve una lista de registros normalizados.
    """
    zona = normalizar_zona(ciudad)

    if zona is None:
        print(f"Zona fuera del catálogo: {ciudad}")
        return []

    daily = _obtener_datos_diarios(datos)

    if daily is None:
        print("Open-Meteo devolvió datos diarios incompletos.")
        return []

    unidades = datos.get("daily_units")

    if not isinstance(unidades, dict):
        print("No se pudieron comprobar las unidades de Open-Meteo.")
        return []

    if any(
        unidades.get(campo) != unidad
        for campo, unidad in UNIDADES_ESPERADAS.items()
    ):
        print("Open-Meteo devolvió unidades no compatibles.")
        return []

    registros = []

    for fecha, temperatura, humedad, viento, lluvia in zip(
        *(daily[campo] for campo in CAMPOS_DIARIOS)
    ):
        valores = (temperatura, humedad, viento, lluvia)

        # No sustituimos datos ausentes por valores inventados.
        if any(valor is None for valor in valores):
            print(f"Registro incompleto descartado: {zona}, {fecha}")
            continue

        # Reutilizamos las validaciones de los registros manuales.
        if not all((
            validar_fecha(fecha),
            validar_temperatura(temperatura),
            validar_humedad(humedad),
            validar_viento(viento),
            validar_lluvia(lluvia),
        )):
            print(f"Registro inválido descartado: {zona}, {fecha}")
            continue

        registro = {
            "fecha": fecha,
            "zona": zona,
            "temperatura": float(temperatura),
            "humedad": float(humedad),
            "viento": float(viento),
            "lluvia": float(lluvia),
            "fuente": "open-meteo",
        }

        registros.append(registro)

    return registros