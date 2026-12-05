"""Pantalla de calendario mensual con las tareas de cada día (función e)."""
import calendar
import tkinter
from datetime import date
from tkinter import ttk

from gui.vistas.vista_base import VistaBase

NOMBRES_DE_LOS_MESES = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)
NOMBRES_DE_LOS_DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")
TAREAS_VISIBLES_POR_DIA = 2


class _Globo:
    """Texto flotante pequeño que aparece al pasar el puntero sobre un widget (como el title de la web)."""

    def __init__(self, widget: tkinter.Misc, texto: str):
        """Asocia el texto al widget.

        Args:
            widget (tkinter.Misc): widget sobre el que se muestra el texto.
            texto (str): contenido del globo.
        """
        self._widget = widget
        self._texto = texto
        self._ventana = None
        widget.bind("<Enter>", self._mostrar, add="+")
        widget.bind("<Leave>", self._ocultar, add="+")
        widget.bind("<ButtonPress>", self._ocultar, add="+")
        widget.bind("<Destroy>", self._ocultar, add="+")

    def _mostrar(self, _evento=None) -> None:
        """Dibuja el globo justo debajo del widget."""
        if self._ventana is not None:
            return
        self._ventana = tkinter.Toplevel(self._widget)
        self._ventana.wm_overrideredirect(True)
        self._ventana.geometry(f"+{self._widget.winfo_rootx()}+{self._widget.winfo_rooty() + self._widget.winfo_height() + 4}")
        tkinter.Label(
            self._ventana, text=self._texto, background="#0b1120", foreground="#ffffff",
            padx=8, pady=4, borderwidth=1, relief="solid",
        ).pack()

    def _ocultar(self, _evento=None) -> None:
        """Quita el globo si está visible."""
        if self._ventana is not None:
            self._ventana.destroy()
            self._ventana = None


