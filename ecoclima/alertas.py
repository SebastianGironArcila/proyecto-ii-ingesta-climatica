"""Detecta alertas de calor, viento y lluvia a partir de una medición."""
from .configuracion import CONFIGURACION

UMBRAL_CALOR = CONFIGURACION["umbrales"]["calor"]  # °C
UMBRAL_CALOR_EXTREMO = CONFIGURACION["umbrales"]["calor_extremo_trabajadores"]  # °C
UMBRAL_VIENTO = CONFIGURACION["umbrales"]["viento"]  # km/h
UMBRAL_LLUVIA = CONFIGURACION["umbrales"]["lluvia"]  # mm


def hay_alerta_calor(temperatura, umbral):
    return temperatura > umbral

def hay_alerta_viento(velocidad_viento, umbral):
    return velocidad_viento > umbral

def hay_alerta_lluvia(precipitacion, umbral):
    return precipitacion > umbral


def verificar_alerta_calor(temperatura):
    return hay_alerta_calor(temperatura, UMBRAL_CALOR)


def verificar_alerta_calor_extremo(temperatura):
    return hay_alerta_calor(temperatura, UMBRAL_CALOR_EXTREMO)


def verificar_alerta_viento(viento):
    return hay_alerta_viento(viento, UMBRAL_VIENTO)


def verificar_alerta_lluvia(lluvia):
    return hay_alerta_lluvia(lluvia, UMBRAL_LLUVIA)


# Campo, detector y nombre de la alerta.
REGLAS_ALERTA = (
    ("temperatura", verificar_alerta_calor, "Calor"),
    ("temperatura", verificar_alerta_calor_extremo, "Calor extremo para trabajadores"),
    ("viento", verificar_alerta_viento, "Viento"),
    ("lluvia", verificar_alerta_lluvia, "Lluvia"),
)


def evaluar_alertas(registro):
    """Devuelve las alertas activas para las mediciones disponibles."""
    activas = []
    for campo, detectar, aviso in REGLAS_ALERTA:
        valor = registro.get(campo)
        if isinstance(valor, (int, float)) and detectar(valor):
            activas.append(aviso)
    return activas
