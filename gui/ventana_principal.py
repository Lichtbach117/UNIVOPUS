"""Ventana principal de escritorio (Tkinter): barra lateral de funciones y zona de contenido."""
import os
import tkinter
from tkinter import ttk

from gui.cliente_api import ClienteAPI
from gui.constantes import DIRECCION_POR_DEFECTO
from gui.vistas.vista_descargas import VistaDescargas
from gui.vistas.vista_estado_tareas import VistaEstadoTareas
from gui.vistas.vista_inicio import VistaInicio
from gui.vistas.vista_materias import VistaMaterias
from gui.vistas.vista_registrar_tarea import VistaRegistrarTarea

DIRECCION_DEL_SERVIDOR = os.environ.get("UNIVOPUS_DIRECCION", DIRECCION_POR_DEFECTO)

# (nombre de la pantalla, letra de la función en la barra lateral, texto del botón)
FUNCIONES_DE_LA_BARRA_LATERAL = (
    ("inicio", "a", "Inicio"),
    ("registrar_tarea", "b", "Registrar tarea"),
    ("estado_tareas", "c", "Administrar estado"),
    ("materias", "d", "Materias"),
    ("descargas", "g", "Descargas"),
)
FUNCIONES_PENDIENTES = (("i", "Calendario"), ("j", "Notas"))


class VentanaPrincipal(tkinter.Tk):
    """Ventana de Univopus: una barra lateral para cambiar de pantalla y una barra de estado.

    No contiene lógica de negocio: todo lo pide al servidor a través de ClienteAPI.
    """

    def __init__(self, direccion_del_servidor: str | None = None):
        """Crea la ventana y sus pantallas, y muestra la de inicio.

        Args:
            direccion_del_servidor (str | None): dirección del servidor; si es None se usa la
                variable UNIVOPUS_DIRECCION o, si no existe, http://127.0.0.1:5000.
        """
        super().__init__()
        self.title("Univopus")
        self.geometry("1100x680")
        self.minsize(880, 580)
        ttk.Style(self).theme_use("clam")

        self.cliente_api = ClienteAPI(direccion_del_servidor or DIRECCION_DEL_SERVIDOR)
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
            "descargas": VistaDescargas(zona_de_contenido, self),
        }
        for pantalla in self._pantallas.values():
            pantalla.grid(row=0, column=0, sticky="nsew")

        self._etiqueta_de_estado = ttk.Label(self, text="", anchor="w", padding=(10, 4))
        self._etiqueta_de_estado.grid(row=1, column=0, columnspan=2, sticky="ew")

        self._nombre_de_pantalla_actual = "inicio"
        self.mostrar("inicio")

    def _crear_barra_lateral(self) -> None:
        """Dibuja la barra lateral con un botón por función, igual que la versión web."""
        barra_lateral = ttk.Frame(self, padding=12)
        barra_lateral.grid(row=0, column=0, sticky="ns")
        ttk.Label(barra_lateral, text="Univopus", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        ttk.Label(barra_lateral, text="funciones").pack(anchor="w", pady=(0, 10))
        for nombre_de_pantalla, letra_de_la_funcion, texto_del_boton in FUNCIONES_DE_LA_BARRA_LATERAL:
            ttk.Button(
                barra_lateral,
                text=f"{letra_de_la_funcion}   {texto_del_boton}",
                width=20,
                command=lambda pantalla_elegida=nombre_de_pantalla: self.mostrar(pantalla_elegida),
            ).pack(pady=2)
        for letra_de_la_funcion, texto_del_boton in FUNCIONES_PENDIENTES:
            ttk.Button(
                barra_lateral,
                text=f"{letra_de_la_funcion}   {texto_del_boton} (pronto)",
                width=20,
                state="disabled",
            ).pack(pady=2)
        ttk.Separator(barra_lateral).pack(fill="x", pady=12)
        ttk.Button(
            barra_lateral, text="Actualizar", width=20, command=self.actualizar_pantalla_actual
        ).pack()

    def mostrar(self, nombre_de_pantalla: str) -> None:
        """Muestra una pantalla y le pide que se actualice con los datos del servidor.

        Args:
            nombre_de_pantalla (str): "inicio", "registrar_tarea", "estado_tareas", "materias"
                o "descargas".
        """
        self._nombre_de_pantalla_actual = nombre_de_pantalla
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

    def avisar(self, texto_del_aviso: str) -> None:
        """Muestra un mensaje en la barra de estado.

        Args:
            texto_del_aviso (str): el mensaje a mostrar.
        """
        self._etiqueta_de_estado.config(text=texto_del_aviso)

    def limpiar_aviso(self) -> None:
        """Borra el mensaje de la barra de estado."""
        self._etiqueta_de_estado.config(text="")
