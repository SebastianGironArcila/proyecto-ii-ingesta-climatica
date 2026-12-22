"""Gestión de persistencia JSON y operaciones sobre registros meteorológicos."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .rutas import DATOS
from .validaciones import (
    normalizar_texto,
    normalizar_zona,
    validar_fuente,
)


ARCHIVO_DATOS = DATOS / "datos_meteorologicos.json"

CAMPOS = (
    "fecha",
    "zona",
    "temperatura",
    "humedad",
    "viento",
    "lluvia",
)


class RegistroDuplicadoError(ValueError):
    """Se lanza cuando coinciden fecha, zona y fuente."""


def obtener_clave(registro):
    """Devuelve la clave de unicidad de un registro meteorológico."""
    return (
        registro["fecha"].strip(),
        normalizar_texto(registro["zona"]),
        registro.get("fuente", "manual"),
    )


def normalizar_registro(registro):
    """Normaliza la zona y la fuente sin modificar el registro original."""
    registro_normalizado = registro.copy()
    zona = normalizar_zona(registro["zona"])

    if zona is not None:
        registro_normalizado["zona"] = zona
    else:
        # Conservamos las zonas históricas.
        registro_normalizado["zona"] = registro["zona"].strip()

    registro_normalizado["fecha"] = registro["fecha"].strip()
    fuente = registro.get("fuente", "manual")

    if not validar_fuente(fuente):
        raise ValueError(f"Fuente no válida: {fuente!r}")

    registro_normalizado["fuente"] = fuente

    return registro_normalizado


def cargar_datos():
    """Carga los registros meteorológicos desde el archivo JSON."""
    try:
        with ARCHIVO_DATOS.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

    except FileNotFoundError:
        return []

    except json.JSONDecodeError as error:
        raise ValueError(
            "El archivo JSON contiene datos corruptos."
        ) from error

    if not isinstance(datos, list):
        raise ValueError("El JSON debe contener una lista.")

    for registro in datos:
        if (
            not isinstance(registro, dict)
            or not isinstance(registro.get("fecha"), str)
            or not isinstance(registro.get("zona"), str)
        ):
            raise ValueError("El JSON contiene registros inválidos.")

    return datos


def guardar_datos(datos):
    """Guarda los registros mediante escritura atómica."""
    archivo_temporal = None

    try:
        ARCHIVO_DATOS.parent.mkdir(parents=True, exist_ok=True)

        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=ARCHIVO_DATOS.parent,
            prefix=f".{ARCHIVO_DATOS.name}.",
            suffix=".tmp",
            delete=False,
        ) as archivo:

            archivo_temporal = Path(archivo.name)

            json.dump(
                datos,
                archivo,
                ensure_ascii=False,
                indent=4,
                allow_nan=False,
            )

        archivo_temporal.replace(ARCHIVO_DATOS)

        return True

    except (OSError, TypeError, ValueError) as error:
        print(f"Error al guardar los datos: {error}")
        return False

    finally:
        try:
            if archivo_temporal is not None:
                archivo_temporal.unlink(missing_ok=True)
        except OSError:
            pass


def existe_duplicado(
    datos,
    fecha,
    zona,
    excluir_indice=None,
    fuente="manual",
):
    """Comprueba si ya existen la misma fecha, zona y fuente."""

    clave_buscada = obtener_clave(
        {
            "fecha": fecha,
            "zona": zona,
            "fuente": fuente,
        }
    )

    for indice, registro in enumerate(datos):

        if indice == excluir_indice:
            continue

        if obtener_clave(registro) == clave_buscada:
            return True

    return False


def _guardar_si_vigente(anteriores, nuevos):
    """Guarda los cambios si el histórico no ha sido modificado."""
    ruta = ARCHIVO_DATOS.with_suffix(".lock")

    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)

        with ruta.open("a+b") as bloqueo:
            bloqueo.seek(0)

            if os.name == "nt":
                import msvcrt

                msvcrt.locking(
                    bloqueo.fileno(),
                    msvcrt.LK_LOCK,
                    1,
                )

            else:
                import fcntl

                fcntl.flock(
                    bloqueo,
                    fcntl.LOCK_EX,
                )

            if cargar_datos() != anteriores:
                print(
                    "El histórico ha cambiado. "
                    "Reabre la aplicación para cargar "
                    "la versión actual."
                )
                return False

            return guardar_datos(nuevos)

    except (OSError, ValueError) as error:
        print(f"No se pudo actualizar el histórico: {error}")
        return False


def agregar_registro(datos, registro):
    """Añade un registro si su clave no existe."""

    registro = normalizar_registro(registro)

    fecha = registro["fecha"]
    zona = registro["zona"]
    fuente = registro["fuente"]

    if existe_duplicado(datos, fecha, zona, fuente=fuente):
        raise RegistroDuplicadoError(
            f"Ya existe un registro para {fecha} "
            f"en {zona} con fuente {fuente}."
        )

    if _guardar_si_vigente(datos, [*datos, registro]):
        datos.append(registro)
        return True

    return False


def modificar_registro(datos, indice, campo, nuevo_valor):
    """Modifica un registro sin generar duplicados."""

    if not (0 <= indice < len(datos)):
        raise IndexError("Índice de registro fuera de rango.")

    if campo not in CAMPOS:
        raise ValueError(f"Campo desconocido: {campo!r}.")

    registro_actualizado = datos[indice].copy()
    registro_actualizado[campo] = nuevo_valor

    registro_actualizado = normalizar_registro(
        registro_actualizado
    )

    if campo in ("fecha", "zona") and existe_duplicado(
        datos,
        registro_actualizado["fecha"],
        registro_actualizado["zona"],
        excluir_indice=indice,
        fuente=registro_actualizado["fuente"],
    ):
        raise RegistroDuplicadoError(
            "Ya existe un registro con la misma "
            "fecha, zona y fuente."
        )

    datos_actualizados = datos.copy()
    datos_actualizados[indice] = registro_actualizado

    if _guardar_si_vigente(datos, datos_actualizados):
        datos[indice] = registro_actualizado
        return True

    return False


def borrar_registro(datos, indice):
    """Elimina un registro del histórico."""

    if not (0 <= indice < len(datos)):
        raise IndexError("Índice de registro fuera de rango.")

    datos_actualizados = datos.copy()
    datos_actualizados.pop(indice)

    if _guardar_si_vigente(datos, datos_actualizados):
        datos.pop(indice)
        return True

    return False


def filtrar_por_zona(datos, zona):
    """Devuelve los registros correspondientes a una zona."""

    zona_buscada = normalizar_texto(zona)

    return [
        registro
        for registro in datos
        if normalizar_texto(registro["zona"]) == zona_buscada
    ]


def limpiar_duplicados(datos):
    """Elimina copias idénticas y conserva registros conflictivos."""

    datos_limpios = []
    registros_vistos = {}
    conflictos = []
    eliminados = 0

    for registro in datos:

        registro = normalizar_registro(registro)
        clave = obtener_clave(registro)

        if clave not in registros_vistos:
            registros_vistos[clave] = []

        registros_misma_clave = registros_vistos[clave]

        if registro in registros_misma_clave:
            eliminados += 1
            continue

        if registros_misma_clave:
            conflictos.append(registro)

        registros_misma_clave.append(registro)
        datos_limpios.append(registro)

    return datos_limpios, eliminados, conflictos


def agregar_registros(datos, registros_nuevos):
    """Añade varios registros mediante una única escritura."""

    claves_existentes = {
        obtener_clave(registro)
        for registro in datos
    }

    nuevos = []

    for registro in registros_nuevos:

        registro = normalizar_registro(registro)
        clave = obtener_clave(registro)

        if clave in claves_existentes:
            continue

        nuevos.append(registro)
        claves_existentes.add(clave)

    if not nuevos:
        return 0

    if _guardar_si_vigente(datos, [*datos, *nuevos]):
        datos.extend(nuevos)
        return len(nuevos)

    raise OSError("No se pudieron guardar los nuevos registros.")