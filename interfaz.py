
"""Interfaz gráfica de EcoClima.
La lógica de validación, almacenamiento, alertas y Open-Meteo
se delega en sus respectivos módulos.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import date
import logging

import almacenamiento
import validaciones
import alertas
import openmeteo
import estadisticas


# ============================================================
# CONFIGURACIÓN DEL LOG
# ============================================================

CARPETA_PROYECTO = Path(__file__).resolve().parent
ARCHIVO_LOG = CARPETA_PROYECTO / "data" / "app.log"

ARCHIVO_LOG.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=ARCHIVO_LOG,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
    force=True
)

logger = logging.getLogger("EcoClima")


# ============================================================
# CLASE PRINCIPAL
# ============================================================

class EcoClimaApp:

    def __init__(self, ventana):

        self.ventana = ventana
        self.ventana.title("EcoClima - Gestión meteorológica")
        self.ventana.geometry("1100x700")
        self.ventana.minsize(900, 600)

        logger.info("Inicio de la aplicación gráfica EcoClima")

        # Cargar histórico
        try:
            self.datos = almacenamiento.cargar_datos()
            logger.info(
                "Histórico cargado correctamente. Registros: %s",
                len(self.datos)
            )
        except Exception as error:
            logger.error("Error al cargar el histórico: %s", error)
            self.datos = []
            messagebox.showerror(
                "Error",
                f"No se ha podido cargar el histórico:\n{error}"
            )

        # Cargar catálogo de zonas
        try:
            self.zonas = validaciones.cargar_zonas()
            logger.info(
                "Catálogo de zonas cargado. Zonas: %s",
                len(self.zonas)
            )
        except Exception as error:
            logger.error("Error al cargar las zonas: %s", error)
            self.zonas = []
            messagebox.showerror(
                "Error",
                f"No se han podido cargar las zonas:\n{error}"
            )

        self.crear_estilos()
        self.crear_estructura()
        self.mostrar_inicio()

        self.ventana.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar_aplicacion
        )

    # ========================================================
    # ESTILOS
    # ========================================================

    def crear_estilos(self):

        estilo = ttk.Style()
        estilo.theme_use("clam")

        estilo.configure(
            "Titulo.TLabel",
            font=("Arial", 20, "bold"),
            foreground="#1B5E20"
        )

        estilo.configure(
            "Subtitulo.TLabel",
            font=("Arial", 12, "bold")
        )

        estilo.configure(
            "Boton.TButton",
            font=("Arial", 10),
            padding=8
        )

        estilo.configure(
            "Treeview",
            font=("Arial", 9),
            rowheight=27
        )

        estilo.configure(
            "Treeview.Heading",
            font=("Arial", 9, "bold")
        )

    # ========================================================
    # ESTRUCTURA GENERAL
    # ========================================================

    def crear_estructura(self):

        self.contenedor = ttk.Frame(self.ventana)
        self.contenedor.pack(fill="both", expand=True)

        # Menú lateral
        self.menu = tk.Frame(
            self.contenedor,
            bg="#1B5E20",
            width=210
        )
        self.menu.pack(side="left", fill="y")
        self.menu.pack_propagate(False)

        titulo = tk.Label(
            self.menu,
            text="ECOCLIMA",
            font=("Arial", 20, "bold"),
            bg="#1B5E20",
            fg="white"
        )
        titulo.pack(pady=25)

        opciones = [
            ("Inicio", self.mostrar_inicio),
            ("Registrar medición", self.mostrar_registro),
            ("Histórico", self.mostrar_historico),
            ("Consultar por zona", self.mostrar_zona),
            ("Open-Meteo", self.mostrar_openmeteo),
            ("Calcular estadísticas", self.mostrar_estadisticas)
        ]

        for texto, comando in opciones:
            boton = tk.Button(
                self.menu,
                text=texto,
                command=comando,
                bg="#2E7D32",
                fg="white",
                activebackground="#388E3C",
                activeforeground="white",
                relief="flat",
                font=("Arial", 10),
                anchor="w",
                padx=15,
                pady=12
            )
            boton.pack(fill="x", padx=10, pady=4)

        # Área de contenido
        self.contenido = ttk.Frame(
            self.contenedor,
            padding=20
        )
        self.contenido.pack(
            side="right",
            fill="both",
            expand=True
        )

    def limpiar_contenido(self):

        for widget in self.contenido.winfo_children():
            widget.destroy()

    def crear_titulo(self, texto):

        ttk.Label(
            self.contenido,
            text=texto,
            style="Titulo.TLabel"
        ).pack(anchor="w", pady=(0, 20))

    # ========================================================
    # INICIO
    # ========================================================

    def mostrar_inicio(self):

        logger.info("Proceso iniciado: mostrar pantalla de inicio")

        try:
            self.datos = almacenamiento.cargar_datos()
        except Exception as error:
            logger.error("Error al actualizar el inicio: %s", error)
            messagebox.showerror(
                "Error",
                f"No se han podido cargar los datos:\n{error}"
            )
            return

        self.limpiar_contenido()
        self.crear_titulo("Panel principal")

        total = len(self.datos)

        zonas_registradas = len({
            registro.get("zona")
            for registro in self.datos
            if registro.get("zona")
        })

        temperaturas = [
            registro.get("temperatura")
            for registro in self.datos
            if isinstance(registro.get("temperatura"), (int, float))
        ]

        temperatura_media = (
            sum(temperaturas) / len(temperaturas)
            if temperaturas else 0
        )

        tarjetas = ttk.Frame(self.contenido)
        tarjetas.pack(fill="x", pady=15)

        indicadores = [
            ("Total de mediciones", total),
            ("Zonas registradas", zonas_registradas),
            ("Temperatura media", f"{temperatura_media:.1f} °C")
        ]

        for i, (texto, valor) in enumerate(indicadores):

            tarjeta = tk.Frame(
                tarjetas,
                bg="#E8F5E9",
                padx=20,
                pady=25
            )
            tarjeta.grid(
                row=0,
                column=i,
                padx=10,
                sticky="nsew"
            )

            tarjetas.columnconfigure(i, weight=1)

            tk.Label(
                tarjeta,
                text=texto,
                bg="#E8F5E9",
                fg="#1B5E20",
                font=("Arial", 10, "bold")
            ).pack()

            tk.Label(
                tarjeta,
                text=str(valor),
                bg="#E8F5E9",
                fg="#1B5E20",
                font=("Arial", 20, "bold")
            ).pack(pady=10)

        ttk.Label(
            self.contenido,
            text="Bienvenido a EcoClima",
            style="Subtitulo.TLabel"
        ).pack(anchor="w", pady=(35, 10))

        ttk.Label(
            self.contenido,
            text=(
                "Sistema de gestión y consulta de datos meteorológicos.\n\n"
                "Desde el menú lateral puedes registrar mediciones, "
                "consultar el histórico, filtrar por zonas y obtener "
                "datos meteorológicos de Open-Meteo."
            ),
            wraplength=700,
            justify="left"
        ).pack(anchor="w")

        logger.info("Pantalla de inicio mostrada correctamente")

    # ========================================================
    # REGISTRO DE MEDICIONES
    # ========================================================

    def mostrar_registro(self):

        logger.info("Proceso iniciado: mostrar formulario de registro")

        self.limpiar_contenido()
        self.crear_titulo("Registrar medición")

        formulario = ttk.Frame(self.contenido)
        formulario.pack(anchor="nw", fill="x")

        self.campos_registro = {}

        campos = [
            ("Fecha (AAAA-MM-DD)", "fecha"),
            ("Zona", "zona"),
            ("Temperatura (°C)", "temperatura"),
            ("Humedad (%)", "humedad"),
            ("Viento (km/h)", "viento"),
            ("Lluvia (mm)", "lluvia")
        ]

        for fila, (etiqueta, campo) in enumerate(campos):

            ttk.Label(
                formulario,
                text=etiqueta
            ).grid(
                row=fila,
                column=0,
                sticky="w",
                padx=10,
                pady=8
            )

            if campo == "zona":
                entrada = ttk.Combobox(
                    formulario,
                    values=self.zonas,
                    state="readonly",
                    width=35
                )
            else:
                entrada = ttk.Entry(
                    formulario,
                    width=38
                )

            entrada.grid(
                row=fila,
                column=1,
                padx=10,
                pady=8
            )

            self.campos_registro[campo] = entrada

        self.campos_registro["fecha"].insert(0, date.today().isoformat())

        ttk.Button(
            formulario,
            text="Guardar medición",
            style="Boton.TButton",
            command=self.guardar_registro
        ).grid(
            row=len(campos),
            column=1,
            sticky="e",
            padx=10,
            pady=20
        )

    def guardar_registro(self):

        logger.info("Proceso iniciado: registro de medición")

        try:
            fecha = self.campos_registro["fecha"].get().strip()
            zona = self.campos_registro["zona"].get().strip()

            temperatura = float(
                self.campos_registro["temperatura"].get()
            )
            humedad = float(
                self.campos_registro["humedad"].get()
            )
            viento = float(
                self.campos_registro["viento"].get()
            )
            lluvia = float(
                self.campos_registro["lluvia"].get()
            )

            # Validaciones delegadas en validaciones.py
            if not validaciones.validar_fecha(fecha):
                raise ValueError("La fecha no es válida.")

            if not validaciones.validar_zona(zona):
                raise ValueError("La zona no es válida.")

            if not validaciones.validar_temperatura(temperatura):
                raise ValueError("La temperatura no es válida.")

            if not validaciones.validar_humedad(humedad):
                raise ValueError("La humedad debe estar entre 0 y 100.")

            if not validaciones.validar_viento(viento):
                raise ValueError("La velocidad del viento no es válida.")

            if not validaciones.validar_lluvia(lluvia):
                raise ValueError("La precipitación no es válida.")

            registro = {
                "fecha": fecha,
                "zona": zona,
                "temperatura": temperatura,
                "humedad": humedad,
                "viento": viento,
                "lluvia": lluvia
            }

            almacenamiento.agregar_registro(
                self.datos,
                registro
            )

            self.datos = almacenamiento.cargar_datos()

            logger.info(
                "Medición registrada correctamente: fecha=%s, zona=%s",
                fecha,
                zona
            )

            # Evaluación de alertas delegada en alertas.py
            alertas_activas = alertas.evaluar_alertas(registro)

            if alertas_activas:

                logger.warning(
                    "Alertas detectadas para la zona %s: %s",
                    zona,
                    ", ".join(alertas_activas)
                )

                mensaje_alertas = "\n".join(alertas_activas)

                messagebox.showwarning(
                    "Alertas meteorológicas",
                    f"Se han detectado las siguientes alertas:\n\n"
                    f"{mensaje_alertas}"
                )
            else:
                logger.info("Registro realizado sin alertas")

            messagebox.showinfo(
                "Registro correcto",
                "La medición se ha guardado correctamente."
            )

            self.mostrar_inicio()

        except ValueError as error:
            logger.warning(
                "Registro rechazado por validación o datos incorrectos: %s",
                error
            )
            messagebox.showerror(
                "Datos incorrectos",
                str(error)
            )

        except Exception as error:
            logger.error("Error al registrar la medición: %s", error)
            messagebox.showerror(
                "Error",
                f"No se ha podido guardar la medición:\n{error}"
            )

    # ========================================================
    # TABLAS
    # ========================================================

    def crear_tabla(self, parent, columnas):

        tabla = ttk.Treeview(
            parent,
            columns=columnas,
            show="headings",
            height=15
        )

        for columna in columnas:
            tabla.heading(
                columna,
                text=columna.capitalize()
            )

            tabla.column(
                columna,
                width=115,
                anchor="center"
            )

        tabla.pack(
            fill="both",
            expand=True,
            pady=10
        )

        return tabla

    def cargar_registros_tabla(self, tabla, registros):

        for elemento in tabla.get_children():
            tabla.delete(elemento)

        for indice, registro in enumerate(registros):

            valores = (
                registro.get("fecha", ""),
                registro.get("zona", ""),
                registro.get("temperatura", ""),
                registro.get("humedad", ""),
                registro.get("viento", ""),
                registro.get("lluvia", "")
            )

            tabla.insert(
                "",
                "end",
                iid=str(indice),
                values=valores
            )

    # ========================================================
    # HISTÓRICO
    # ========================================================

    def mostrar_historico(self):

        logger.info("Proceso iniciado: consulta del histórico")

        try:
            self.datos = almacenamiento.cargar_datos()
        except Exception as error:
            logger.error("Error al consultar el histórico: %s", error)
            messagebox.showerror(
                "Error",
                f"No se ha podido consultar el histórico:\n{error}"
            )
            return

        self.limpiar_contenido()
        self.crear_titulo("Histórico de mediciones")

        columnas = (
            "fecha",
            "zona",
            "temperatura",
            "humedad",
            "viento",
            "lluvia"
        )

        self.tabla_historico = self.crear_tabla(
            self.contenido,
            columnas
        )

        self.cargar_registros_tabla(
            self.tabla_historico,
            self.datos
        )

        botones = ttk.Frame(self.contenido)
        botones.pack(anchor="e", pady=10)

        ttk.Button(
            botones,
            text="Modificar registro",
            command=self.mostrar_modificacion
        ).pack(side="left", padx=5)

        ttk.Button(
            botones,
            text="Eliminar registro",
            command=self.eliminar_registro
        ).pack(side="left", padx=5)

        ttk.Button(
            botones,
            text="Actualizar",
            command=self.mostrar_historico
        ).pack(side="left", padx=5)

        logger.info(
            "Histórico mostrado correctamente. Registros: %s",
            len(self.datos)
        )

    # ========================================================
    # MODIFICACIÓN DE REGISTROS
    # ========================================================

    def mostrar_modificacion(self):

        seleccion = self.tabla_historico.selection()

        if not seleccion:
            logger.warning("Intento de modificación sin seleccionar registro")
            messagebox.showwarning(
                "Selección necesaria",
                "Selecciona un registro del histórico."
            )
            return

        indice = int(seleccion[0])

        if indice >= len(self.datos):
            logger.error("Índice de modificación fuera de rango: %s", indice)
            messagebox.showerror(
                "Error",
                "El registro seleccionado ya no está disponible."
            )
            return

        registro = self.datos[indice]

        logger.info(
            "Proceso iniciado: modificación del registro %s",
            indice
        )

        ventana = tk.Toplevel(self.ventana)
        ventana.title("Modificar medición")
        ventana.geometry("450x430")
        ventana.transient(self.ventana)
        ventana.grab_set()

        ttk.Label(
            ventana,
            text="Modificar registro",
            font=("Arial", 15, "bold")
        ).pack(pady=15)

        formulario = ttk.Frame(ventana, padding=15)
        formulario.pack(fill="both", expand=True)

        campos = [
            "fecha",
            "zona",
            "temperatura",
            "humedad",
            "viento",
            "lluvia"
        ]

        entradas = {}

        for fila, campo in enumerate(campos):

            ttk.Label(
                formulario,
                text=campo.capitalize()
            ).grid(
                row=fila,
                column=0,
                sticky="w",
                padx=5,
                pady=7
            )

            if campo == "zona":
                entrada = ttk.Combobox(
                    formulario,
                    values=self.zonas,
                    state="readonly",
                    width=25
                )
            else:
                entrada = ttk.Entry(
                    formulario,
                    width=28
                )

            entrada.grid(
                row=fila,
                column=1,
                padx=5,
                pady=7
            )

            entrada.insert(
                0,
                str(registro.get(campo, ""))
            )

            entradas[campo] = entrada

        def guardar_cambios():

            logger.info(
                "Proceso iniciado: guardar cambios del registro %s",
                indice
            )

            try:
                nuevos_valores = {
                    "fecha": entradas["fecha"].get().strip(),
                    "zona": entradas["zona"].get().strip(),
                    "temperatura": float(
                        entradas["temperatura"].get()
                    ),
                    "humedad": float(
                        entradas["humedad"].get()
                    ),
                    "viento": float(
                        entradas["viento"].get()
                    ),
                    "lluvia": float(
                        entradas["lluvia"].get()
                    )
                }

                # Validar todos los campos antes de modificar
                if not validaciones.validar_fecha(
                    nuevos_valores["fecha"]
                ):
                    raise ValueError("La fecha no es válida.")

                if not validaciones.validar_zona(
                    nuevos_valores["zona"]
                ):
                    raise ValueError("La zona no es válida.")

                if not validaciones.validar_temperatura(
                    nuevos_valores["temperatura"]
                ):
                    raise ValueError("La temperatura no es válida.")

                if not validaciones.validar_humedad(
                    nuevos_valores["humedad"]
                ):
                    raise ValueError("La humedad no es válida.")

                if not validaciones.validar_viento(
                    nuevos_valores["viento"]
                ):
                    raise ValueError("El viento no es válido.")

                if not validaciones.validar_lluvia(
                    nuevos_valores["lluvia"]
                ):
                    raise ValueError("La lluvia no es válida.")

                # Actualizar cada campo mediante almacenamiento.py
                for campo, valor in nuevos_valores.items():

                    almacenamiento.modificar_registro(
                        self.datos,
                        indice,
                        campo,
                        valor
                    )

                    # Recargar para mantener los datos sincronizados
                    self.datos = almacenamiento.cargar_datos()

                logger.info(
                    "Registro %s modificado correctamente",
                    indice
                )

                messagebox.showinfo(
                    "Modificación correcta",
                    "El registro se ha actualizado correctamente."
                )

                ventana.destroy()
                self.mostrar_historico()

            except ValueError as error:
                logger.warning(
                    "Modificación rechazada por datos incorrectos: %s",
                    error
                )
                messagebox.showerror(
                    "Datos incorrectos",
                    str(error)
                )

            except Exception as error:
                logger.error(
                    "Error al modificar el registro %s: %s",
                    indice,
                    error
                )
                messagebox.showerror(
                    "Error",
                    f"No se ha podido modificar el registro:\n{error}"
                )

        ttk.Button(
            ventana,
            text="Guardar cambios",
            command=guardar_cambios
        ).pack(pady=15)

    # ========================================================
    # ELIMINACIÓN DE REGISTROS
    # ========================================================

    def eliminar_registro(self):

        seleccion = self.tabla_historico.selection()

        if not seleccion:
            logger.warning("Intento de eliminación sin seleccionar registro")
            messagebox.showwarning(
                "Selección necesaria",
                "Selecciona un registro para eliminarlo."
            )
            return

        indice = int(seleccion[0])

        if indice >= len(self.datos):
            logger.error("Índice de eliminación fuera de rango: %s", indice)
            messagebox.showerror(
                "Error",
                "El registro seleccionado ya no está disponible."
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmar eliminación",
            "¿Seguro que deseas eliminar este registro?"
        )

        if not confirmar:
            logger.info("Eliminación cancelada por el usuario")
            return

        logger.info(
            "Proceso iniciado: eliminación del registro %s",
            indice
        )

        try:
            almacenamiento.borrar_registro(
                self.datos,
                indice
            )

            self.datos = almacenamiento.cargar_datos()

            logger.info(
                "Registro %s eliminado correctamente",
                indice
            )

            messagebox.showinfo(
                "Eliminación correcta",
                "El registro se ha eliminado correctamente."
            )

            self.mostrar_historico()

        except Exception as error:
            logger.error(
                "Error al eliminar el registro %s: %s",
                indice,
                error
            )
            messagebox.showerror(
                "Error",
                f"No se ha podido eliminar el registro:\n{error}"
            )

    # ========================================================
    # CONSULTA POR ZONA
    # ========================================================

    def mostrar_zona(self):

        logger.info("Proceso iniciado: consulta por zona geográfica")

        self.limpiar_contenido()
        self.crear_titulo("Consultar por zona geográfica")

        ttk.Label(
            self.contenido,
            text="Selecciona una zona:"
        ).pack(anchor="w", pady=5)

        self.seleccion_zona = ttk.Combobox(
            self.contenido,
            values=self.zonas,
            state="readonly",
            width=40
        )
        self.seleccion_zona.pack(anchor="w", pady=5)

        ttk.Button(
            self.contenido,
            text="Consultar",
            command=self.consultar_zona
        ).pack(anchor="w", pady=10)

        self.resultado_zona = ttk.Frame(self.contenido)
        self.resultado_zona.pack(
            fill="both",
            expand=True
        )

    def consultar_zona(self):

        zona = self.seleccion_zona.get().strip()

        if not zona:
            logger.warning("Consulta por zona sin seleccionar una zona")
            messagebox.showwarning(
                "Zona necesaria",
                "Selecciona una zona para realizar la consulta."
            )
            return

        try:
            registros = almacenamiento.filtrar_por_zona(
                self.datos,
                zona
            )

            logger.info(
                "Consulta por zona: %s. Registros encontrados: %s",
                zona,
                len(registros)
            )

            for widget in self.resultado_zona.winfo_children():
                widget.destroy()

            ttk.Label(
                self.resultado_zona,
                text=f"Resultados para: {zona}",
                style="Subtitulo.TLabel"
            ).pack(anchor="w", pady=10)

            if not registros:
                ttk.Label(
                    self.resultado_zona,
                    text="No existen mediciones para esta zona."
                ).pack(anchor="w")

                logger.info(
                    "Consulta sin resultados para la zona %s",
                    zona
                )
                return

            columnas = (
                "fecha",
                "zona",
                "temperatura",
                "humedad",
                "viento",
                "lluvia"
            )

            tabla = self.crear_tabla(
                self.resultado_zona,
                columnas
            )

            self.cargar_registros_tabla(
                tabla,
                registros
            )

        except Exception as error:
            logger.error(
                "Error en la consulta de la zona %s: %s",
                zona,
                error
            )
            messagebox.showerror(
                "Error",
                f"No se ha podido realizar la consulta:\n{error}"
            )

    # ========================================================
    # CONSULTA OPEN-METEO
    # ========================================================

    def mostrar_openmeteo(self):

        logger.info("Proceso iniciado: consulta Open-Meteo")

        self.limpiar_contenido()
        self.crear_titulo("Consulta Open-Meteo")

        formulario = ttk.Frame(self.contenido)
        formulario.pack(anchor="nw")

        ttk.Label(
            formulario,
            text="Localidad:"
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=5,
            pady=8
        )

        self.ciudad_openmeteo = ttk.Entry(
            formulario,
            width=35
        )
        self.ciudad_openmeteo.grid(
            row=0,
            column=1,
            padx=5,
            pady=8
        )

        ttk.Label(
            formulario,
            text="Fecha inicio (AAAA-MM-DD):"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            padx=5,
            pady=8
        )

        self.fecha_inicio = ttk.Entry(
            formulario,
            width=35
        )
        self.fecha_inicio.grid(
            row=1,
            column=1,
            padx=5,
            pady=8
        )

        ttk.Label(
            formulario,
            text="Fecha fin (AAAA-MM-DD):"
        ).grid(
            row=2,
            column=0,
            sticky="w",
            padx=5,
            pady=8
        )

        self.fecha_fin = ttk.Entry(
            formulario,
            width=35
        )
        self.fecha_fin.grid(
            row=2,
            column=1,
            padx=5,
            pady=8
        )

        self.fecha_inicio.insert(0, date.today().isoformat())
        self.fecha_fin.insert(0, date.today().isoformat())

        ttk.Button(
            formulario,
            text="Consultar Open-Meteo",
            command=self.consultar_openmeteo
        ).grid(
            row=3,
            column=1,
            sticky="e",
            padx=5,
            pady=15
        )

        self.resultado_openmeteo = ttk.Frame(
            self.contenido
        )
        self.resultado_openmeteo.pack(
            fill="both",
            expand=True
        )

    def consultar_openmeteo(self):

        ciudad = self.ciudad_openmeteo.get().strip()
        inicio = self.fecha_inicio.get().strip()
        fin = self.fecha_fin.get().strip()

        logger.info(
            "Consulta Open-Meteo solicitada para localidad: %s",
            ciudad
        )

        try:
            if not validaciones.validar_ciudad(ciudad):
                raise ValueError("Introduce una localidad válida.")

            if not validaciones.validar_fecha(inicio):
                raise ValueError("La fecha de inicio no es válida.")

            if not validaciones.validar_fecha(fin):
                raise ValueError("La fecha de fin no es válida.")

            if inicio > fin:
                raise ValueError(
                    "La fecha de inicio no puede ser posterior a la fecha fin."
                )

            datos = openmeteo.obtener_datos_openmeteo(
                ciudad,
                inicio,
                fin
            )

            for widget in self.resultado_openmeteo.winfo_children():
                widget.destroy()

            if not datos:
                logger.warning(
                    "Open-Meteo no devolvió datos para %s",
                    ciudad
                )
                messagebox.showwarning(
                    "Sin resultados",
                    "No se han obtenido datos para la consulta."
                )
                return

            logger.info(
                "Consulta Open-Meteo completada para %s",
                ciudad
            )

            # La API devuelve las mediciones agrupadas en daily
            daily = datos.get("daily", datos)

            fechas = daily.get("time", [])

            temperaturas = daily.get(
                "temperature_2m_mean", []
            )

            humedades = daily.get(
                "relative_humidity_2m_mean", []
            )

            vientos = daily.get(
                "wind_speed_10m_max", []
            )

            lluvias = daily.get(
                "precipitation_sum", []
            )

            ttk.Label(
                self.resultado_openmeteo,
                text=f"Resultados meteorológicos: {ciudad}",
                style="Subtitulo.TLabel"
            ).pack(anchor="w", pady=10)

            columnas = (
                "fecha",
                "temperatura",
                "humedad",
                "viento",
                "lluvia"
            )

            tabla = self.crear_tabla(
                self.resultado_openmeteo,
                columnas
            )

            for i, fecha in enumerate(fechas):

                temperatura = (
                    temperaturas[i]
                    if i < len(temperaturas) else ""
                )

                humedad = (
                    humedades[i]
                    if i < len(humedades) else ""
                )

                viento = (
                    vientos[i]
                    if i < len(vientos) else ""
                )

                lluvia = (
                    lluvias[i]
                    if i < len(lluvias) else ""
                )

                tabla.insert(
                    "",
                    "end",
                    values=(
                        fecha,
                        temperatura,
                        humedad,
                        viento,
                        lluvia
                    )
                )

            logger.info(
                "Resultados Open-Meteo mostrados. Localidad: %s. "
                "Filas: %s",
                ciudad,
                len(fechas)
            )

        except ValueError as error:
            logger.warning(
                "Consulta Open-Meteo rechazada: %s",
                error
            )
            messagebox.showerror(
                "Datos incorrectos",
                str(error)
            )

        except Exception as error:
            logger.error(
                "Error en consulta Open-Meteo para %s: %s",
                ciudad,
                error
            )
            messagebox.showerror(
                "Error",
                f"No se ha podido consultar Open-Meteo:\n{error}"
            )


    # ========================================================
    # CÁLCULO DE ESTADÍSTICAS
    # ========================================================

    def mostrar_estadisticas(self):
        """Muestra el formulario para calcular estadísticas por fechas."""
        logger.info("Proceso iniciado: mostrar cálculo de estadísticas")

        self.limpiar_contenido()
        self.crear_titulo("Cálculo de estadísticas")

        formulario = ttk.Frame(self.contenido)
        formulario.pack(anchor="nw", fill="x")

        ttk.Label(
            formulario,
            text="Fecha inicial (AAAA-MM-DD):"
        ).grid(row=0, column=0, sticky="w", padx=5, pady=8)

        self.estadistica_fecha_inicio = ttk.Entry(formulario, width=25)
        self.estadistica_fecha_inicio.grid(
            row=0, column=1, padx=5, pady=8
        )
        self.estadistica_fecha_inicio.insert(0, date.today().replace(day=1).isoformat())

        ttk.Label(
            formulario,
            text="Fecha final (AAAA-MM-DD):"
        ).grid(row=1, column=0, sticky="w", padx=5, pady=8)

        self.estadistica_fecha_fin = ttk.Entry(formulario, width=25)
        self.estadistica_fecha_fin.grid(
            row=1, column=1, padx=5, pady=8
        )
        self.estadistica_fecha_fin.insert(0, date.today().isoformat())

        ttk.Button(
            formulario,
            text="Calcular",
            command=self.ejecutar_calculo_estadisticas
        ).grid(row=2, column=1, sticky="e", padx=5, pady=12)

        self.resultado_estadisticas = ttk.Frame(self.contenido)
        self.resultado_estadisticas.pack(
            fill="both", expand=True, pady=10
        )

    def ejecutar_calculo_estadisticas(self):
        """Valida las fechas y presenta media, mediana, moda, mínimo y máximo."""
        inicio = self.estadistica_fecha_inicio.get().strip()
        fin = self.estadistica_fecha_fin.get().strip()

        try:
            if not validaciones.validar_fecha(inicio):
                raise ValueError("La fecha inicial no es válida.")

            if not validaciones.validar_fecha(fin):
                raise ValueError("La fecha final no es válida.")

            if inicio > fin:
                raise ValueError(
                    "La fecha inicial no puede ser posterior a la fecha final."
                )

            self.datos = almacenamiento.cargar_datos()
            resultado = estadisticas.calcular_estadisticas(
                self.datos, inicio, fin
            )

            for widget in self.resultado_estadisticas.winfo_children():
                widget.destroy()

            logger.info(
                "Estadísticas calculadas entre %s y %s. Registros: %s",
                inicio, fin, resultado["total_registros"]
            )

            ttk.Label(
                self.resultado_estadisticas,
                text=(
                    f"Periodo: {inicio} a {fin} | "
                    f"Registros: {resultado['total_registros']}"
                ),
                style="Subtitulo.TLabel"
            ).pack(anchor="w", pady=8)

            if resultado["total_registros"] == 0:
                ttk.Label(
                    self.resultado_estadisticas,
                    text="No hay mediciones en el periodo seleccionado."
                ).pack(anchor="w")
                return

            columnas = (
                "variable", "media", "mediana", "moda", "mínimo", "máximo"
            )
            tabla = ttk.Treeview(
                self.resultado_estadisticas,
                columns=columnas,
                show="headings",
                height=8
            )

            encabezados = {
                "variable": "Variable",
                "media": "Media",
                "mediana": "Mediana",
                "moda": "Moda",
                "mínimo": "Mínimo",
                "máximo": "Máximo",
            }

            anchos = {
                "variable": 150,
                "media": 100,
                "mediana": 100,
                "moda": 150,
                "mínimo": 100,
                "máximo": 100,
            }

            for columna in columnas:
                tabla.heading(columna, text=encabezados[columna])
                tabla.column(
                    columna, width=anchos[columna], anchor="center"
                )

            tabla.pack(fill="x", expand=False, pady=8)

            for campo, valores in resultado["variables"].items():
                if valores["cantidad"] == 0:
                    fila = (
                        f"{valores['etiqueta']} ({valores['unidad']})",
                        "Sin datos", "Sin datos", "Sin datos",
                        "Sin datos", "Sin datos"
                    )
                else:
                    moda = ", ".join(
                        f"{valor:g}" for valor in valores["moda"]
                    )
                    fila = (
                        f"{valores['etiqueta']} ({valores['unidad']})",
                        f"{valores['media']:.2f}",
                        f"{valores['mediana']:.2f}",
                        moda,
                        f"{valores['minimo']:.2f}",
                        f"{valores['maximo']:.2f}",
                    )
                tabla.insert("", "end", values=fila)

            ttk.Label(
                self.resultado_estadisticas,
                text=(
                    "La moda puede mostrar varios valores si hay más de "
                    "uno que se repite con la misma frecuencia."
                ),
                wraplength=750
            ).pack(anchor="w", pady=8)

        except ValueError as error:
            logger.warning("Cálculo de estadísticas rechazado: %s", error)
            messagebox.showerror("Datos incorrectos", str(error))

        except Exception as error:
            logger.exception("Error al calcular estadísticas")
            messagebox.showerror(
                "Error",
                f"No se han podido calcular las estadísticas:\\n{error}"
            )

    # ========================================================
    # CIERRE DE LA APLICACIÓN
    # ========================================================

    def cerrar_aplicacion(self):

        logger.info("Cierre de la aplicación gráfica EcoClima")
        self.ventana.destroy()


# ============================================================
# EJECUCIÓN
# ============================================================

if __name__ == "__main__":

    try:
        ventana = tk.Tk()
        aplicacion = EcoClimaApp(ventana)
        ventana.mainloop()

    except Exception as error:
        logger.critical(
            "Error crítico al iniciar o ejecutar EcoClima: %s",
            error
        )
        raise
