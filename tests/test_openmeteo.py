"""Pruebas de extracción y transformación de datos de Open-Meteo."""

import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from ecoclima import openmeteo


# PRUEBAS DE EXTRACCIÓN — PB-03

# MODIFICADO (PB-03 / PB-07): comprobación de cabeceras y unidades.
def test_obtener_datos_historicos(monkeypatch):
    geocodificacion = Mock()
    geocodificacion.json.return_value = {
        "results": [{"latitude": 40.42, "longitude": -3.70}]
    }

    historico = Mock()
    historico.json.return_value = {
        "daily": {"time": ["2026-11-24"]}
    }

    peticion = Mock(side_effect=[geocodificacion, historico])
    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    resultado = openmeteo.obtener_datos_openmeteo(
        "Madrid", "2026-11-24", "2026-11-24"
    )

    assert resultado == historico.json.return_value

    primera_url = peticion.call_args_list[0].args[0]
    segunda_url = peticion.call_args_list[1].args[0]

    assert primera_url == (
        "https://geocoding-api.open-meteo.com/v1/search?name=Madrid"
    )
    assert segunda_url.startswith(
        "https://archive-api.open-meteo.com/v1/archive?"
    )
    assert "latitude=40.42&longitude=-3.7" in segunda_url
    assert "start_date=2026-11-24&end_date=2026-11-24" in segunda_url
    assert "temperature_unit=celsius" in segunda_url
    assert "wind_speed_unit=kmh" in segunda_url
    assert "precipitation_unit=mm" in segunda_url
    assert "timezone=Europe/Madrid" in segunda_url
    assert peticion.call_count == 2

    for llamada in peticion.call_args_list:
        assert llamada.kwargs["headers"] == openmeteo.CABECERAS
        assert llamada.kwargs["timeout"] == openmeteo.TIEMPO_ESPERA


# MODIFICADO (PB-03): incorporación de las cabeceras HTTP.
@pytest.mark.parametrize("respuesta_api", [{}, {"results": []}])
def test_zona_desconocida_no_consulta_el_historico(
    monkeypatch, capsys, respuesta_api
):
    respuesta = Mock()
    respuesta.json.return_value = respuesta_api

    peticion = Mock(return_value=respuesta)
    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    assert openmeteo.obtener_datos_openmeteo(
        "Desconocida", "2026-11-24", "2026-11-24"
    ) is None

    assert peticion.call_args_list == [
        call(
            "https://geocoding-api.open-meteo.com/v1/search"
            "?name=Desconocida",
            headers=openmeteo.CABECERAS,
            timeout=openmeteo.TIEMPO_ESPERA,
        )
    ]

    assert "No se encontraron datos para esa zona" in capsys.readouterr().out


@pytest.mark.parametrize("fallo_en_historico", [False, True])
def test_fallo_de_conexion_devuelve_el_control_al_menu(
    monkeypatch, capsys, fallo_en_historico
):
    from ecoclima.consola import main

    coordenadas = Mock()
    coordenadas.json.return_value = {
        "results": [{"latitude": 40.4, "longitude": -3.7}]
    }

    error = openmeteo.requests.ConnectionError("sin conexión")
    respuestas = (
        [coordenadas, coordenadas, error]
        if fallo_en_historico else [error]
    )

    monkeypatch.setattr(
        openmeteo.requests, "get", Mock(side_effect=respuestas)
    )

    entradas = ["4", "Madrid"]

    if fallo_en_historico:
        entradas.extend(["2024-06-05", "2024-06-06"])

    entradas.extend(["6", "7"])
    teclado = iter(entradas)

    monkeypatch.setattr(
        "builtins.input", lambda mensaje: next(teclado)
    )

    main.main()
    salida = capsys.readouterr().out

    assert "No se pudo consultar Open-Meteo" in salida
    assert "No hay registros disponibles." in salida
    assert "Aplicación finalizada." in salida


