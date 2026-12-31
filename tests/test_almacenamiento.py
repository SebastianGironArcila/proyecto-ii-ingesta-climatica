import json
import pytest

from ecoclima import almacenamiento as alm


def test_cargar_sin_archivo_devuelve_lista_vacia():
    assert alm.cargar_datos() == []


def test_cargar_json_corrupto(archivo_temporal):
    archivo_temporal.parent.mkdir(parents=True)
    archivo_temporal.write_text("{no es json", encoding="utf-8")
    with pytest.raises(ValueError):
        alm.cargar_datos()


def test_cargar_registros_invalidos(archivo_temporal):
    archivo_temporal.parent.mkdir(parents=True)
    archivo_temporal.write_text(
        json.dumps([{"fecha": 1}]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        alm.cargar_datos()


# Ahora se incorpora la fuente manual.
def test_agregar_persiste(registro):
    datos = []
    esperado = {**registro, "fuente": "manual"}

    assert alm.agregar_registro(datos, registro)
    assert alm.cargar_datos() == [esperado]
    assert datos == [esperado]


def test_duplicado_ignora_mayusculas_y_espacios(registro):
    datos = []
    alm.agregar_registro(datos, registro)
    otro = {**registro, "zona": "  MADRID "}

    with pytest.raises(alm.RegistroDuplicadoError):
        alm.agregar_registro(datos, otro)

    assert len(datos) == 1


# Adaptación al nuevo modelo de datos.
def test_sesion_desactualizada_conserva_el_alta_anterior(registro):
    sesion_a = alm.cargar_datos()
    sesion_b = alm.cargar_datos()

    assert alm.agregar_registro(sesion_a, registro)
    assert not alm.agregar_registro(
        sesion_b,
        {**registro, "zona": "Sierra Norte"},
    )

    esperado = {**registro, "fuente": "manual"}

    assert alm.cargar_datos() == [esperado]
    assert sesion_a == [esperado]
    assert sesion_b == []


def test_modificar_a_duplicado_falla(registro):
    datos = []
    alm.agregar_registro(datos, registro)
    alm.agregar_registro(
        datos,
        {**registro, "zona": "Móstoles"},
    )

    with pytest.raises(alm.RegistroDuplicadoError):
        alm.modificar_registro(datos, 1, "zona", "madrid")

    assert datos[1]["zona"] == "Móstoles"

def test_modificar_campo_desconocido(registro):
    datos = [registro]

    with pytest.raises(ValueError):
        alm.modificar_registro(datos, 0, "color", "rojo")


def test_modificar_indice_fuera_de_rango(registro):
    with pytest.raises(IndexError):
        alm.modificar_registro([registro], 5, "zona", "X")


def test_borrar(registro):
    datos = []
    alm.agregar_registro(datos, registro)

    assert alm.borrar_registro(datos, 0)
    assert datos == [] and alm.cargar_datos() == []


def test_fallo_de_guardado_no_altera_memoria(registro, monkeypatch):
    datos = [registro]

    # Guardamos primero para probar realmente el fallo de escritura.
    assert alm.guardar_datos(datos)

    monkeypatch.setattr(alm, "guardar_datos", lambda _d: False)

    assert alm.borrar_registro(datos, 0) is False
    assert datos == [registro]
    assert alm.cargar_datos() == [registro]


def test_guardar_rechaza_nan(registro):
    assert alm.guardar_datos(
        [{**registro, "lluvia": float("nan")}]
    ) is False

    assert not alm.ARCHIVO_DATOS.exists()


def test_filtrar_por_zona(registro):
    datos = [
        registro,
        {**registro, "zona": "Móstoles"},
    ]

    assert alm.filtrar_por_zona(
        datos,
        " madrid ",
    ) == [registro]


def test_cargar_sin_permiso_lanza_error(archivo_temporal, monkeypatch):
    def denegar_lectura(*args, **kwargs):
        raise PermissionError("Permiso de lectura denegado")

    monkeypatch.setattr(
        type(archivo_temporal),
        "open",
        denegar_lectura,
    )

    with pytest.raises(
        PermissionError,
        match="Permiso de lectura denegado",
    ):
        alm.cargar_datos()


@pytest.mark.parametrize(
    "operacion, argumentos",
    [
        (
            alm.agregar_registro,
            ({"fecha": "2026-11-25", "zona": "Madrid Capital"},),
        ),
        (alm.modificar_registro, (0, "temperatura", 20)),
        (alm.borrar_registro, (0,)),
    ],
)
def test_fallo_al_reemplazar_conserva_disco_y_memoria(
    archivo_temporal,
    registro,
    monkeypatch,
    capsys,
    operacion,
    argumentos,
):
    datos = [registro.copy()]
    assert alm.guardar_datos(datos)

    contenido_anterior = archivo_temporal.read_bytes()

    def denegar_reemplazo(*args, **kwargs):
        raise PermissionError("Permiso de escritura denegado")

    monkeypatch.setattr(
        type(archivo_temporal),
        "replace",
        denegar_reemplazo,
    )

    assert operacion(datos, *argumentos) is False
    assert datos == [registro]
    assert archivo_temporal.read_bytes() == contenido_anterior

    assert not list(
        archivo_temporal.parent.glob(
            f".{archivo_temporal.name}.*.tmp"
        )
    )

    assert "Permiso de escritura denegado" in capsys.readouterr().out


def test_arranque_con_json_corrupto_conserva_el_archivo(
    archivo_temporal,
    monkeypatch,
    capsys,
):
    from ecoclima.consola import main

    archivo_temporal.parent.mkdir(parents=True)
    contenido = b"{json corrupto"
    archivo_temporal.write_bytes(contenido)

    def entrada_inesperada(*args):
        pytest.fail(
            "El menú debe quedar inactivo tras un error de carga"
        )

    monkeypatch.setattr("builtins.input", entrada_inesperada)
    main.main()

    salida = capsys.readouterr().out

    assert "No se pudieron cargar los datos" in salida
    assert "datos corruptos" in salida
    assert archivo_temporal.read_bytes() == contenido


# ============================================================
# NUEVAS PRUEBAS - PROYECTO II
# ============================================================


# Comprobar la clave de unicidad compuesta.
def test_obtener_clave(registro):
    datos = {
        **registro,
        "zona": "  MOSTOLES  ",
        "fuente": "manual",
    }

    assert alm.obtener_clave(datos) == (
        registro["fecha"],
        "mostoles",
        "manual",
    )


# Impedir duplicados de la misma fuente.
@pytest.mark.parametrize("fuente", ["manual", "open-meteo"])
def test_duplicado_misma_fuente(registro, fuente):
    datos = []

    primero = {
        **registro,
        "zona": "Móstoles",
        "fuente": fuente,
    }

    segundo = {
        **primero,
        "zona": "  MOSTOLES  ",
    }

    assert alm.agregar_registro(datos, primero)

    with pytest.raises(alm.RegistroDuplicadoError):
        alm.agregar_registro(datos, segundo)

    assert len(datos) == 1
    assert alm.cargar_datos() == [primero]


# Conservar mediciones manuales y automáticas.
def test_permitir_distintas_fuentes(registro):
    datos = []

    manual = {
        **registro,
        "zona": "Madrid",
        "fuente": "manual",
    }

    automatico = {
        **manual,
        "temperatura": 15,
        "fuente": "open-meteo",
    }

    assert alm.agregar_registro(datos, manual)
    assert alm.agregar_registro(datos, automatico)

    assert len(datos) == 2
    assert datos == [manual, automatico]
    assert alm.cargar_datos() == [manual, automatico]


# Permitir la misma zona y fuente en fechas distintas.
def test_permitir_distintas_fechas(registro):
    datos = []

    primero = {
        **registro,
        "zona": "Madrid",
        "fecha": "2026-11-24",
        "fuente": "manual",
    }

    segundo = {
        **primero,
        "fecha": "2026-11-25",
    }

    assert alm.agregar_registro(datos, primero)
    assert alm.agregar_registro(datos, segundo)

    assert len(datos) == 2
    assert alm.cargar_datos() == [primero, segundo]


# Comprobar la estandarización del municipio.
def test_normalizar_registro(registro):
    original = {
        **registro,
        "zona": "  ALCALA   DE HENARES  ",
    }

    copia_original = original.copy()
    normalizado = alm.normalizar_registro(original)

    assert normalizado["zona"] == "Alcalá de Henares"
    assert normalizado["fuente"] == "manual"
    assert original == copia_original


# Comprobar que el nombre oficial se guarda en el JSON.
def test_persistir_zona_normalizada(registro):
    datos = []

    assert alm.agregar_registro(
        datos,
        {**registro, "zona": "  MOSTOLES  "},
    )

    assert datos[0]["zona"] == "Móstoles"
    assert alm.cargar_datos()[0]["zona"] == "Móstoles"


# Rechazar fuentes no reconocidas.
@pytest.mark.parametrize("fuente", ["api", "", None])
def test_rechazar_fuente_invalida(registro, fuente):
    datos = []

    with pytest.raises(ValueError):
        alm.agregar_registro(
            datos,
            {**registro, "fuente": fuente},
        )

    assert datos == []
    assert alm.cargar_datos() == []


# Impedir que se modifique la procedencia.
def test_no_permitir_modificar_fuente(registro):
    datos = []

    assert alm.agregar_registro(datos, registro)

    with pytest.raises(ValueError):
        alm.modificar_registro(
            datos,
            0,
            "fuente",
            "open-meteo",
        )

    assert datos[0]["fuente"] == "manual"
    assert alm.cargar_datos() == datos


# Conservar las zonas históricas.
def test_conservar_registros_antiguos(registro):
    antiguo = {
        **registro,
        "zona": "Madrid Capital",
    }

    normalizado = alm.normalizar_registro(antiguo)

    assert normalizado == {
        **antiguo,
        "fuente": "manual",
    }

    assert antiguo.get("fuente") is None


# Detectar duplicados de registros antiguos.
def test_duplicado_registro_sin_fuente(registro):
    datos = [{**registro, "zona": "Madrid"}]

    assert alm.existe_duplicado(
        datos,
        registro["fecha"],
        "MADRID",
        fuente="manual",
    )

    assert not alm.existe_duplicado(
        datos,
        registro["fecha"],
        "Madrid",
        fuente="open-meteo",
    )


# Eliminar únicamente copias idénticas.
def test_limpiar_duplicados(registro):
    primero = {
        **registro,
        "zona": "Móstoles",
        "fuente": "manual",
    }

    segundo = {
        **primero,
        "zona": "  MOSTOLES  ",
    }

    automatico = {
        **primero,
        "fuente": "open-meteo",
    }

    datos = [primero, segundo, automatico]
    originales = [r.copy() for r in datos]

    limpios, eliminados, conflictos = alm.limpiar_duplicados(datos)

    assert limpios == [primero, automatico]
    assert eliminados == 1
    assert conflictos == []
    assert datos == originales


# Conservar datos distintos con la misma clave.
def test_conservar_conflictos(registro):
    primero = {
        **registro,
        "zona": "Madrid",
        "fuente": "manual",
        "temperatura": 12,
    }

    segundo = {
        **primero,
        "temperatura": 20,
    }

    limpios, eliminados, conflictos = alm.limpiar_duplicados(
        [primero, segundo]
    )

    assert limpios == [primero, segundo]
    assert eliminados == 0
    assert conflictos == [segundo]


# Comprobar el guardado por lotes.
def test_agregar_registros_por_lotes(registro, monkeypatch):
    datos = []

    primero = {
        **registro,
        "zona": "Madrid",
        "fuente": "open-meteo",
    }

    segundo = {
        **primero,
        "zona": "Móstoles",
    }

    duplicado = {
        **primero,
        "zona": "MADRID",
    }

    guardar_original = alm.guardar_datos
    escrituras = []

    def contar_escrituras(registros):
        escrituras.append(1)
        return guardar_original(registros)

    monkeypatch.setattr(
        alm,
        "guardar_datos",
        contar_escrituras,
    )

    cantidad = alm.agregar_registros(
        datos,
        [primero, segundo, duplicado],
    )

    assert cantidad == 2
    assert len(escrituras) == 1
    assert datos == [primero, segundo]
    assert alm.cargar_datos() == datos


# Comprobar que repetir la ingesta no genera duplicados.
def test_repetir_ingesta_no_duplica(registro):
    datos = []

    automatico = {
        **registro,
        "zona": "Madrid",
        "fuente": "open-meteo",
    }

    assert alm.agregar_registros(datos, [automatico]) == 1
    assert alm.agregar_registros(datos, [automatico]) == 0

    assert datos == [automatico]
    assert alm.cargar_datos() == [automatico]


# Comprobar que la ingesta conserva registros manuales.
def test_ingesta_conserva_registros_manuales(registro):
    datos = []

    manual = {
        **registro,
        "zona": "Madrid",
        "fuente": "manual",
    }

    automatico = {
        **manual,
        "fuente": "open-meteo",
        "temperatura": 18,
    }

    assert alm.agregar_registro(datos, manual)
    assert alm.agregar_registros(datos, [automatico]) == 1

    assert datos == [manual, automatico]
    assert alm.cargar_datos() == [manual, automatico]


# Proteger el histórico si falla el guardado por lotes.
def test_fallo_guardado_por_lotes(registro, monkeypatch):
    manual = {
        **registro,
        "zona": "Madrid",
        "fuente": "manual",
    }

    automatico = {
        **manual,
        "fuente": "open-meteo",
    }

    datos = [manual]
    assert alm.guardar_datos(datos)

    monkeypatch.setattr(
        alm,
        "guardar_datos",
        lambda _d: False,
    )

    with pytest.raises(OSError):
        alm.agregar_registros(datos, [automatico])

    assert datos == [manual]
    assert alm.cargar_datos() == [manual]


# Comprobar el filtrado con tildes y mayúsculas.
def test_filtrar_zona_normalizada(registro):
    datos = [
        {**registro, "zona": "Móstoles"},
        {**registro, "zona": "Madrid"},
    ]

    assert alm.filtrar_por_zona(
        datos,
        "  MOSTOLES  ",
    ) == [datos[0]]