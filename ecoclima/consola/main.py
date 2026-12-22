"""Interfaz de consola para la aplicación meteorológica."""

import logging
import time

from ecoclima.rutas import DATOS
from ecoclima import almacenamiento
from ecoclima import validaciones
from ecoclima.alertas import evaluar_alertas

# Incorporamos la transformación de datos.
from ecoclima.openmeteo import (
    obtener_coordenadas,
    obtener_datos_openmeteo,
    transformar_datos_openmeteo,
)

logger = logging.getLogger(__name__)
ARCHIVO_LOG = DATOS / "app.log"


def configurar_logs():
    formato = "%(asctime)s - %(levelname)s - %(message)s"
    try:
        ARCHIVO_LOG.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=ARCHIVO_LOG, encoding="utf-8",
            level=logging.INFO, format=formato,
        )
    except OSError as error:
        logging.basicConfig(level=logging.INFO, format=formato)
        logger.warning("No se pudo abrir el archivo de logs: %s", error)


# Segundos de carga simulada del histórico (0 para desactivarla).
SEGUNDOS_CARGA = 1

# Criterio diario de Open-Meteo.
CAMPOS_NUMERICOS = {
    "temperatura": (
        "Temperatura media diaria (°C)", validaciones.validar_temperatura
    ),
    "humedad": (
        "Humedad relativa media diaria (%)", validaciones.validar_humedad
    ),
    "viento": (
        "Velocidad máxima diaria del viento (km/h)", validaciones.validar_viento
    ),
    "lluvia": (
        "Precipitación acumulada diaria (mm)", validaciones.validar_lluvia
    ),
}

ERROR_ZONA = "Zona no válida. Escribe uno de los nombres de la lista."

ERROR_CIUDAD = (
    "\nZona no válida. Revisa las reglas:\n"
    "  • Usa letras o números romanos (ej. Madrid, Getafe Sector III).\n"
    "  • Sin dígitos (0-9) ni 3 o más letras iguales seguidas.\n"
    "  • Sin mezclar mayúsculas y minúsculas (ej. mADRID).\n"
)

# Orden del menú de modificación.
CAMPOS_MENU = ["fecha", "zona", *CAMPOS_NUMERICOS]


def pedir_texto(
    mensaje,
    funcion_validadora,
    mensaje_error="El dato introducido no es válido. Inténtalo de nuevo.",
):
    """Solicita un texto y comprueba que sea válido."""
    while True:
        valor = input(mensaje).strip()
        if funcion_validadora(valor):
            return valor

        print(mensaje_error)
        logger.warning("Dato incorrecto: %s", mensaje_error)


def pedir_fecha(mensaje="Fecha (AAAA-MM-DD): "):
    """Solicita una fecha válida."""
    while True:
        fecha = input(mensaje).strip()
        if validaciones.validar_fecha(fecha):
            return fecha

        print(
            "Fecha no válida. Tiene que estar entre "
            "2021-01-01 y hoy con formato YYYY-MM-DD."
        )
        logger.warning("Fecha incorrecta: %s", fecha)


def pedir_numero(mensaje, funcion_validadora, campo):
    """Solicita y valida un valor meteorológico."""
    while True:
        entrada = input(mensaje).strip().replace(",", ".")

        try:
            numero = float(entrada)
        except ValueError:
            print("Introduce un número válido.")
            logger.warning("Dato numérico incorrecto: %s", entrada)
            continue

        if funcion_validadora(numero):
            return numero

        minimo, maximo = validaciones.RANGOS[campo]
        print(f"Valor no válido. Debe estar entre {minimo} y {maximo}.")
        logger.warning("Valor fuera de rango: %s", entrada)


def mostrar_zonas(zonas=None):
    """Muestra las zonas geográficas disponibles."""
    if zonas is None:
        zonas = validaciones.cargar_zonas()

    print("\n--- ZONAS DE MADRID ---")
    for numero, zona in enumerate(zonas, start=1):
        print(f"{numero}. {zona}")


class CatalogoNoDisponible(Exception):
    """Indica que el catálogo de zonas no está disponible."""

    pass