# NUEVO (PB-03): comprobación de errores HTTP 429 y 503.
@pytest.mark.parametrize(
    ("status_code", "mensaje_esperado"),
    [
        (429, "HTTP 429"),
        (503, "HTTP 503"),
    ],
)
def test_consultar_json_codigos_error_temporales(
    monkeypatch, capsys, status_code, mensaje_esperado
):
    respuesta = Mock()
    respuesta.status_code = status_code
    respuesta.raise_for_status.side_effect = (
        openmeteo.requests.HTTPError(f"{status_code}")
    )

    monkeypatch.setattr(
        openmeteo.requests, "get", Mock(return_value=respuesta)
    )

    resultado = openmeteo._consultar_json(
        "https://archive-api.open-meteo.com/v1/archive"
    )

    assert resultado is None
    assert mensaje_esperado in capsys.readouterr().out


# NUEVO (PB-03): comprobación del tiempo de espera agotado.
def test_consultar_json_timeout(monkeypatch, capsys):
    peticion = Mock(
        side_effect=openmeteo.requests.Timeout("agotado")
    )
    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    resultado = openmeteo._consultar_json(
        "https://archive-api.open-meteo.com/v1/archive"
    )

    assert resultado is None
    assert "Tiempo de espera agotado" in capsys.readouterr().out


# NUEVO (PB-03): visualización de una respuesta almacenada.
def test_mostrar_datos_openmeteo_con_fixture(capsys):
    fixture = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "open_meteo_ejemplo.json"
    )

    datos = json.loads(fixture.read_text(encoding="utf-8"))
    openmeteo.mostrar_datos_openmeteo(datos, "Madrid")

    salida = capsys.readouterr().out

    assert "HISTÓRICO METEOROLÓGICO DE MADRID" in salida
    assert "2026-11-24" in salida


# NUEVO (PB-07): fixture para las pruebas de transformación.
@pytest.fixture
def datos_api():
    """Devuelve una respuesta meteorológica diaria simulada."""
    return {
        "daily_units": {
            "time": "iso8601",
            "temperature_2m_mean": "°C",
            "relative_humidity_2m_mean": "%",
            "wind_speed_10m_max": "km/h",
            "precipitation_sum": "mm",
        },
        "daily": {
            "time": ["2024-06-05", "2024-06-06"],
            "temperature_2m_mean": [22.5, 24],
            "relative_humidity_2m_mean": [65, 70],
            "wind_speed_10m_max": [20.5, 25],
            "precipitation_sum": [0, 2.5],
        },
    }


# NUEVO (PB-07): PRUEBAS DE TRANSFORMACIÓN.

def test_transformacion_correcta(datos_api):
    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert registros == [
        {
            "fecha": "2024-06-05",
            "zona": "Madrid",
            "temperatura": 22.5,
            "humedad": 65.0,
            "viento": 20.5,
            "lluvia": 0.0,
            "fuente": "open-meteo",
        },
        {
            "fecha": "2024-06-06",
            "zona": "Madrid",
            "temperatura": 24.0,
            "humedad": 70.0,
            "viento": 25.0,
            "lluvia": 2.5,
            "fuente": "open-meteo",
        },
    ]


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("Madrid", "Madrid"),
        ("madrid", "Madrid"),
        ("  MADRID  ", "Madrid"),
        ("mostoles", "Móstoles"),
        ("  MOSTOLES  ", "Móstoles"),
        ("alcala de henares", "Alcalá de Henares"),
    ],
)
def test_normalizar_municipio(datos_api, entrada, esperado):
    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, entrada
    )

    assert len(registros) == 2
    assert all(
        registro["zona"] == esperado for registro in registros
    )


def test_convertir_tipos_numericos(datos_api):
    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    campos = ("temperatura", "humedad", "viento", "lluvia")

    assert len(registros) == 2

    for registro in registros:
        for campo in campos:
            assert isinstance(registro[campo], float)


