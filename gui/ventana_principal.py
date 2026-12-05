"""Ventana principal de escritorio (Tkinter): barra lateral de funciones y zona de contenido."""
import os
import queue
import threading
import tkinter
import webbrowser
from tkinter import ttk

from gui import estilos
from gui.cliente_api import ClienteAPI, ErrorAPI
from gui.constantes import (
    COLOR_DE_CONEXION_ACTIVA,
    COLOR_DE_SIN_CONEXION,
    DIRECCION_DE_TAILSCALE,
    DIRECCION_POR_DEFECTO,
    INTERVALO_DE_COMPROBACION_EN_MILISEGUNDOS,
    INTERVALO_DE_LECTURA_DE_RESULTADOS_EN_MILISEGUNDOS,
)
from gui.vistas.vista_calendario import VistaCalendario
from gui.vistas.vista_calificaciones import VistaCalificaciones
from gui.vistas.vista_descargas import VistaDescargas
from gui.vistas.vista_estado_tareas import VistaEstadoTareas
from gui.vistas.vista_inicio import VistaInicio
from gui.vistas.vista_materias import VistaMaterias
from gui.vistas.vista_notas import VistaNotas
from gui.vistas.vista_registrar_tarea import VistaRegistrarTarea

DIRECCION_DEL_SERVIDOR = os.environ.get("UNIVOPUS_DIRECCION", DIRECCION_POR_DEFECTO)

# (nombre de la pantalla, texto del botón); el mismo orden que el menú de la versión web
FUNCIONES_DE_LA_BARRA_LATERAL = (
    ("inicio", "Inicio"),
    ("registrar_tarea", "Registrar tarea"),
    ("estado_tareas", "Administrar estado"),
    ("materias", "Materias"),
    ("calendario", "Calendario"),
    ("notas", "Notas"),
    ("calificaciones", "Calificaciones"),
    ("descargas", "Descargas"),
)

