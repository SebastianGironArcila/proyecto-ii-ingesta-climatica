"""Interfaz de consola para la aplicación meteorológica."""
import logging
import time

from ecoclima.rutas import DATOS
from ecoclima import almacenamiento
from ecoclima import validaciones
from ecoclima.alertas import evaluar_alertas

from ecoclima.openmeteo import (
    obtener_coordenadas,
    obtener_datos_openmeteo,
    mostrar_datos_openmeteo
)

logger = logging.getLogger(__name__)
ARCHIVO_LOG = DATOS / "app.log"


def configurar_logs():
    formato = "%(asctime)s - %(levelname)s - %(message)s"
    try:
        ARCHIVO_LOG.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(filename=ARCHIVO_LOG, encoding="utf-8", level=logging.INFO, format=formato)
    except OSError as error:
        logging.basicConfig(level=logging.INFO, format=formato)
        logger.warning("No se pudo abrir el archivo de logs: %s", error)


# Segundos que dura la carga simulada del histórico (0 para desactivarla)
SEGUNDOS_CARGA = 1

# campo -> (etiqueta del prompt, función validadora o None si es especial)
CAMPOS_NUMERICOS = {
    "temperatura": ("Temperatura (°C)", validaciones.validar_temperatura),
    "humedad": ("Humedad (%)", validaciones.validar_humedad),
    "viento": ("Velocidad del viento (km/h)", validaciones.validar_viento),
    "lluvia": ("Lluvia (mm)", validaciones.validar_lluvia),
}

ERROR_ZONA = "Zona no válida. Escribe uno de los nombres de la lista."

ERROR_CIUDAD = (
    "\nZona no válida. Revisa las reglas:\n"
    "  • Usa letras o números romanos (ej. Madrid, MADRID, Getafe Sector III).\n"
    "  • Sin dígitos (0-9) ni 3 o más letras iguales seguidas.\n"
    "  • Sin mezclar mayúsculas y minúsculas en una palabra (ej. mADRID).\n"
)

# Orden del menú de modificación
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
        logger.warning(f'Ha ingresado mal el mensaje, {mensaje_error}')


def pedir_fecha(mensaje="Fecha (AAAA-MM-DD): "):
    while True:
        fecha = input(mensaje).strip()

        if validaciones.validar_fecha(fecha):
            return fecha

        print("Fecha no válida. Tiene que estar entre 2021-01-01 y hoy con formato YYYY-MM-DD.")
        logger.warning(f'Ha ingresado mal la fecha, {mensaje}')

def pedir_numero(mensaje, funcion_validadora, campo):
    while True:
        entrada = input(mensaje).strip().replace(",", ".")

        try:
            numero = float(entrada)
        except ValueError:
            print("Introduce un número válido.")
            logger.warning(f'Ha ingresado dato erroneo, {entrada}')
            continue

        if funcion_validadora(numero):
            return numero

        minimo, maximo = validaciones.RANGOS[campo]
        print(
            f"Valor no válido. Debe estar entre {minimo} y {maximo}."
        )
        logger.warning(f'Ha ingresado dato erroneo, {entrada}, {minimo}, {maximo}')


def mostrar_zonas(zonas=None):
    """Muestra las zonas geográficas disponibles."""
    if zonas is None:
        zonas = validaciones.cargar_zonas()
    print("\n--- ZONAS DE MADRID ---")
    for numero, zona in enumerate(zonas, start=1):
        print(f"{numero}. {zona}")


class CatalogoNoDisponible(Exception):
    pass


def pedir_zona(prefijo=""):
    """Solicita una zona mediante selección numérica."""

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

        # Acepta también el nombre para facilitar la entrada desde scripts
        # y mantener compatibles las sesiones que ya lo solicitan.
        if validaciones.validar_zona(opcion):
            return next(
                zona for zona in validaciones.ZONAS
                if zona.casefold() == opcion.casefold()
            )

        print("Opción no válida.")
        logger.warning(f'Ha ingresado una zona erronea, {opcion}')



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

        if almacenamiento.existe_duplicado(datos, fecha, zona):
            print(f"Ya existe un registro para {fecha} en la zona {zona}.")
            logger.warning(f'Ha ingresado un dato duplicado, {datos}')
        else:
            registro: dict[str, str | float] = {
                "fecha": fecha,
                "zona": zona
            }

            for campo, (etiqueta, validador) in CAMPOS_NUMERICOS.items():
                registro[campo] = pedir_numero(
                    f"{etiqueta}: ",
                    validador,
                    campo,
                )

            try:
                if almacenamiento.agregar_registro(datos, registro):
                    print("Registro guardado correctamente.")
                    mostrar_alertas(registro)
                    logger.info(f'Ha realizado un alta, {datos}')
                else:
                    print("No se pudo guardar el registro.")
                    logger.info(f'No ha realizado un alta, {datos}')
            except almacenamiento.RegistroDuplicadoError as error:
                logger.warning("Operación rechazada por duplicado: %s", error)
                print(error)
                logger.warning(f'Ha ingresado un dato erroneo, {datos}')

        otra = input(
            "\n¿Deseas registrar otra medición? (s/n): "
        ).strip().lower()
        logger.info(f'Va a realizar otra alta, {datos}')

        if otra != "s":
            logger.info(f'No va a realizar otra alta, {datos}')
            break


def consultar_por_zona(datos):
    """Muestra los registros correspondientes a una zona."""
    print("\n--- Consultar datos por zona ---")

    zona_buscada = pedir_zona()
    resultados = almacenamiento.filtrar_por_zona(datos, zona_buscada)
    logger.info(f"Ha realizado una consulta de zona,{zona_buscada}")
    mostrar_registros(resultados)


