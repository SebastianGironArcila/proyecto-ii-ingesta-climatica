import pytest
from ecoclima import almacenamiento


@pytest.fixture(autouse=True)
def archivo_temporal(tmp_path, monkeypatch):
    ruta = tmp_path / "data" / "datos_meteorologicos.json"
    monkeypatch.setattr(almacenamiento, "ARCHIVO_DATOS", ruta)
    return ruta


@pytest.fixture
def registro():
    return {
        "fecha": "2026-11-24",
        "zona": "Madrid",
        "temperatura": 12,
        "humedad": 60,
        "viento": 10,
        "lluvia": 0,
    }