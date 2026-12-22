import math
import pytest

from datetime import date, timedelta
from ecoclima import validaciones as v


@pytest.mark.parametrize(
    "funcion, minimo, maximo",
    [
        (v.validar_temperatura, -50, 50),
        (v.validar_humedad, 0, 100),
        (v.validar_viento, 0, 250),
        (v.validar_lluvia, 0, 800),
    ],
)
def test_limites_incluidos_y_excluidos(funcion, minimo, maximo):
    assert funcion(minimo) and funcion(maximo)
    assert not funcion(minimo - 0.01)
    assert not funcion(maximo + 0.01)


@pytest.mark.parametrize("malo", [math.nan, math.inf, -math.inf, True, "5", None])
def test_numeros_invalidos(malo):
    assert not v.validar_humedad(malo)


def test_entero_enorme_no_lanza_excepcion():
    assert v.validar_humedad(10**400) is False


@pytest.mark.parametrize(
    "funcion",
    [
        v.validar_temperatura,
        v.validar_humedad,
        v.validar_viento,
        v.validar_lluvia,
    ],
)
@pytest.mark.parametrize(
    "malo",
    [math.nan, math.inf, -math.inf, True, False, "5", None, 10**400],
)
def test_valores_invalidos_en_todos_los_rangos(funcion, malo):
    assert funcion(malo) is False


# Adaptación al nuevo catálogo de municipios.
@pytest.mark.parametrize(
    "zona, esperado",
    [
        ("Madrid", True),
        ("Madrid Capital", False),
        ("  ", False),
        ("", False),
        (None, False),
        ("  madrid  ", True),
        ("MADRID", True),
        (123, False),
        (["Madrid"], False),
        ("Móstoles", True),
        ("MOSTOLES", True),
        ("mostoles", True),
        ("Alcalá de Henares", True),
        ("  ALCALA   DE HENARES  ", True),
        ("Leganés", True),
        ("leganes", True),
        ("Villanueva de la Cañada", True),
        ("Barcelona", False),
        ("Henares", False),
    ],
)
def test_zona(zona, esperado):
    assert v.validar_zona(zona) is esperado


# Comprobación de la normalización de municipios.
@pytest.mark.parametrize(
    "zona, esperado",
    [
        ("MADRID", "Madrid"),
        ("  madrid  ", "Madrid"),
        ("MOSTOLES", "Móstoles"),
        ("mostoles", "Móstoles"),
        ("  ALCALA   DE HENARES  ", "Alcalá de Henares"),
        ("leganes", "Leganés"),
        ("villanueva de la cañada", "Villanueva de la Cañada"),
        ("Barcelona", None),
        ("Madrid Capital", None),
        ("", None),
        (None, None),
        (123, None),
    ],
)
def test_normalizar_zona(zona, esperado):
    assert v.normalizar_zona(zona) == esperado


# Comprobación de las fuentes permitidas.
@pytest.mark.parametrize(
    "fuente, esperado",
    [
        ("manual", True),
        ("open-meteo", True),
        ("Manual", False),
        ("OPEN-METEO", False),
        ("automatico", False),
        ("api", False),
        ("", False),
        (None, False),
        (123, False),
    ],
)
def test_validar_fuente(fuente, esperado):
    assert v.validar_fuente(fuente) is esperado


@pytest.mark.parametrize(
    "fecha, esperado",
    [
        ("2026-11-24", True),
        ("2026-02-30", False),
        ("20261124", False),
        ("2026-W47-2", False),
        (" 2026-11-24", False),
        ("", False),
        (None, False),
        ("2021-01-01", True),
        ("2020-12-31", False),
        (date.today().isoformat(), True),
        ((date.today() + timedelta(days=1)).isoformat(), False),
    ],
)
def test_fecha(fecha, esperado):
    assert v.validar_fecha(fecha) is esperado


@pytest.mark.parametrize(
    "ciudad, esperado",
    [
        ("Alcalá de Henares", True),
        ("  San   Sebastián  ", True),
        ("Felipe II", True),
        ("A", False),
        ("a" * 81, False),
        ("Maaaaadrid", False),
        ("aaaa", False),
        ("Madrid123", False),
        ("", False),
        (None, False),
    ],
)
def test_ciudad(ciudad, esperado):
    assert v.validar_ciudad(ciudad) is esperado