@pytest.mark.parametrize(
    "campo",
    [
        "temperature_2m_mean",
        "relative_humidity_2m_mean",
        "wind_speed_10m_max",
        "precipitation_sum",
    ],
)
def test_descartar_valores_nulos(datos_api, campo):
    datos_api["daily"][campo][0] = None

    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert len(registros) == 1
    assert registros[0]["fecha"] == "2024-06-06"


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("temperature_2m_mean", 80),
        ("temperature_2m_mean", -60),
        ("relative_humidity_2m_mean", 101),
        ("relative_humidity_2m_mean", -1),
        ("wind_speed_10m_max", 251),
        ("wind_speed_10m_max", -1),
        ("precipitation_sum", 801),
        ("precipitation_sum", -1),
        ("temperature_2m_mean", "22.5"),
        ("temperature_2m_mean", True),
        ("temperature_2m_mean", float("nan")),
        ("temperature_2m_mean", float("inf")),
    ],
)
def test_descartar_valores_invalidos(datos_api, campo, valor):
    datos_api["daily"][campo][0] = valor

    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert len(registros) == 1
    assert registros[0]["fecha"] == "2024-06-06"


@pytest.mark.parametrize(
    "fecha",
    [
        "05/06/2024",
        "2024-02-30",
        "2020-12-31",
        "2999-01-01",
        None,
    ],
)
def test_descartar_fechas_invalidas(datos_api, fecha):
    datos_api["daily"]["time"][0] = fecha

    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert len(registros) == 1
    assert registros[0]["fecha"] == "2024-06-06"


@pytest.mark.parametrize(
    "campo, unidad",
    [
        ("temperature_2m_mean", "°F"),
        ("relative_humidity_2m_mean", "decimal"),
        ("wind_speed_10m_max", "mph"),
        ("precipitation_sum", "inch"),
    ],
)
def test_rechazar_unidades_incompatibles(datos_api, campo, unidad):
    datos_api["daily_units"][campo] = unidad

    assert openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    ) == []


def test_rechazar_respuesta_sin_unidades(datos_api):
    del datos_api["daily_units"]

    assert openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    ) == []


@pytest.mark.parametrize(
    "respuesta",
    [
        None,
        [],
        {},
        {"daily": None},
        {"daily": []},
        {"daily": {"time": ["2024-06-05"]}},
    ],
)
def test_rechazar_respuesta_incompleta(respuesta):
    assert openmeteo.transformar_datos_openmeteo(
        respuesta, "Madrid"
    ) == []


def test_rechazar_listas_de_distinta_longitud(datos_api):
    datos_api["daily"]["temperature_2m_mean"].pop()

    assert openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    ) == []


@pytest.mark.parametrize(
    "zona",
    [
        "París",
        "Madrid Capital",
        "Desconocida",
        "",
        None,
    ],
)
def test_rechazar_municipios_fuera_del_catalogo(datos_api, zona):
    assert openmeteo.transformar_datos_openmeteo(
        datos_api, zona
    ) == []


def test_asignar_fuente_openmeteo(datos_api):
    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert len(registros) == 2
    assert all(
        registro["fuente"] == "open-meteo"
        for registro in registros
    )


def test_estructura_del_modelo_comun(datos_api):
    campos_esperados = {
        "fecha",
        "zona",
        "temperatura",
        "humedad",
        "viento",
        "lluvia",
        "fuente",
    }

    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert len(registros) == 2

    for registro in registros:
        assert set(registro) == campos_esperados


def test_transformacion_no_modifica_respuesta_original(datos_api):
    datos_originales = deepcopy(datos_api)

    openmeteo.transformar_datos_openmeteo(datos_api, "Madrid")

    assert datos_api == datos_originales


def test_transformacion_sin_conexion(datos_api, monkeypatch):
    peticion = Mock(
        side_effect=AssertionError(
            "La transformación no debe realizar peticiones HTTP."
        )
    )

    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    registros = openmeteo.transformar_datos_openmeteo(
        datos_api, "Madrid"
    )

    assert len(registros) == 2
    peticion.assert_not_called()