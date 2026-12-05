"""Pantalla de inicio: contadores, estado del monitor y tareas próximas (función a)."""
from tkinter import ttk

from gui import estilos
from gui.vistas.vista_base import VistaBase


class VistaInicio(VistaBase):
    """Muestra el resumen de tareas y el estado del hilo monitor, igual que el inicio web."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye los contadores, el cuadro del monitor y la tabla de próximas tareas.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self.crear_titulo("Inicio")

        fila_de_contadores = ttk.Frame(self)
        fila_de_contadores.pack(fill="x", pady=(0, 12))
        self._etiquetas_de_contadores = {}
        for posicion, (clave_del_contador, titulo_del_contador, estilo_de_la_cifra) in enumerate((
            ("pendientes", "Pendientes", "ContadorPendientes.TLabel"),
            ("en_progreso", "En progreso", "ContadorProgreso.TLabel"),
            ("vencidas", "Vencidas", "ContadorVencidas.TLabel"),
            ("completadas", "Completadas", "ContadorCompletadas.TLabel"),
        )):
            fila_de_contadores.columnconfigure(posicion, weight=1, uniform="contadores")
            marco_del_contador = ttk.Frame(fila_de_contadores, style="Tarjeta.TFrame", padding=(16, 12))
            marco_del_contador.grid(row=0, column=posicion, sticky="ew", padx=(0 if posicion == 0 else 8, 0))
            ttk.Label(marco_del_contador, text=titulo_del_contador, style="Tarjeta.Apagado.TLabel").pack(anchor="w")
            etiqueta_del_numero = ttk.Label(marco_del_contador, text="0", style=estilo_de_la_cifra)
            etiqueta_del_numero.pack(anchor="w")
            self._etiquetas_de_contadores[clave_del_contador] = etiqueta_del_numero

        marco_del_monitor = ttk.LabelFrame(self, text="Monitor de alertas en segundo plano", padding=10)
        marco_del_monitor.pack(fill="x", pady=(0, 12))
        self._etiqueta_del_monitor = ttk.Label(marco_del_monitor, text="—")
        self._etiqueta_del_monitor.pack(side="left")
        ttk.Button(marco_del_monitor, text="Revisar ahora", command=self._revisar_ahora).pack(side="right")

        ttk.Label(self, text="Tareas que más cerca están de vencer", style="Subtitulo.TLabel").pack(
            anchor="w", pady=(0, 6)
        )
        self._tabla_de_proximas = ttk.Treeview(
            self, columns=("tarea", "materia", "fecha_limite", "plazo"), show="headings", height=9
        )
        for nombre_de_columna, titulo_de_columna, ancho_de_columna in (
            ("tarea", "Tarea", 290),
            ("materia", "Materia", 190),
            ("fecha_limite", "Fecha límite", 100),
            ("plazo", "Plazo", 150),
        ):
            self._tabla_de_proximas.heading(nombre_de_columna, text=titulo_de_columna)
            self._tabla_de_proximas.column(nombre_de_columna, width=ancho_de_columna)
        self._tabla_de_proximas.pack(fill="both", expand=True)

    def actualizar(self) -> None:
        """Pide resumen, materias y estado del monitor al servidor y redibuja la pantalla."""
        resumen_exitoso, resumen = self.llamar_api(self.cliente_api.obtener_resumen)
        materias_exitoso, materias = self.llamar_api(self.cliente_api.listar_materias)
        monitor_exitoso, estado_del_monitor = self.llamar_api(self.cliente_api.obtener_alertas)
        if not (resumen_exitoso and materias_exitoso and monitor_exitoso):
            return

        nombre_por_identificador = {materia["id"]: materia["nombre"] for materia in materias}
        for clave_del_contador, etiqueta_del_numero in self._etiquetas_de_contadores.items():
            etiqueta_del_numero.config(text=str(resumen[clave_del_contador]))
        self._mostrar_estado_del_monitor(estado_del_monitor)

        self._tabla_de_proximas.delete(*self._tabla_de_proximas.get_children())
        for posicion, tarea in enumerate(resumen["proximas"]):
            nombre_de_la_materia = nombre_por_identificador.get(tarea["materia_id"], "(materia no encontrada)")
            etiquetas = [estilos.etiqueta_de_fila(posicion)]
            if tarea["vencida"]:
                etiquetas.append("vencida")
            self._tabla_de_proximas.insert(
                "", "end", tags=etiquetas,
                values=(tarea["titulo"], nombre_de_la_materia, tarea["fecha_limite"], tarea["plazo"]),
            )
        estilos.recolorear_widgets_clasicos(self._tabla_de_proximas)

    def _mostrar_estado_del_monitor(self, estado_del_monitor: dict) -> None:
        """Escribe en el cuadro del monitor su estado, ciclos y última revisión.

        Args:
            estado_del_monitor (dict): estado devuelto por /api/alertas o /api/monitor/actualizar.
        """
        hilo_activo = "activo" if estado_del_monitor.get("activo") else "detenido"
        self._etiqueta_del_monitor.config(text=(
            f"Hilo {hilo_activo} · revisa cada {estado_del_monitor.get('intervalo_segundos')} s · "
            f"ciclos: {estado_del_monitor.get('ciclos_ejecutados')} · última revisión: "
            f"{estado_del_monitor.get('ultima_revision') or '—'}\n"
            f"Vencidas: {estado_del_monitor.get('total_vencidas')} · "
            f"próximas: {estado_del_monitor.get('total_proximas')}"
        ))

    def _revisar_ahora(self) -> None:
        """Pide al servidor un ciclo inmediato de revisión y muestra el resultado."""
        revision_exitosa, estado_del_monitor = self.llamar_api(self.cliente_api.revisar_monitor)
        if revision_exitosa:
            self._mostrar_estado_del_monitor(estado_del_monitor)
