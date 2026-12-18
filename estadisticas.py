"""Cálculo de estadísticas meteorológicas para EcoClima."""

from datetime import datetime
from math import isfinite
from statistics import mean, median, multimode


CAMPOS_ESTADISTICOS = {
    "temperatura": ("Temperatura", "°C"),
    "humedad": ("Humedad", "%"),
    "viento": ("Viento", "km/h"),
    "lluvia": ("Lluvia", "mm"),
}


def filtrar_por_fechas(registros, fecha_inicio, fecha_fin):
    """Devuelve registros dentro del intervalo, incluyendo ambas fechas."""
    inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
    fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()

    if inicio > fin:
        raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")

    resultado = []
    for registro in registros:
        fecha_texto = registro.get("fecha")
        try:
            fecha = datetime.strptime(fecha_texto, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            continue

        if inicio <= fecha <= fin:
            resultado.append(registro)

    return resultado


def calcular_estadisticas(registros, fecha_inicio, fecha_fin):
    """Calcula media, mediana, moda, mínimo y máximo por variable."""
    filtrados = filtrar_por_fechas(registros, fecha_inicio, fecha_fin)

    resultado = {
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "total_registros": len(filtrados),
        "variables": {},
    }

    for campo, (etiqueta, unidad) in CAMPOS_ESTADISTICOS.items():
        valores = []

        for registro in filtrados:
            valor = registro.get(campo)
            if isinstance(valor, (int, float)) and not isinstance(valor, bool):
                if isfinite(valor):
                    valores.append(float(valor))

        if not valores:
            resultado["variables"][campo] = {
                "etiqueta": etiqueta,
                "unidad": unidad,
                "cantidad": 0,
                "media": None,
                "mediana": None,
                "moda": [],
                "minimo": None,
                "maximo": None,
            }
            continue

        resultado["variables"][campo] = {
            "etiqueta": etiqueta,
            "unidad": unidad,
            "cantidad": len(valores),
            "media": mean(valores),
            "mediana": median(valores),
            "moda": multimode(valores),
            "minimo": min(valores),
            "maximo": max(valores),
        }

    return resultado