def pedir_zona(prefijo=""):
    """Solicita una zona mediante número o nombre."""
    while True:
        try:
            mostrar_zonas()
        except (OSError, ValueError) as error:
            raise CatalogoNoDisponible(str(error)) from error

        opcion = input(
            f"{prefijo}Selecciona una zona (1-{len(validaciones.ZONAS)}): "
        ).strip()

        if opcion.isdigit():
            indice = int(opcion)
            if 1 <= indice <= len(validaciones.ZONAS):
                return validaciones.ZONAS[indice - 1]

        # Normalización centralizada de municipios.
        zona = validaciones.normalizar_zona(opcion)
        if zona is not None:
            return zona

        print("Opción no válida.")
        logger.warning("Zona incorrecta: %s", opcion)


def pedir_campo(campo):
    """Solicita el valor de un campo concreto, validado."""
    if campo == "fecha":
        return pedir_fecha()
    if campo == "zona":
        return pedir_zona("Nueva ")

    etiqueta, validador = CAMPOS_NUMERICOS[campo]
    return pedir_numero(f"Nuevo valor de {etiqueta}: ", validador, campo)


def registrar_dato(datos):
    """Pide los datos meteorológicos, los valida y los guarda."""
    while True:
        print("\n--- Registrar datos meteorológicos ---")
        fecha = pedir_fecha()
        zona = pedir_zona()

        # Duplicados por fecha, zona y fuente.
        if almacenamiento.existe_duplicado(
            datos, fecha, zona, fuente="manual"
        ):
            print(f"Ya existe un registro para {fecha} en la zona {zona}.")
            logger.warning("Registro manual duplicado: %s, %s", fecha, zona)

        else:
            registro: dict[str, str | float] = {
                "fecha": fecha,
                "zona": zona,
            }

            for campo, (etiqueta, validador) in CAMPOS_NUMERICOS.items():
                registro[campo] = pedir_numero(
                    f"{etiqueta}: ", validador, campo
                )

            # Identificamos la procedencia manual.
            registro["fuente"] = "manual"

            try:
                if almacenamiento.agregar_registro(datos, registro):
                    print("Registro guardado correctamente.")
                    mostrar_alertas(registro)
                    logger.info("Registro manual guardado: %s", registro)
                else:
                    print("No se pudo guardar el registro.")
                    logger.warning("No se pudo guardar: %s", registro)

            except almacenamiento.RegistroDuplicadoError as error:
                logger.warning("Operación rechazada: %s", error)
                print(error)

        otra = input(
            "\n¿Deseas registrar otra medición? (s/n): "
        ).strip().lower()

        if otra != "s":
            break


def consultar_por_zona(datos):
    """Muestra los registros correspondientes a una zona."""
    print("\n--- Consultar datos por zona ---")
    zona_buscada = pedir_zona()
    resultados = almacenamiento.filtrar_por_zona(datos, zona_buscada)
    logger.info("Consulta de zona: %s", zona_buscada)
    mostrar_registros(resultados)


def simular_carga(mensaje="Cargando datos", segundos=SEGUNDOS_CARGA):
    """Muestra una cuenta atrás para simular el tiempo de carga."""
    for restante in range(segundos, 0, -1):
        print(f"{mensaje}... {restante}", end="\r", flush=True)
        time.sleep(1)

    print(" " * (len(mensaje) + 10), end="\r", flush=True)


def consultar_historico(datos):
    """Muestra todos los registros guardados."""
    # Encabezado basado en Open-Meteo.
    print("\n=== HISTÓRICO METEOROLÓGICO ===")
    simular_carga()
    logger.info("Consulta del histórico: %d registros", len(datos))
    mostrar_registros(datos)


