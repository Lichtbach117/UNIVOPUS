"""Pantalla de inicio: contadores, estado del monitor y tareas próximas (función a)."""
from tkinter import ttk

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
        for clave_del_contador, titulo_del_contador in (
            ("pendientes", "Pendientes"),
            ("en_progreso", "En progreso"),
            ("vencidas", "Vencidas"),
            ("completadas", "Completadas"),
        ):
            marco_del_contador = ttk.LabelFrame(fila_de_contadores, text=titulo_del_contador, padding=12)
            marco_del_contador.pack(side="left", expand=True, fill="x", padx=4)
            etiqueta_del_numero = ttk.Label(marco_del_contador, text="0", font=("TkDefaultFont", 24, "bold"))
            etiqueta_del_numero.pack()
            self._etiquetas_de_contadores[clave_del_contador] = etiqueta_del_numero

        marco_del_monitor = ttk.LabelFrame(self, text="Monitor de alertas en segundo plano", padding=10)
        marco_del_monitor.pack(fill="x", pady=(0, 12))
        self._etiqueta_del_monitor = ttk.Label(marco_del_monitor, text="—")
        self._etiqueta_del_monitor.pack(side="left")
        ttk.Button(marco_del_monitor, text="Revisar ahora", command=self._revisar_ahora).pack(side="right")

        ttk.Label(
            self, text="Tareas que más cerca están de vencer", font=("TkDefaultFont", 12, "bold")
        ).pack(anchor="w", pady=(0, 6))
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
        for tarea in resumen["proximas"]:
            nombre_de_la_materia = nombre_por_identificador.get(tarea["materia_id"], "(materia no encontrada)")
            self._tabla_de_proximas.insert(
                "", "end",
                values=(tarea["titulo"], nombre_de_la_materia, tarea["fecha_limite"], tarea["plazo"]),
            )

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
