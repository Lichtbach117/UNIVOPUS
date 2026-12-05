"""Pantalla de administrar estado: tres columnas de tareas, como el tablero de la versión web (función c)."""
from tkinter import messagebox, ttk

from gui import estilos
from gui.constantes import ESTADOS_DISPONIBLES, NOMBRE_DE_CADA_ESTADO, TITULO_DE_COLUMNA_POR_ESTADO
from gui.vistas.vista_base import VistaBase


class VistaEstadoTareas(VistaBase):
    """Muestra las tareas agrupadas por estado y permite moverlas, editarlas o eliminarlas."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye el filtro por materia, las tres columnas, el detalle y los botones.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self.crear_titulo("Administrar estado")
        self._materias_disponibles = []
        self._tareas_por_identificador = {}

        fila_del_filtro = ttk.Frame(self)
        fila_del_filtro.pack(fill="x", pady=(0, 8))
        ttk.Label(fila_del_filtro, text="Materia:").pack(side="left")
        self._selector_del_filtro = ttk.Combobox(fila_del_filtro, state="readonly", width=32)
        self._selector_del_filtro.pack(side="left", padx=8)
        self._selector_del_filtro.bind("<<ComboboxSelected>>", lambda evento: self.actualizar())

        zona_de_columnas = ttk.Frame(self)
        zona_de_columnas.pack(fill="both", expand=True)
        zona_de_columnas.rowconfigure(0, weight=1)
        self._marcos_de_columnas = {}
        self._tablas_por_estado = {}
        for posicion_de_columna, (clave_del_estado, _nombre_visible) in enumerate(ESTADOS_DISPONIBLES):
            zona_de_columnas.columnconfigure(posicion_de_columna, weight=1, uniform="columnas")
            marco_de_columna = ttk.LabelFrame(
                zona_de_columnas, text=TITULO_DE_COLUMNA_POR_ESTADO[clave_del_estado], padding=6
            )
            marco_de_columna.grid(row=0, column=posicion_de_columna, sticky="nsew", padx=4)
            tabla_de_columna = ttk.Treeview(
                marco_de_columna, columns=("titulo", "plazo"), show="headings", height=12, selectmode="browse"
            )
            tabla_de_columna.heading("titulo", text="Tarea")
            tabla_de_columna.heading("plazo", text="Plazo")
            tabla_de_columna.column("titulo", width=110, stretch=True)
            tabla_de_columna.column("plazo", width=115, stretch=False)
            tabla_de_columna.pack(fill="both", expand=True)
            tabla_de_columna.bind(
                "<<TreeviewSelect>>",
                lambda evento, estado_de_la_columna=clave_del_estado: self._al_seleccionar(estado_de_la_columna),
            )
            self._marcos_de_columnas[clave_del_estado] = marco_de_columna
            self._tablas_por_estado[clave_del_estado] = tabla_de_columna

        marco_del_detalle = ttk.LabelFrame(self, text="Detalle de la tarea seleccionada", padding=8)
        marco_del_detalle.pack(fill="x", pady=8)
        self._etiqueta_del_detalle = ttk.Label(marco_del_detalle, text="Seleccione una tarea.", justify="left")
        self._etiqueta_del_detalle.pack(anchor="w")

        fila_de_botones = ttk.Frame(self)
        fila_de_botones.pack(fill="x")
        for clave_del_estado, nombre_visible in ESTADOS_DISPONIBLES:
            ttk.Button(
                fila_de_botones,
                text=f"Mover a {nombre_visible}",
                command=lambda estado_destino=clave_del_estado: self._mover_a(estado_destino),
            ).pack(side="left", padx=(0, 6))
        ttk.Button(fila_de_botones, text="Eliminar", style="Peligro.TButton", command=self._eliminar).pack(side="right")
        ttk.Button(fila_de_botones, text="Editar", command=self._editar).pack(side="right", padx=6)

    def actualizar(self) -> None:
        """Pide materias y tareas al servidor (aplicando el filtro) y redibuja las tres columnas."""
        materias_exitoso, materias = self.llamar_api(self.cliente_api.listar_materias)
        if not materias_exitoso:
            return
        self._materias_disponibles = materias
        nombres_de_materias = [materia["nombre"] for materia in materias]
        materia_filtrada = self._selector_del_filtro.get()
        self._selector_del_filtro["values"] = ["Todas"] + nombres_de_materias
        self._selector_del_filtro.set(materia_filtrada if materia_filtrada in nombres_de_materias else "Todas")

        identificador_del_filtro = None
        for materia in materias:
            if materia["nombre"] == self._selector_del_filtro.get():
                identificador_del_filtro = materia["id"]
        tareas_exitoso, tareas = self.llamar_api(self.cliente_api.listar_tareas, identificador_del_filtro)
        if not tareas_exitoso:
            return

        self._tareas_por_identificador = {tarea["id"]: tarea for tarea in tareas}
        for clave_del_estado, tabla_de_columna in self._tablas_por_estado.items():
            tabla_de_columna.delete(*tabla_de_columna.get_children())
            tareas_de_la_columna = [tarea for tarea in tareas if tarea["estado"] == clave_del_estado]
            for posicion, tarea in enumerate(tareas_de_la_columna):
                etiquetas = [estilos.etiqueta_de_fila(posicion)]
                if tarea["vencida"] and tarea["estado"] != "completada":
                    etiquetas.append("vencida")
                tabla_de_columna.insert(
                    "", "end", iid=str(tarea["id"]), tags=etiquetas, values=(tarea["titulo"], tarea["plazo"])
                )
            estilos.recolorear_widgets_clasicos(tabla_de_columna)
            self._marcos_de_columnas[clave_del_estado].config(
                text=f"{TITULO_DE_COLUMNA_POR_ESTADO[clave_del_estado]} ({len(tareas_de_la_columna)})"
            )
        self._etiqueta_del_detalle.config(text="Seleccione una tarea.")

    def _al_seleccionar(self, estado_de_la_columna: str) -> None:
        """Mantiene una sola tarea seleccionada entre las tres columnas y muestra su detalle.

        Args:
            estado_de_la_columna (str): estado de la columna donde el usuario hizo clic.
        """
        tabla_con_clic = self._tablas_por_estado[estado_de_la_columna]
        if not tabla_con_clic.selection():
            return
        for estado, otra_tabla in self._tablas_por_estado.items():
            if estado != estado_de_la_columna:
                otra_tabla.selection_remove(*otra_tabla.selection())
        self._mostrar_detalle(self._tareas_por_identificador[int(tabla_con_clic.selection()[0])])

    def _mostrar_detalle(self, tarea: dict) -> None:
        """Escribe en el cuadro de detalle los datos de la tarea seleccionada.

        Args:
            tarea (dict): la tarea tal como la entrega la API.
        """
        nombre_de_la_materia = "(materia no encontrada)"
        for materia in self._materias_disponibles:
            if materia["id"] == tarea["materia_id"]:
                nombre_de_la_materia = materia["nombre"]
        self._etiqueta_del_detalle.config(text=(
            f"{tarea['titulo']}\n"
            f"Materia: {nombre_de_la_materia} · Fecha límite: {tarea['fecha_limite']} · "
            f"Dificultad: {tarea['dificultad']} · Estado: {NOMBRE_DE_CADA_ESTADO[tarea['estado']]}\n"
            f"{tarea['descripcion'] or 'Sin descripción.'}"
        ))

    def _tarea_seleccionada(self) -> dict | None:
        """Busca la tarea seleccionada en cualquiera de las tres columnas.

        Returns:
            dict | None: la tarea, o None (con un aviso en la barra de estado) si no hay selección.
        """
        for tabla_de_columna in self._tablas_por_estado.values():
            if tabla_de_columna.selection():
                return self._tareas_por_identificador[int(tabla_de_columna.selection()[0])]
        self.ventana_principal.avisar("Seleccione una tarea de alguna columna.")
        return None

    def _mover_a(self, estado_destino: str) -> None:
        """Mueve la tarea seleccionada al estado indicado.

        Args:
            estado_destino (str): pendiente, en_progreso o completada.
        """
        tarea = self._tarea_seleccionada()
        if tarea is None:
            return
        cambio_exitoso, _resultado = self.llamar_api(
            self.cliente_api.cambiar_estado_de_tarea, tarea["id"], estado_destino
        )
        if cambio_exitoso:
            self.actualizar()

    def _editar(self) -> None:
        """Abre la pantalla de registrar tarea con los datos de la tarea seleccionada."""
        tarea = self._tarea_seleccionada()
        if tarea is not None:
            self.ventana_principal.editar_tarea(tarea)

    def _eliminar(self) -> None:
        """Elimina la tarea seleccionada, después de pedir confirmación."""
        tarea = self._tarea_seleccionada()
        if tarea is None:
            return
        if not messagebox.askyesno("Eliminar tarea", f"¿Eliminar «{tarea['titulo']}»?"):
            return
        eliminacion_exitosa, _resultado = self.llamar_api(self.cliente_api.eliminar_tarea, tarea["id"])
        if eliminacion_exitosa:
            self.actualizar()