# Integración de las tres fases del ETL.
def consultar_openmeteo(datos):
    """Consulta, transforma y almacena datos de Open-Meteo."""
    print("\n--- DATOS EXTERNOS OPEN-METEO ---")

    # Utilizamos el catálogo de municipios.
    ciudad = pedir_texto(
        "Introduce la ciudad que quieres consultar: ",
        validaciones.validar_zona,
        ERROR_ZONA,
    )
    ciudad = validaciones.normalizar_zona(ciudad)

    if obtener_coordenadas(ciudad) is None:
        return

    print("\n--- Seleccione el rango de fechas que desea consultar ---")
    fecha_inicio = pedir_fecha("Fecha inicio (AAAA-MM-DD): ")

    while True:
        fecha_fin = pedir_fecha("Fecha fin (AAAA-MM-DD): ")
        if fecha_fin >= fecha_inicio:
            break

        print("La fecha final debe ser posterior o igual a la fecha inicial.")
        logger.warning("Fecha fuera del rango permitido: %s", fecha_fin)

    # EXTRACT.
    datos_api = obtener_datos_openmeteo(ciudad, fecha_inicio, fecha_fin)

    if datos_api is None:
        logger.warning("Consulta a Open-Meteo no completada: %s", ciudad)
        return

    if "daily" not in datos_api:
        print("No se encontraron datos meteorológicos para esa consulta.")
        return

    # TRANSFORM.
    registros = transformar_datos_openmeteo(datos_api, ciudad)

    if not registros:
        print("No se encontraron registros válidos para almacenar.")
        logger.warning("No hay registros válidos para %s", ciudad)
        return

    # LOAD, conservando el histórico existente.
    try:
        nuevos = almacenamiento.agregar_registros(datos, registros)
    except (OSError, ValueError) as error:
        print(f"No se pudieron guardar los datos: {error}")
        logger.error("Error durante la ingesta: %s", error)
        return

    # Resumen de la ingesta.
    duplicados = len(registros) - nuevos

    print("\n--- RESULTADO DE LA INGESTA ---")
    print(f"Registros válidos: {len(registros)}")
    print(f"Registros nuevos guardados: {nuevos}")
    print(f"Registros omitidos por clave duplicada: {duplicados}")

    logger.info(
        "Ingesta Open-Meteo: zona=%s, inicio=%s, fin=%s, "
        "validos=%d, nuevos=%d, duplicados=%d",
        ciudad, fecha_inicio, fecha_fin, len(registros), nuevos, duplicados,
    )

    # Mostramos los registros automáticos persistidos.
    registros_guardados = [
        registro for registro in datos
        if registro["zona"] == ciudad
        and fecha_inicio <= registro["fecha"] <= fecha_fin
        and registro.get("fuente") == "open-meteo"
    ]

    print(f"\n=== HISTÓRICO METEOROLÓGICO DE {ciudad.upper()} ===")
    mostrar_registros(registros_guardados)


def mostrar_alertas(registro):
    """Muestra una línea por cada alerta activa."""
    for aviso in evaluar_alertas(registro):
        print(f"  [ALERTA] {aviso}")


# Formato de visualización de Open-Meteo
# compartido por los registros manuales y automáticos.
def mostrar_registros(registros, inicio=1):
    """Muestra el histórico meteorológico en formato tabular."""
    if not registros:
        print("No se han encontrado registros.")
        logger.info("No se han encontrado registros.")
        return

    # Añadimos número, zona y fuente.
    columnas = (
        "Nº", "Fecha", "Zona", "Temp (°C)",
        "Humedad (%)", "Viento", "Lluvia", "Fuente",
    )
    anchos = (5, 12, 28, 12, 14, 12, 12, 12)

    cabecera = "".join(
        f"{columna:<{ancho}}" for columna, ancho in zip(columnas, anchos)
    )
    print(f"\n{cabecera}")
    print("-" * len(cabecera))

    for indice, registro in enumerate(registros, start=inicio):
        fila = (
            indice,
            registro.get("fecha"),
            registro.get("zona"),
            registro.get("temperatura"),
            registro.get("humedad"),
            registro.get("viento"),
            registro.get("lluvia"),
            registro.get("fuente", "manual"),
        )

        # Conservamos el tratamiento de valores de Open-Meteo.
        textos = ["N/D" if valor is None else str(valor) for valor in fila]
        print("".join(
            f"{texto:<{ancho}}" for texto, ancho in zip(textos, anchos)
        ))

    # Alertas fuera de la tabla,
    # manteniendo el formato original y la indentación correcta.
    for indice, registro in enumerate(registros, start=inicio):
        for aviso in evaluar_alertas(registro):
            print(f"  [ALERTA] {aviso} (Registro {indice})")


def seleccionar_registro(datos):
    """Permite seleccionar un registro mediante su número."""
    if not datos:
        print("No hay registros disponibles.")
        logger.info("No hay registros disponibles.")
        return None

    mostrar_registros(datos)

    while True:
        try:
            numero = int(input("\nNúmero del registro que quieres seleccionar: "))
        except ValueError:
            print("Debes introducir un número entero.")
            continue

        if 1 <= numero <= len(datos):
            return numero - 1

        print(f"Introduce un número entre 1 y {len(datos)}.")


