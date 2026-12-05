"""Pantalla de información de materias: lista, formulario y edición (función d)."""
from tkinter import messagebox, ttk

from gui import estilos
from gui.vistas.vista_base import VistaBase

CAMPOS_DEL_FORMULARIO = (
    ("nombre", "Nombre"),
    ("creditos", "Créditos"),
    ("info_tecnica", "Información técnica"),
    ("profesor_nombre", "Profesor"),
    ("profesor_correo", "Correo del profesor"),
)


class VistaMaterias(VistaBase):
    """Permite ver las materias, agregar una nueva, editar la seleccionada y eliminarla."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye la tabla de materias y el formulario.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self.crear_titulo("Información de materias")
        self._materias_por_identificador = {}
        self._identificador_en_edicion = None

        self._tabla_de_materias = ttk.Treeview(
            self, columns=("nombre", "creditos", "profesor"), show="headings", height=8, selectmode="browse"
        )
        for nombre_de_columna, titulo_de_columna, ancho_de_columna in (
            ("nombre", "Materia", 320),
            ("creditos", "Créditos", 80),
            ("profesor", "Profesor", 240),
        ):
            self._tabla_de_materias.heading(nombre_de_columna, text=titulo_de_columna)
            self._tabla_de_materias.column(nombre_de_columna, width=ancho_de_columna)
        self._tabla_de_materias.pack(fill="both", expand=True)

        fila_de_acciones = ttk.Frame(self)
        fila_de_acciones.pack(fill="x", pady=6)
        ttk.Button(fila_de_acciones, text="Editar seleccionada", command=self._cargar_para_editar).pack(side="left")
        ttk.Button(fila_de_acciones, text="Eliminar seleccionada", style="Peligro.TButton", command=self._eliminar).pack(side="right")

        self._marco_del_formulario = ttk.LabelFrame(self, text="Nueva materia", padding=10)
        self._marco_del_formulario.pack(fill="x", pady=(8, 0))
        self._entradas_por_campo = {}
        for numero_de_fila, (nombre_del_campo, etiqueta_del_campo) in enumerate(CAMPOS_DEL_FORMULARIO):
            ttk.Label(self._marco_del_formulario, text=etiqueta_del_campo).grid(
                row=numero_de_fila, column=0, sticky="w", pady=2
            )
            entrada = ttk.Entry(self._marco_del_formulario, width=50)
            entrada.grid(row=numero_de_fila, column=1, sticky="ew", padx=8, pady=2)
            self._entradas_por_campo[nombre_del_campo] = entrada
        self._marco_del_formulario.columnconfigure(1, weight=1)

        fila_de_botones = ttk.Frame(self._marco_del_formulario)
        fila_de_botones.grid(row=len(CAMPOS_DEL_FORMULARIO), column=1, sticky="e", pady=6)
        ttk.Button(fila_de_botones, text="Limpiar", command=self._limpiar_formulario).pack(side="left", padx=6)
        self._boton_guardar = ttk.Button(
            fila_de_botones, text="Agregar materia", style="Primario.TButton", command=self._guardar
        )
        self._boton_guardar.pack(side="left")

    def actualizar(self) -> None:
        """Pide las materias al servidor y redibuja la tabla."""
        consulta_exitosa, materias = self.llamar_api(self.cliente_api.listar_materias)
        if not consulta_exitosa:
            return
        self._materias_por_identificador = {materia["id"]: materia for materia in materias}
        self._tabla_de_materias.delete(*self._tabla_de_materias.get_children())
        for posicion, materia in enumerate(materias):
            self._tabla_de_materias.insert(
                "", "end", iid=str(materia["id"]), tags=(estilos.etiqueta_de_fila(posicion),),
                values=(materia["nombre"], materia["creditos"], materia["profesor_nombre"] or "—"),
            )
        estilos.recolorear_widgets_clasicos(self._tabla_de_materias)

    def _materia_seleccionada(self) -> dict | None:
        """Entrega la materia seleccionada en la tabla.

        Returns:
            dict | None: la materia, o None (con un aviso en la barra de estado) si no hay selección.
        """
        seleccion = self._tabla_de_materias.selection()
        if not seleccion:
            self.ventana_principal.avisar("Seleccione una materia de la tabla.")
            return None
        return self._materias_por_identificador[int(seleccion[0])]

    def _limpiar_formulario(self) -> None:
        """Deja el formulario vacío y vuelve al modo «nueva materia»."""
        self._identificador_en_edicion = None
        self._marco_del_formulario.config(text="Nueva materia")
        self._boton_guardar.config(text="Agregar materia")
        for entrada in self._entradas_por_campo.values():
            entrada.delete(0, "end")

    def _cargar_para_editar(self) -> None:
        """Llena el formulario con la materia seleccionada para modificarla."""
        materia = self._materia_seleccionada()
        if materia is None:
            return
        self._limpiar_formulario()
        self._identificador_en_edicion = materia["id"]
        self._marco_del_formulario.config(text=f"Editar materia: {materia['nombre']}")
        self._boton_guardar.config(text="Guardar cambios")
        for nombre_del_campo, entrada in self._entradas_por_campo.items():
            entrada.insert(0, str(materia[nombre_del_campo]))

    def _guardar(self) -> None:
        """Envía el formulario al servidor (crea o modifica según el modo); si sale bien, lo limpia."""
        campos_de_la_materia = {
            nombre_del_campo: entrada.get() for nombre_del_campo, entrada in self._entradas_por_campo.items()
        }
        if self._identificador_en_edicion is None:
            guardado_exitoso, _resultado = self.llamar_api(self.cliente_api.crear_materia, **campos_de_la_materia)
        else:
            guardado_exitoso, _resultado = self.llamar_api(
                self.cliente_api.editar_materia, self._identificador_en_edicion, **campos_de_la_materia
            )
        if guardado_exitoso:
            self._limpiar_formulario()
            self.actualizar()

    def _eliminar(self) -> None:
        """Elimina la materia seleccionada (con sus tareas), después de pedir confirmación."""
        materia = self._materia_seleccionada()
        if materia is None:
            return
        if not messagebox.askyesno(
            "Eliminar materia", f"Se eliminará «{materia['nombre']}» y todas sus tareas. ¿Continuar?"
        ):
            return
        eliminacion_exitosa, _resultado = self.llamar_api(self.cliente_api.eliminar_materia, materia["id"])
        if eliminacion_exitosa:
            self.actualizar()
