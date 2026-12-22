from ecoclima import almacenamiento
from ecoclima.consola import main
from ecoclima import validaciones


def simular_entradas(monkeypatch, *entradas):
    iterador = iter(entradas)
    monkeypatch.setattr(
        "builtins.input",
        lambda _prompt="": next(iterador),
    )


def test_pedir_numero_acepta_coma_y_reintenta(monkeypatch, capsys):
    simular_entradas(monkeypatch, "abc", "200", "12,5")
    assert main.pedir_numero(
        "T: ",
        validaciones.validar_temperatura,
        "temperatura",
    ) == 12.5

    salida = capsys.readouterr().out
    assert "número válido" in salida
    assert "Debe estar entre -50 y 50" in salida


def test_pedir_fecha_reintenta(monkeypatch):
    simular_entradas(monkeypatch, "2026-13-01", "2026-11-24")
    assert main.pedir_fecha() == "2026-11-24"


def test_registrar_dato_completo(monkeypatch):
    datos = []

    simular_entradas(
        monkeypatch,
        "2026-11-24",
        "Madrid",
        "12",
        "60",
        "10",
        "0",
        "n",
    )

    main.registrar_dato(datos)

    assert len(datos) == 1
    assert datos[0]["temperatura"] == 12.0
    assert datos[0]["zona"] == "Madrid"
    assert datos[0]["fuente"] == "manual"
    assert almacenamiento.cargar_datos() == datos


def test_registrar_duplicado_corta_antes_de_pedir_numeros(
    monkeypatch, registro, capsys
):
    datos = []
    almacenamiento.agregar_registro(datos, registro)

    simular_entradas(
        monkeypatch,
        "2026-11-24",
        "madrid",
        "n",
    )

    main.registrar_dato(datos)

    assert "Ya existe" in capsys.readouterr().out
    assert len(datos) == 1


def test_modificar_temperatura(monkeypatch, registro):
    datos = []
    almacenamiento.agregar_registro(datos, registro)

    simular_entradas(monkeypatch, "1", "3", "20")
    main.modificar_registro(datos)

    assert datos[0]["temperatura"] == 20.0
    assert datos[0]["fuente"] == "manual"
    assert almacenamiento.cargar_datos() == datos


def test_borrar_cancelado(monkeypatch, registro):
    datos = [registro]

    simular_entradas(monkeypatch, "1", "n")
    main.borrar_registro(datos)

    assert datos == [registro]


def test_main_sale_con_7(monkeypatch, capsys):
    simular_entradas(monkeypatch, "9", "7")
    main.main()

    salida = capsys.readouterr().out

    assert "Opción no válida" in salida
    assert "Hasta pronto" in salida


def test_catalogo_ausente_devuelve_el_control_al_menu(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(
        validaciones,
        "ARCHIVO_ZONAS",
        tmp_path / "ausente.json",
    )

    simular_entradas(monkeypatch, "2", "7")
    main.main()

    salida = capsys.readouterr().out

    assert "No se pudo leer el catálogo" in salida
    assert "Hasta pronto" in salida


def test_borrar_confirmado_persiste(monkeypatch, registro):
    datos = []
    assert almacenamiento.agregar_registro(datos, registro)

    simular_entradas(monkeypatch, "1", "s")
    main.borrar_registro(datos)

    assert datos == []
    assert almacenamiento.cargar_datos() == []


def test_arranque_sin_permiso_de_lectura(
    archivo_temporal, monkeypatch, capsys
):
    def denegar_lectura(*args, **kwargs):
        raise PermissionError("Permiso de lectura denegado")

    monkeypatch.setattr(
        type(archivo_temporal),
        "open",
        denegar_lectura,
    )

    simular_entradas(monkeypatch)
    main.main()

    salida = capsys.readouterr().out

    assert "No se pudieron cargar los datos" in salida
    assert "Permiso de lectura denegado" in salida
    assert "Selecciona una opción" not in salida


def test_registrar_dato_muestra_alerta_al_guardar(
    monkeypatch, capsys
):
    simular_entradas(
        monkeypatch,
        "2026-11-24",
        "Madrid",
        "36",
        "60",
        "10",
        "0",
        "n",
    )

    main.registrar_dato([])

    assert "[ALERTA] Calor" in capsys.readouterr().out


def test_registrar_dato_sin_alerta_si_falla_guardado(
    monkeypatch, capsys
):
    monkeypatch.setattr(
        almacenamiento,
        "agregar_registro",
        lambda datos, registro: False,
    )

    simular_entradas(
        monkeypatch,
        "2026-11-24",
        "Madrid",
        "36",
        "60",
        "10",
        "0",
        "n",
    )

    main.registrar_dato([])

    salida = capsys.readouterr().out

    assert "No se pudo guardar" in salida
    assert "[ALERTA]" not in salida


def test_consultas_muestran_alertas(
    monkeypatch, registro, capsys
):
    datos = [dict(registro, lluvia=31)]

    monkeypatch.setattr(
        main,
        "simular_carga",
        lambda *args, **kwargs: None,
    )

    main.consultar_historico(datos)
    assert "[ALERTA] Lluvia" in capsys.readouterr().out

    simular_entradas(monkeypatch, registro["zona"])
    main.consultar_por_zona(datos)

    assert "[ALERTA] Lluvia" in capsys.readouterr().out


def test_edicion_con_campo_invalido_permite_seguir_consultando(
    monkeypatch, registro, capsys
):
    assert almacenamiento.guardar_datos([registro])

    simular_entradas(
        monkeypatch,
        "5",
        "1",
        "²",
        "2",
        registro["zona"],
        "7",
    )

    main.main()

    salida = capsys.readouterr().out

    assert "Opción no válida." in salida
    assert "Consultar datos por zona ---" in salida
    assert "Aplicación finalizada." in salida
    assert almacenamiento.cargar_datos() == [registro]