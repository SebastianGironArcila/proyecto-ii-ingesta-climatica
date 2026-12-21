import requests
from .configuracion import CONFIGURACION

TIEMPO_ESPERA = CONFIGURACION["api"]["timeout_seconds"]


def _consultar_json(url):
    try:
        respuesta = requests.get(url, timeout=TIEMPO_ESPERA)
        respuesta.raise_for_status()
    except (requests.RequestException, ImportError) as error:
        # Algunos entornos de Python carecen del soporte SSL para HTTPS.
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
    url = f"{CONFIGURACION['api']['geocoding_url']}?name={ciudad}"

    datos = _consultar_json(url)
    if datos is None:
        return None
    resultados = datos.get("results")
    if not resultados:
        print("\n⚠️  No se encontraron datos para esa zona.\n"
    "Prueba con el nombre de una ciudad, municipio, provincia o país.\n"
    "Ejemplos: Getafe, Madrid, Toledo, España.\n")
        return None

    if not isinstance(resultados, list) or not isinstance(resultados[0], dict):
        print("Open-Meteo devolvió coordenadas no válidas.")
        return None
    lugar = resultados[0]
    if not all(isinstance(lugar.get(campo), (int, float)) for campo in ("latitude", "longitude")):
        print("Open-Meteo devolvió coordenadas no válidas.")
        return None
    return lugar["latitude"], lugar["longitude"]

def mostrar_datos_openmeteo(datos, ciudad):
    daily = datos.get("daily")
    campos = ("time", "temperature_2m_mean", "relative_humidity_2m_mean",
              "wind_speed_10m_max", "precipitation_sum")
    if not isinstance(daily, dict) or not all(isinstance(daily.get(campo), list) for campo in campos):
        print("Open-Meteo devolvió datos diarios incompletos.")
        return
    if not all(len(daily[campo]) == len(daily["time"]) for campo in campos):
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

    for fila in zip(*(daily[campo] for campo in campos)):
        textos = ["N/D" if valor is None else str(valor) for valor in fila]
        print(f"{textos[0]:<12}{textos[1]:<12}{textos[2]:<14}{textos[3]:<12}{textos[4]:<12}")

def obtener_datos_openmeteo(ciudad, fecha_inicio, fecha_fin):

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
        f"&timezone=Europe/Berlin"
    )

    return _consultar_json(url)