def simular_carga(mensaje="Cargando datos", segundos=SEGUNDOS_CARGA):
    """Muestra una cuenta atrás para simular el tiempo de carga."""
    for restante in range(segundos, 0, -1):
        print(f"{mensaje}... {restante}", end="\r", flush=True)
        time.sleep(1)
    # Borra la línea del contador antes de mostrar los datos
    print(" " * (len(mensaje) + 10), end="\r", flush=True)


def consultar_historico(datos):
    """Muestra todos los registros guardados."""
    print("\n--- Histórico meteorológico ---")
    simular_carga()
    logger.info(f"Ha realizado una consulta del historico, {datos}")
    mostrar_registros(datos)

def consultar_openmeteo():
    """Consulta datos históricos de Open-Meteo."""

    print("\n--- DATOS EXTERNOS OPEN-METEO ---")

    ciudad = pedir_texto(
        "Introduce la ciudad que quieres consultar: ",
        validaciones.validar_ciudad,
        ERROR_CIUDAD,
    )

    coordenadas = obtener_coordenadas(ciudad)

    if coordenadas is None:
        return

    print("\n--- Seleccione el rango de fechas que desea consultar ---")
    fecha_inicio = pedir_fecha("Fecha inicio (AAAA-MM-DD): ")
    while True:
        fecha_fin = pedir_fecha("Fecha fin (AAAA-MM-DD): ")

        if fecha_fin >= fecha_inicio:
            break
        print("La fecha final debe ser posterior o igual a la fecha inicial.")
        logger.warning(f'Ha ingresado una fecha fuera del rango permitido, {fecha_fin}')

    datos = obtener_datos_openmeteo(
        ciudad,
        fecha_inicio,
        fecha_fin
    )

    if datos is None:
        logger.warning("La consulta a Open-Meteo no se completó para %s.", ciudad)
        return

    if "daily" not in datos:
        print("No se encontraron datos meteorológicos para esa consulta.")
        logger.info(f'No hay datos registrados para esa zona, {datos}')
        return
    logger.info(f"Ha realizado una consulta de datos openmeteo, {datos} , {ciudad}")
    mostrar_datos_openmeteo(datos, ciudad)
    logger.info("Consulta a Open-Meteo para %s del %s al %s.", ciudad, fecha_inicio, fecha_fin)

def mostrar_alertas(registro):
    """Muestra una línea por cada alerta activa."""
    for aviso in evaluar_alertas(registro):
        print(f"  [ALERTA] {aviso}")


def mostrar_registros(registros, inicio=1):
    """Muestra una lista de registros de forma legible."""
    if not registros:
        print("No se han encontrado registros.")
        logger.info(f'No se han encontrado registros para la zona, {registros}')
        return


    for indice, registro in enumerate(registros, start=inicio):
        print(f"\nRegistro {indice}")
        print(f"  Fecha:        {registro.get('fecha', 'No disponible')}")
        print(f"  Zona:         {registro.get('zona', 'No disponible')}")
        print(f"  Temperatura:  {registro.get('temperatura', 'No disponible')} °C")
        print(f"  Humedad:      {registro.get('humedad', 'No disponible')} %")
        print(f"  Viento:       {registro.get('viento', 'No disponible')} km/h")
        print(f"  Lluvia:       {registro.get('lluvia', 'No disponible')} mm")
        mostrar_alertas(registro)


def seleccionar_registro(datos):
    """Permite seleccionar un registro mediante su número."""
    if not datos:
        print("No hay registros disponibles.")
        logger.info(f'No hay registros disponibles, {datos}')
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
            logger.info(f"Ha realizado una modificacion del registro, {datos}, {nuevo_valor}")
            print("Registro modificado correctamente.")
            logger.info("Modificado el campo %s del registro %d.", campo, indice + 1)
        else:
            print("No se pudieron guardar los cambios.")
            logger.info(f"No ha realizado una modificacion del registro, {datos}, {nuevo_valor}")
    except almacenamiento.RegistroDuplicadoError as error:
        logger.warning("Operación rechazada por duplicado: %s", error)
        print(error)
        logger.warning(f"No ha podido modificar por un error, {datos}, {nuevo_valor}")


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
        logger.info(f"No ha eliminado el registro, {datos}")
        return

    if almacenamiento.borrar_registro(datos, indice):
        logger.info(f"Ha eliminado un registro, {datos}")
        print("Registro eliminado correctamente.")
        logger.info("Eliminado el registro %d.", indice + 1)
    else:
        print("No se pudo guardar el borrado.")
        logger.warning(f"No se pudo borrar el registro por un error, {datos}")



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
                    consultar_openmeteo()

                elif opcion == "5":
                    modificar_registro(datos)

                elif opcion == "6":
                    borrar_registro(datos)

                elif opcion == "7":
                    logger.info("Finalización de la aplicación")
                    print("Aplicación finalizada. ¡Hasta pronto!")
                    logger.info("Aplicación cerrada normalmente.")
                    break

                else:
                    print("Opción no válida.")
            except CatalogoNoDisponible as error:
                print(f"No se pudo leer el catálogo: {error}")

    except KeyboardInterrupt:
        logger.warning("Aplicación interrumpida por el usuario mediante Ctrl+C")
        print("\n\nAplicación interrumpida por el usuario.")

    except (OSError, ValueError) as error:
        logger.error(f"Error: {error}")
        print(f"Error: {error}")

    finally:
        logger.info("Aplicación cerrada correctamente")