class VentanaPrincipal(tkinter.Tk):
    """Ventana de Univopus: barra lateral para cambiar de pantalla y barra de estado.

    No contiene lógica de negocio: todo lo pide al servidor a través de ClienteAPI. La barra
    de estado incluye un indicador que dice si el backend responde o no.
    """

    def __init__(self, direccion_del_servidor: str | None = None):
        """Crea la ventana y sus pantallas, muestra la de inicio y empieza a vigilar la conexión.

        Args:
            direccion_del_servidor (str | None): dirección del servidor; si es None se usa la
                variable UNIVOPUS_DIRECCION o, si no existe, http://127.0.0.1:5000.
        """
        super().__init__()
        self.title("Univopus")
        self.geometry("1180x760")
        self.minsize(1040, 680)
        estilos.aplicar_tema(self, estilos.leer_modo_guardado())

        direccion_elegida = direccion_del_servidor or DIRECCION_DEL_SERVIDOR
        self._direccion_local = direccion_elegida.rstrip("/") + "/"
        self.cliente_api = ClienteAPI(direccion_elegida)

        self._conectado = None
        self._ultimo_motivo_sin_conexion = ""
        self._comprobacion_en_curso = False
        self._resultados_de_conexion = queue.Queue()
        self._identificador_del_ciclo_de_comprobacion = None
        self._identificador_de_la_lectura_de_resultados = None
        self._botones_de_la_barra = {}

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._crear_barra_lateral()
        zona_de_contenido = ttk.Frame(self)
        zona_de_contenido.grid(row=0, column=1, sticky="nsew")
        zona_de_contenido.columnconfigure(0, weight=1)
        zona_de_contenido.rowconfigure(0, weight=1)

        self._pantallas = {
            "inicio": VistaInicio(zona_de_contenido, self),
            "registrar_tarea": VistaRegistrarTarea(zona_de_contenido, self),
            "estado_tareas": VistaEstadoTareas(zona_de_contenido, self),
            "materias": VistaMaterias(zona_de_contenido, self),
            "calendario": VistaCalendario(zona_de_contenido, self),
            "notas": VistaNotas(zona_de_contenido, self),
            "calificaciones": VistaCalificaciones(zona_de_contenido, self),
            "descargas": VistaDescargas(zona_de_contenido, self),
        }
        for pantalla in self._pantallas.values():
            pantalla.grid(row=0, column=0, sticky="nsew")

        self._crear_barra_de_estado()
        estilos.recolorear_widgets_clasicos(self)
        self._nombre_de_pantalla_actual = "inicio"
        self.mostrar("inicio")

        self._iniciar_ciclo_de_comprobacion()
        self._recoger_resultados_de_conexion()

    def _crear_barra_lateral(self) -> None:
        """Dibuja la barra lateral oscura: un botón por función, tema y botones para abrir el navegador."""
        barra_lateral = ttk.Frame(self, style="Barra.TFrame", padding=(10, 16))
        barra_lateral.grid(row=0, column=0, sticky="ns")
        ttk.Label(barra_lateral, text="Univopus", style="BarraTitulo.TLabel").pack(anchor="w", padx=6)
        ttk.Label(barra_lateral, text="GESTOR ACADÉMICO", style="BarraApagado.TLabel").pack(anchor="w", padx=6, pady=(0, 14))
        for nombre_de_pantalla, texto_del_boton in FUNCIONES_DE_LA_BARRA_LATERAL:
            boton = ttk.Button(
                barra_lateral,
                text=texto_del_boton,
                width=17,
                style="Barra.TButton",
                command=lambda pantalla_elegida=nombre_de_pantalla: self.mostrar(pantalla_elegida),
            )
            boton.pack(fill="x", pady=1)
            self._botones_de_la_barra[nombre_de_pantalla] = boton

        ttk.Separator(barra_lateral, style="Barra.TSeparator").pack(fill="x", pady=12)
        ttk.Button(
            barra_lateral, text="Actualizar", style="Barra.TButton", command=self.actualizar_pantalla_actual
        ).pack(fill="x", pady=1)
        self._boton_de_tema = ttk.Button(
            barra_lateral, style="Barra.TButton", command=self.cambiar_tema
        )
        self._boton_de_tema.pack(fill="x", pady=1)
        self._escribir_texto_del_boton_de_tema()

        ttk.Separator(barra_lateral, style="Barra.TSeparator").pack(fill="x", pady=12)
        ttk.Label(barra_lateral, text="ABRIR EN EL NAVEGADOR", style="BarraApagado.TLabel").pack(anchor="w", padx=6, pady=(0, 4))
        ttk.Button(
            barra_lateral, text="Link local", style="Barra.TButton", command=self.abrir_enlace_local
        ).pack(fill="x", pady=1)
        ttk.Button(
            barra_lateral, text="Link Tailscale", style="Barra.TButton", command=self.abrir_enlace_de_tailscale
        ).pack(fill="x", pady=1)

    def _escribir_texto_del_boton_de_tema(self) -> None:
        """Pone en el botón de tema la acción que hará al pulsarlo (pasar a oscuro o a claro)."""
        self._boton_de_tema.config(text="Modo claro" if estilos.modo() == "oscuro" else "Modo oscuro")

    def cambiar_tema(self) -> None:
        """Alterna entre el modo claro y el oscuro, lo recuerda y vuelve a dibujar la pantalla actual."""
        nuevo_modo = "claro" if estilos.modo() == "oscuro" else "oscuro"
        estilos.aplicar_tema(self, nuevo_modo)
        estilos.guardar_modo(nuevo_modo)
        self._escribir_texto_del_boton_de_tema()
        self.actualizar_pantalla_actual()

    def _crear_barra_de_estado(self) -> None:
        """Dibuja la barra inferior: indicador de conexión a la izquierda y avisos a su lado."""
        barra_de_estado = ttk.Frame(self, style="Estado.TFrame", padding=(12, 6))
        barra_de_estado.grid(row=1, column=0, columnspan=2, sticky="ew")
        self._punto_de_conexion = ttk.Label(barra_de_estado, text="●", style="Estado.TLabel")
        self._punto_de_conexion.pack(side="left")
        self._etiqueta_de_conexion = ttk.Label(barra_de_estado, text="Comprobando conexión…", style="Estado.TLabel")
        self._etiqueta_de_conexion.pack(side="left", padx=(4, 16))
        self._etiqueta_de_estado = ttk.Label(barra_de_estado, text="", anchor="w", style="Estado.TLabel")
        self._etiqueta_de_estado.pack(side="left", fill="x", expand=True)

    # ------------------------------------------------------------------ navegación
    def mostrar(self, nombre_de_pantalla: str) -> None:
        """Muestra una pantalla y le pide que se actualice con los datos del servidor.

        Args:
            nombre_de_pantalla (str): "inicio", "registrar_tarea", "estado_tareas", "materias",
                "calendario", "notas", "calificaciones" o "descargas".
        """
        self._nombre_de_pantalla_actual = nombre_de_pantalla
        for nombre, boton in self._botones_de_la_barra.items():
            boton.config(style="BarraActivo.TButton" if nombre == nombre_de_pantalla else "Barra.TButton")
        pantalla = self._pantallas[nombre_de_pantalla]
        pantalla.tkraise()
        pantalla.actualizar()

    def actualizar_pantalla_actual(self) -> None:
        """Vuelve a pedir los datos de la pantalla que se está viendo."""
        self._pantallas[self._nombre_de_pantalla_actual].actualizar()

    def editar_tarea(self, tarea: dict) -> None:
        """Abre la pantalla de registrar tarea con los datos de una tarea existente.

        Args:
            tarea (dict): la tarea tal como la entrega la API.
        """
        self.mostrar("registrar_tarea")
        self._pantallas["registrar_tarea"].preparar_edicion(tarea)

    def nueva_tarea_en_fecha(self, fecha_limite: str) -> None:
        """Abre la pantalla de registrar tarea con la fecha límite elegida (botón «+» del calendario).

        Args:
            fecha_limite (str): fecha en formato AAAA-MM-DD.
        """
        self.mostrar("registrar_tarea")
        self._pantallas["registrar_tarea"].preparar_nueva(fecha_limite)

    # ------------------------------------------------------------------ navegador web
    def abrir_en_el_navegador(self, direccion: str) -> None:
        """Abre una dirección en el navegador predeterminado del sistema.

        Args:
            direccion (str): dirección completa, por ejemplo http://127.0.0.1:5000/.
        """
        if not webbrowser.open(direccion):
            self.avisar(f"No se pudo abrir el navegador con {direccion}")

    def abrir_enlace_local(self) -> None:
        """Abre la versión web del backend con la dirección local (la misma que usa la ventana)."""
        self.abrir_en_el_navegador(self._direccion_local)

    def abrir_enlace_de_tailscale(self) -> None:
        """Abre la versión web con el enlace público de Tailscale."""
        self.abrir_en_el_navegador(DIRECCION_DE_TAILSCALE)

    # ------------------------------------------------------------------ indicador de conexión
    def _iniciar_ciclo_de_comprobacion(self) -> None:
        """Lanza una comprobación de conexión y programa la siguiente (se repite mientras la ventana exista)."""
        if not self._comprobacion_en_curso:
            self._comprobacion_en_curso = True
            hilo_de_comprobacion = threading.Thread(target=self._consultar_salud_del_backend, daemon=True)
            hilo_de_comprobacion.start()
        self._identificador_del_ciclo_de_comprobacion = self.after(
            INTERVALO_DE_COMPROBACION_EN_MILISEGUNDOS, self._iniciar_ciclo_de_comprobacion
        )

    def _consultar_salud_del_backend(self) -> None:
        """Pregunta al backend si está encendido y deja la respuesta en la cola de resultados.

        Corre en un hilo aparte para que la ventana no se congele esperando al servidor. Este
        hilo NO toca ningún widget de Tkinter (no es seguro): solo usa la cola.
        """
        try:
            if self.cliente_api.comprobar_salud():
                self._resultados_de_conexion.put((True, ""))
            else:
                self._resultados_de_conexion.put((False, "El backend respondió algo inesperado."))
        except ErrorAPI as error:
            self._resultados_de_conexion.put((False, str(error)))

    def _recoger_resultados_de_conexion(self) -> None:
        """Lee la cola desde el hilo principal de Tkinter y actualiza el indicador."""
        try:
            while True:
                conectado, motivo = self._resultados_de_conexion.get_nowait()
                self._comprobacion_en_curso = False
                self._mostrar_conexion(conectado, motivo)
        except queue.Empty:
            pass
        self._identificador_de_la_lectura_de_resultados = self.after(
            INTERVALO_DE_LECTURA_DE_RESULTADOS_EN_MILISEGUNDOS, self._recoger_resultados_de_conexion
        )

    def _mostrar_conexion(self, conectado: bool, motivo: str) -> None:
        """Pinta el indicador según el estado de la conexión.

        Si la conexión vuelve después de haberse perdido, limpia los avisos y recarga la pantalla actual.

        Args:
            conectado (bool): True si el backend respondió bien.
            motivo (str): explicación cuando no hay conexión (mensaje del cliente); vacío si hay conexión.
        """
        if conectado:
            self._punto_de_conexion.config(foreground=COLOR_DE_CONEXION_ACTIVA)
            self._etiqueta_de_conexion.config(text="Conectado al backend", foreground="")
        else:
            self._ultimo_motivo_sin_conexion = motivo
            if self._etiqueta_de_estado.cget("text") == motivo:
                self.limpiar_aviso()
            self._punto_de_conexion.config(foreground=COLOR_DE_SIN_CONEXION)
            self._etiqueta_de_conexion.config(
                text=f"Sin conexión: {motivo}", foreground=COLOR_DE_SIN_CONEXION
            )
        conexion_recuperada = conectado and self._conectado is False
        self._conectado = conectado
        if conexion_recuperada:
            self.limpiar_aviso()
            self.actualizar_pantalla_actual()

    def destroy(self) -> None:
        """Cierra la ventana cancelando antes las comprobaciones programadas con after()."""
        for identificador in (
            self._identificador_del_ciclo_de_comprobacion,
            self._identificador_de_la_lectura_de_resultados,
        ):
            if identificador is not None:
                self.after_cancel(identificador)
        super().destroy()

    # ------------------------------------------------------------------ avisos
    def avisar(self, texto_del_aviso: str) -> None:
        """Muestra un mensaje en la barra de estado.

        Si el mensaje es el mismo motivo que ya muestra el indicador de «sin conexión», no se
        repite (así no aparece dos veces).

        Args:
            texto_del_aviso (str): el mensaje a mostrar.
        """
        if self._conectado is False and texto_del_aviso == self._ultimo_motivo_sin_conexion:
            return
        self._etiqueta_de_estado.config(text=texto_del_aviso)

    def limpiar_aviso(self) -> None:
        """Borra el mensaje de la barra de estado."""
        self._etiqueta_de_estado.config(text="")