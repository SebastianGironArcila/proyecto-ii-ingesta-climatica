"""Gestión de persistencia JSON y operaciones sobre registros meteorológicos."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

# Ruta independiente del directorio de trabajo
ARCHIVO_DATOS = (
    Path(__file__).resolve().parent
    / "data"
    / "datos_meteorologicos.json"
)


CAMPOS = ("fecha", "zona", "temperatura", "humedad", "viento", "lluvia")


class RegistroDuplicadoError(ValueError):
    """Se lanza cuando ya existe una medición para la misma fecha y zona."""


def _normalizar_texto(texto):
    """Normaliza cadenas para comparaciones sin espacios ni mayúsculas."""
    return texto.strip().casefold()


def cargar_datos():
    """Carga los registros existentes.

    Devuelve una lista vacía si el archivo no existe.
    Si el archivo es inválido o está corrupto, lanza ValueError.
    """
    try:
        with ARCHIVO_DATOS.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as error:
        raise ValueError("El archivo JSON contiene datos corruptos.") from error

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


def existe_duplicado(datos, fecha, zona, excluir_indice=None):
    """Comprueba si ya existe un registro con esa fecha y zona."""
    fecha_normalizada = fecha.strip() if isinstance(fecha, str) else fecha
    zona_normalizada = _normalizar_texto(zona) if isinstance(zona, str) else ""

    for indice, registro in enumerate(datos):
        if excluir_indice is not None and indice == excluir_indice:
            continue

        fecha_registro = registro.get("fecha")
        if isinstance(fecha_registro, str):
            fecha_registro = fecha_registro.strip()

        zona_registro = _normalizar_texto(registro.get("zona", ""))

        if fecha_registro == fecha_normalizada and zona_registro == zona_normalizada:
            return True

    return False


def _guardar_si_vigente(anteriores, nuevos):
    """Comprueba la versión leída y escribe bajo el mismo bloqueo de proceso."""
    ruta = ARCHIVO_DATOS.with_suffix(".lock")
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("a+b") as bloqueo:
            bloqueo.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(bloqueo.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(bloqueo, fcntl.LOCK_EX)
            if cargar_datos() != anteriores:
                print("El histórico ha cambiado. Reabre la aplicación para cargar la versión actual.")
                return False
            return guardar_datos(nuevos)
    except (OSError, ValueError) as error:
        print(f"No se pudo actualizar el histórico: {error}")
        return False


def agregar_registro(datos, registro):
    """Valida duplicados, guarda el nuevo registro y actualiza `datos`."""
    fecha = registro["fecha"]
    zona = registro["zona"]

    if existe_duplicado(datos, fecha, zona):
        raise RegistroDuplicadoError(
            f"Ya existe un registro para {fecha} en la zona {zona}."
        )

    if _guardar_si_vigente(datos, [*datos, registro]):
        datos.append(registro)
        return True

    return False


def modificar_registro(datos, indice, campo, nuevo_valor):
    """Modifica un campo del registro indicado y guarda los cambios."""
    if not (0 <= indice < len(datos)):
        raise IndexError("Índice de registro fuera de rango.")

    if campo not in CAMPOS:
        raise ValueError(f"Campo desconocido: {campo!r}.")

    registro_actualizado = datos[indice].copy()
    registro_actualizado[campo] = nuevo_valor

    if campo in ("fecha", "zona") and existe_duplicado(
        datos,
        registro_actualizado.get("fecha"),
        registro_actualizado.get("zona"),
        excluir_indice=indice,
    ):
        raise RegistroDuplicadoError(
            f"Ya existe un registro para {registro_actualizado.get('fecha')} "
            f"en la zona {registro_actualizado.get('zona')}."
        )

    datos_actualizados = datos.copy()
    datos_actualizados[indice] = registro_actualizado

    if _guardar_si_vigente(datos, datos_actualizados):
        datos[indice] = registro_actualizado
        return True

    return False


def borrar_registro(datos, indice):
    """Elimina el registro en `indice` si el guardado en disco tiene éxito."""
    if not (0 <= indice < len(datos)):
        raise IndexError("Índice de registro fuera de rango.")

    datos_actualizados = datos.copy()
    datos_actualizados.pop(indice)

    if _guardar_si_vigente(datos, datos_actualizados):
        datos.pop(indice)
        return True

    return False


def filtrar_por_zona(datos, zona):
    """Devuelve los registros correspondientes a una zona sin distinguir mayúsculas."""
    zona_buscada = _normalizar_texto(zona)
    return [
        registro
        for registro in datos
        if _normalizar_texto(registro.get("zona", "")) == zona_buscada
    ]