def modificar_registro(datos):
    """Permite modificar un campo de un registro y guardar los cambios."""
    print("\n--- Modificar registro ---")
    indice = seleccionar_registro(datos)

    if indice is None:
        return

    print("\n¿Qué dato quieres modificar?")
    for numero, campo in enumerate(CAMPOS_MENU, start=1):
        print(f"{numero}. {campo.capitalize()}")

    opcion = input(f"Selecciona un campo (1-{len(CAMPOS_MENU)}): ").strip()

    try:
        numero = int(opcion)
    except ValueError:
        print("Opción no válida.")
        return

    if not opcion.isdecimal() or not 1 <= numero <= len(CAMPOS_MENU):
        print("Opción no válida.")
        return

    campo = CAMPOS_MENU[numero - 1]
    nuevo_valor = pedir_campo(campo)

    try:
        if almacenamiento.modificar_registro(datos, indice, campo, nuevo_valor):
            print("Registro modificado correctamente.")
            logger.info("Modificado el campo %s del registro %d.", campo, indice + 1)
        else:
            print("No se pudieron guardar los cambios.")
            logger.warning("No se pudo modificar el registro %d.", indice + 1)

    except almacenamiento.RegistroDuplicadoError as error:
        logger.warning("Operación rechazada por duplicado: %s", error)
        print(error)


def borrar_registro(datos):
    """Permite borrar un registro del archivo JSON."""
    print("\n--- Borrar registro ---")
    indice = seleccionar_registro(datos)

    if indice is None:
        return

    print("\nRegistro seleccionado:")
    mostrar_registros([datos[indice]], inicio=indice + 1)

    confirmacion = input(
        "\n¿Estás seguro de que quieres borrar este registro? (s/n): "
    ).strip().lower()

    if confirmacion != "s":
        print("Operación cancelada.")
        logger.info("Borrado cancelado.")
        return

    if almacenamiento.borrar_registro(datos, indice):
        print("Registro eliminado correctamente.")
        logger.info("Eliminado el registro %d.", indice + 1)
    else:
        print("No se pudo guardar el borrado.")
        logger.warning("No se pudo borrar el registro %d.", indice + 1)


def mostrar_menu():
    """Presenta las opciones disponibles."""
    print("\n========== APLICACIÓN CLIMÁTICA ==========")
    print("1. Registrar datos meteorológicos")
    print("2. Consultar datos por zona")
    print("3. Consultar histórico local")
    print("4. Consultar datos externos Open-Meteo")
    print("5. Modificar un registro")
    print("6. Borrar un registro")
    print("7. Salir")
    print("==========================================")


def main():
    """Ejecuta el menú principal de la aplicación."""
    logger.info("Aplicación iniciada")

    try:
        try:
            datos = almacenamiento.cargar_datos()
        except (OSError, ValueError) as error:
            print(f"No se pudieron cargar los datos: {error}")
            logger.error("No se pudieron cargar los datos: %s", error)
            return

        while True:
            mostrar_menu()
            opcion = input("Selecciona una opción (1-7): ").strip()

            try:
                if opcion == "1":
                    registrar_dato(datos)
                elif opcion == "2":
                    consultar_por_zona(datos)
                elif opcion == "3":
                    consultar_historico(datos)
                elif opcion == "4":
                    # MODIFICADO (PB-08): compartimos el histórico local.
                    consultar_openmeteo(datos)
                elif opcion == "5":
                    modificar_registro(datos)
                elif opcion == "6":
                    borrar_registro(datos)
                elif opcion == "7":
                    print("Aplicación finalizada. ¡Hasta pronto!")
                    logger.info("Aplicación cerrada normalmente.")
                    break
                else:
                    print("Opción no válida.")

            except CatalogoNoDisponible as error:
                print(f"No se pudo leer el catálogo: {error}")

    except KeyboardInterrupt:
        logger.warning("Aplicación interrumpida mediante Ctrl+C")
        print("\n\nAplicación interrumpida por el usuario.")

    except (OSError, ValueError) as error:
        logger.error("Error: %s", error)
        print(f"Error: {error}")

    finally:
        logger.info("Aplicación cerrada")