class VistaCalendario(VistaBase):
    """Muestra un mes en una cuadrícula; al hacer clic en una tarea se abre para editarla."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye la cabecera de navegación y la cuadrícula del mes.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        hoy = date.today()
        self._anio = hoy.year
        self._mes = hoy.month
        self._tareas_por_fecha = {}

        cabecera = ttk.Frame(self)
        cabecera.pack(fill="x", pady=(0, 10))
        ttk.Label(cabecera, text="Calendario", style="Titulo.TLabel").pack(side="left")
        ttk.Button(cabecera, text="Hoy", width=6, command=self._ir_a_hoy).pack(side="right")
        ttk.Button(cabecera, text="›", style="Flecha.TButton", width=3, command=lambda: self._mover_mes(1)).pack(side="right", padx=6)
        self._etiqueta_del_mes = ttk.Label(cabecera, text="", style="Subtitulo.TLabel", width=18, anchor="center")
        self._etiqueta_del_mes.pack(side="right")
        ttk.Button(cabecera, text="‹", style="Flecha.TButton", width=3, command=lambda: self._mover_mes(-1)).pack(side="right", padx=6)

        leyenda = ttk.Frame(self)
        leyenda.pack(fill="x", pady=(0, 8))
        for estilo, texto in (
            ("ChipPendiente.TLabel", "Pendiente"), ("ChipProgreso.TLabel", "En progreso"),
            ("ChipCompletada.TLabel", "Completada"), ("ChipVencida.TLabel", "Vencida"),
        ):
            ttk.Label(leyenda, text=texto, style=estilo).pack(side="left", padx=(0, 8))
        ttk.Label(
            leyenda, text="Haz clic en una tarea para editarla o en «+» para crear una en ese día.", style="Apagado.TLabel"
        ).pack(side="left", padx=8)

        self._cuadricula = ttk.Frame(self)
        self._cuadricula.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ datos
    def actualizar(self) -> None:
        """Pide todas las tareas al servidor y dibuja el mes que se está viendo."""
        consulta_exitosa, tareas = self.llamar_api(self.cliente_api.listar_tareas)
        if not consulta_exitosa:
            return
        self._tareas_por_fecha = {}
        for tarea in tareas:
            self._tareas_por_fecha.setdefault(tarea["fecha_limite"], []).append(tarea)
        self._dibujar_mes()

    def _mover_mes(self, cambio: int) -> None:
        """Pasa al mes siguiente (+1) o anterior (-1) sin volver a pedir datos."""
        indice = self._anio * 12 + (self._mes - 1) + cambio
        self._anio, self._mes = divmod(indice, 12)
        self._mes += 1
        self._dibujar_mes()

    def _ir_a_hoy(self) -> None:
        """Vuelve al mes actual."""
        hoy = date.today()
        self._anio, self._mes = hoy.year, hoy.month
        self._dibujar_mes()

    # ------------------------------------------------------------------ dibujo
    @staticmethod
    def _estilo_de_la_tarea(tarea: dict) -> str:
        """Elige el color de la etiqueta de una tarea según su estado."""
        if tarea["estado"] == "completada":
            return "ChipCompletada.TLabel"
        if tarea["vencida"]:
            return "ChipVencida.TLabel"
        if tarea["estado"] == "en_progreso":
            return "ChipProgreso.TLabel"
        return "ChipPendiente.TLabel"

    def _crear_boton_de_nueva_tarea(self, cabecera_del_dia: ttk.Frame, fecha: date, fuera_del_mes: bool) -> None:
        """Dibuja el botón «+» de un día: abre «Registrar tarea» con esa fecha ya escrita.

        Args:
            cabecera_del_dia (ttk.Frame): marco superior de la celda del día.
            fecha (date): día al que pertenece el botón.
            fuera_del_mes (bool): True si el día es de otro mes (se dibuja más apagado).
        """
        estilo_normal = "DiaBotonFuera.TLabel" if fuera_del_mes else "DiaBoton.TLabel"
        boton = ttk.Label(cabecera_del_dia, text="+", style=estilo_normal, cursor="hand2")
        boton.pack(side="right", padx=2)
        boton.bind("<Enter>", lambda evento: boton.config(style="DiaBotonActivo.TLabel"), add="+")
        boton.bind("<Leave>", lambda evento: boton.config(style=estilo_normal), add="+")
        boton.bind("<Button-1>", lambda evento: self.ventana_principal.nueva_tarea_en_fecha(fecha.isoformat()))
        _Globo(boton, f"Nueva tarea para {fecha:%d/%m/%Y}")

    def _dibujar_mes(self) -> None:
        """Dibuja la cuadrícula del mes: cabecera de días y una celda por fecha con sus tareas."""
        self._etiqueta_del_mes.config(text=f"{NOMBRES_DE_LOS_MESES[self._mes - 1]} {self._anio}")
        for widget in self._cuadricula.winfo_children():
            widget.destroy()
        fechas = list(calendar.Calendar(firstweekday=0).itermonthdates(self._anio, self._mes))
        semanas = len(fechas) // 7
        hoy = date.today()
        for columna, nombre in enumerate(NOMBRES_DE_LOS_DIAS):
            self._cuadricula.columnconfigure(columna, weight=1, uniform="dias")
            ttk.Label(self._cuadricula, text=nombre, style="DiaCabecera.TLabel").grid(row=0, column=columna, sticky="ew", pady=(0, 4))
        for semana in range(semanas):
            self._cuadricula.rowconfigure(semana + 1, weight=1, uniform="semanas", minsize=84)
        for posicion, fecha in enumerate(fechas):
            fila, columna = divmod(posicion, 7)
            fuera_del_mes = fecha.month != self._mes
            if fecha == hoy:
                sufijo_del_marco, sufijo_de_la_etiqueta = "DiaHoy", "DiaHoy"
            elif fuera_del_mes:
                sufijo_del_marco, sufijo_de_la_etiqueta = "DiaFuera", "DiaFuera"
            else:
                sufijo_del_marco, sufijo_de_la_etiqueta = "Dia", "Dia"
            celda = ttk.Frame(self._cuadricula, style=f"{sufijo_del_marco}.TFrame", padding=2)
            celda.grid(row=fila + 1, column=columna, sticky="nsew")
            celda.pack_propagate(False)
            cabecera_del_dia = ttk.Frame(celda, style="DiaCabeceraFuera.TFrame" if fuera_del_mes else "DiaCabecera.TFrame")
            cabecera_del_dia.pack(fill="x")
            ttk.Label(cabecera_del_dia, text=str(fecha.day), style=f"{sufijo_de_la_etiqueta}.TLabel").pack(side="left", padx=3)
            self._crear_boton_de_nueva_tarea(cabecera_del_dia, fecha, fuera_del_mes)
            tareas = self._tareas_por_fecha.get(fecha.isoformat(), [])
            for tarea in tareas[:TAREAS_VISIBLES_POR_DIA]:
                titulo = tarea["titulo"] if len(tarea["titulo"]) <= 16 else tarea["titulo"][:15] + "…"
                etiqueta = ttk.Label(celda, text=titulo, style=self._estilo_de_la_tarea(tarea), cursor="hand2")
                etiqueta.pack(fill="x", padx=2, pady=1)
                etiqueta.bind("<Button-1>", lambda evento, tarea_elegida=tarea: self.ventana_principal.editar_tarea(tarea_elegida))
            sobrantes = len(tareas) - TAREAS_VISIBLES_POR_DIA
            if sobrantes > 0:
                estilo_mas = "DiaMasFuera.TLabel" if fuera_del_mes else "DiaMas.TLabel"
                ttk.Label(celda, text=f"+{sobrantes} más", style=estilo_mas).pack(anchor="w", padx=3)
