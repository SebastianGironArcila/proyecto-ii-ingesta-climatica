from pathlib import Path
import json
from unittest.mock import Mock, call

import pytest
from ecoclima import openmeteo


def test_obtener_datos_historicos(monkeypatch):
    geocodificacion = Mock()
    geocodificacion.json.return_value = {
        "results": [{"latitude": 40.42, "longitude": -3.70}]
    }
    historico = Mock()
    historico.json.return_value = {"daily": {"time": ["2026-11-24"]}}
    peticion = Mock(side_effect=[geocodificacion, historico])
    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    resultado = openmeteo.obtener_datos_openmeteo("Madrid", "2026-11-24", "2026-11-24")

    assert resultado == historico.json.return_value
    primera_url = peticion.call_args_list[0].args[0]
    segunda_url = peticion.call_args_list[1].args[0]
    assert primera_url == "https://geocoding-api.open-meteo.com/v1/search?name=Madrid"
    assert segunda_url.startswith("https://archive-api.open-meteo.com/v1/archive?")
    assert "latitude=40.42&longitude=-3.7" in segunda_url
    assert "start_date=2026-11-24&end_date=2026-11-24" in segunda_url
    assert peticion.call_count == 2


@pytest.mark.parametrize("respuesta_api", [{}, {"results": []}])
def test_zona_desconocida_no_consulta_el_historico(monkeypatch, capsys, respuesta_api):
    respuesta = Mock()
    respuesta.json.return_value = respuesta_api
    peticion = Mock(return_value=respuesta)
    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    assert openmeteo.obtener_datos_openmeteo("Desconocida", "2026-11-24", "2026-11-24") is None
    assert peticion.call_args_list == [
        call(
            "https://geocoding-api.open-meteo.com/v1/search?name=Desconocida",
            headers=openmeteo.CABECERAS,
            timeout=openmeteo.TIEMPO_ESPERA,
        )
    ]
    assert "No se encontraron datos para esa zona" in capsys.readouterr().out


@pytest.mark.parametrize("fallo_en_historico", [False, True])
def test_fallo_de_conexion_devuelve_el_control_al_menu(monkeypatch, capsys, fallo_en_historico):
    from ecoclima.consola import main

    coordenadas = Mock()
    coordenadas.json.return_value = {"results": [{"latitude": 40.4, "longitude": -3.7}]}
    error = openmeteo.requests.ConnectionError("sin conexión")
    respuestas = [coordenadas, coordenadas, error] if fallo_en_historico else [error]
    monkeypatch.setattr(openmeteo.requests, "get", Mock(side_effect=respuestas))
    entradas = ["4", "Madrid"]
    if fallo_en_historico:
        entradas.extend(["2024-06-05", "2024-06-06"])
    entradas.extend(["6", "7"])
    teclado = iter(entradas)
    monkeypatch.setattr("builtins.input", lambda mensaje: next(teclado))

    main.main()

    salida = capsys.readouterr().out
    assert "No se pudo consultar Open-Meteo" in salida
    assert "No hay registros disponibles." in salida
    assert "Aplicación finalizada." in salida


@pytest.mark.parametrize(
    ("status_code", "mensaje_esperado"),
    [
        (429, "HTTP 429"),
        (503, "HTTP 503"),
    ],
)
def test_consultar_json_codigos_error_temporales(monkeypatch, capsys, status_code, mensaje_esperado):
    respuesta = Mock()
    respuesta.status_code = status_code
    respuesta.raise_for_status.side_effect = openmeteo.requests.HTTPError(f"{status_code}")
    monkeypatch.setattr(openmeteo.requests, "get", Mock(return_value=respuesta))

    resultado = openmeteo._consultar_json("https://archive-api.open-meteo.com/v1/archive")

    assert resultado is None
    assert mensaje_esperado in capsys.readouterr().out


def test_consultar_json_timeout(monkeypatch, capsys):
    peticion = Mock(side_effect=openmeteo.requests.Timeout("agotado"))
    monkeypatch.setattr(openmeteo.requests, "get", peticion)

    resultado = openmeteo._consultar_json("https://archive-api.open-meteo.com/v1/archive")

    assert resultado is None
    assert "Tiempo de espera agotado" in capsys.readouterr().out


def test_mostrar_datos_openmeteo_con_fixture(capsys):
    fixture = Path("tests/fixtures/open_meteo_ejemplo.json")
    datos = json.loads(fixture.read_text(encoding="utf-8"))
    openmeteo.mostrar_datos_openmeteo(datos, "Madrid")

    salida = capsys.readouterr().out
    assert "HISTÓRICO METEOROLÓGICO DE MADRID" in salida
    assert "2026-11-24" in salida
