"""Pantalla para registrar una tarea nueva o editar una existente (función b)."""
import tkinter
from datetime import date
from tkinter import ttk

from gui.constantes import DIFICULTADES_DISPONIBLES, ESTADOS_DISPONIBLES, NOMBRE_DE_CADA_ESTADO
from gui.vistas.vista_base import VistaBase


class VistaRegistrarTarea(VistaBase):
    """Formulario de tarea: el mismo sirve para registrar y para editar, como en la versión web."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye el formulario con sus campos y botones.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self._etiqueta_del_titulo = self.crear_titulo("Registrar tarea")
        self._materias_disponibles = []
        self._identificador_en_edicion = None

        self._etiqueta_sin_materias = ttk.Label(self, text="Primero debe crear una materia (pantalla d).")
        self._marco_del_formulario = ttk.Frame(self)
        self._marco_del_formulario.pack(fill="x")
        formulario = self._marco_del_formulario
        formulario.columnconfigure(1, weight=1)

        ttk.Label(formulario, text="Materia").grid(row=0, column=0, sticky="w", pady=4)
        self._selector_de_materia = ttk.Combobox(formulario, state="readonly", width=40)
        self._selector_de_materia.grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(formulario, text="Título").grid(row=1, column=0, sticky="w", pady=4)
        self._entrada_del_titulo = ttk.Entry(formulario, width=60)
        self._entrada_del_titulo.grid(row=1, column=1, sticky="w", padx=8)

        ttk.Label(formulario, text="Descripción").grid(row=2, column=0, sticky="nw", pady=4)
        self._entrada_de_la_descripcion = tkinter.Text(formulario, width=60, height=4)
        self._entrada_de_la_descripcion.grid(row=2, column=1, sticky="w", padx=8)

        ttk.Label(formulario, text="Fecha límite (AAAA-MM-DD)").grid(row=3, column=0, sticky="w", pady=4)
        self._entrada_de_la_fecha = ttk.Entry(formulario, width=14)
        self._entrada_de_la_fecha.grid(row=3, column=1, sticky="w", padx=8)

        ttk.Label(formulario, text="Estado").grid(row=4, column=0, sticky="w", pady=4)
        self._selector_de_estado = ttk.Combobox(
            formulario, state="readonly", width=16,
            values=[nombre_visible for _clave, nombre_visible in ESTADOS_DISPONIBLES],
        )
        self._selector_de_estado.grid(row=4, column=1, sticky="w", padx=8)

        ttk.Label(formulario, text="Dificultad").grid(row=5, column=0, sticky="w", pady=4)
        self._selector_de_dificultad = ttk.Combobox(
            formulario, state="readonly", width=16, values=DIFICULTADES_DISPONIBLES
        )
        self._selector_de_dificultad.grid(row=5, column=1, sticky="w", padx=8)

        fila_de_botones = ttk.Frame(self)
        fila_de_botones.pack(fill="x", pady=16)
        self._boton_guardar = ttk.Button(fila_de_botones, text="Guardar tarea", style="Primario.TButton", command=self._guardar)
        self._boton_guardar.pack(side="left")
        ttk.Button(fila_de_botones, text="Limpiar formulario", command=self._limpiar_formulario).pack(
            side="left", padx=8
        )
        self._limpiar_formulario()

    def actualizar(self) -> None:
        """Pide las materias al servidor para llenar el selector, conservando lo ya escrito."""
        consulta_exitosa, materias = self.llamar_api(self.cliente_api.listar_materias)
        if not consulta_exitosa:
            return
        self._materias_disponibles = materias
        nombres_de_materias = [materia["nombre"] for materia in materias]
        materia_elegida = self._selector_de_materia.get()
        self._selector_de_materia["values"] = nombres_de_materias
        if materia_elegida not in nombres_de_materias:
            self._selector_de_materia.set("")
        if nombres_de_materias:
            self._etiqueta_sin_materias.pack_forget()
        else:
            self._etiqueta_sin_materias.pack(anchor="w", pady=(0, 8), before=self._marco_del_formulario)

    def preparar_edicion(self, tarea: dict) -> None:
        """Llena el formulario con los datos de una tarea para modificarla.

        Args:
            tarea (dict): la tarea tal como la entrega la API.
        """
        self._identificador_en_edicion = tarea["id"]
        self._etiqueta_del_titulo.config(text="Editar tarea")
        self._boton_guardar.config(text="Guardar cambios")
        self._selector_de_materia.set(self._nombre_de_materia(tarea["materia_id"]))
        self._entrada_del_titulo.delete(0, "end")
        self._entrada_del_titulo.insert(0, tarea["titulo"])
        self._entrada_de_la_descripcion.delete("1.0", "end")
        self._entrada_de_la_descripcion.insert("1.0", tarea["descripcion"])
        self._entrada_de_la_fecha.delete(0, "end")
        self._entrada_de_la_fecha.insert(0, tarea["fecha_limite"])
        self._selector_de_estado.set(NOMBRE_DE_CADA_ESTADO[tarea["estado"]])
        self._selector_de_dificultad.set(tarea["dificultad"])

    def preparar_nueva(self, fecha_limite: str) -> None:
        """Deja el formulario vacío para una tarea nueva, con la fecha límite ya escrita.

        Se usa desde el botón «+» de cada día del calendario.

        Args:
            fecha_limite (str): fecha en formato AAAA-MM-DD.
        """
        self._limpiar_formulario()
        self._entrada_de_la_fecha.delete(0, "end")
        self._entrada_de_la_fecha.insert(0, fecha_limite)
        self._entrada_del_titulo.focus_set()

    def _nombre_de_materia(self, materia_id: int) -> str:
        """Busca el nombre de una materia a partir de su id.

        Args:
            materia_id (int): id de la materia.

        Returns:
            str: el nombre, o un texto vacío si la materia no está en la lista cargada.
        """
        for materia in self._materias_disponibles:
            if materia["id"] == materia_id:
                return materia["nombre"]
        return ""

    def _identificador_de_materia(self, nombre_de_la_materia: str) -> int | None:
        """Busca el id de una materia a partir del nombre mostrado en el selector.

        Args:
            nombre_de_la_materia (str): nombre elegido en el selector.

        Returns:
            int | None: el id, o None si no hay ninguna materia elegida.
        """
        for materia in self._materias_disponibles:
            if materia["nombre"] == nombre_de_la_materia:
                return materia["id"]
        return None

    def _limpiar_formulario(self) -> None:
        """Deja el formulario vacío, con valores por defecto, y sale del modo edición."""
        self._identificador_en_edicion = None
        self._etiqueta_del_titulo.config(text="Registrar tarea")
        self._boton_guardar.config(text="Guardar tarea")
        self._selector_de_materia.set("")
        self._entrada_del_titulo.delete(0, "end")
        self._entrada_de_la_descripcion.delete("1.0", "end")
        self._entrada_de_la_fecha.delete(0, "end")
        self._entrada_de_la_fecha.insert(0, date.today().isoformat())
        self._selector_de_estado.set(NOMBRE_DE_CADA_ESTADO["pendiente"])
        self._selector_de_dificultad.set("media")

    def _guardar(self) -> None:
        """Envía el formulario al servidor (crea o modifica según el modo) y va al tablero.

        Las validaciones (materia, título, fecha) las hace el servidor; si algo falla, el
        mensaje aparece en la barra de estado y el formulario conserva lo escrito.
        """
        clave_por_nombre_de_estado = {nombre: clave for clave, nombre in ESTADOS_DISPONIBLES}
        campos_de_la_tarea = {
            "materia_id": self._identificador_de_materia(self._selector_de_materia.get()),
            "titulo": self._entrada_del_titulo.get(),
            "descripcion": self._entrada_de_la_descripcion.get("1.0", "end-1c"),
            "fecha_limite": self._entrada_de_la_fecha.get(),
            "estado": clave_por_nombre_de_estado.get(self._selector_de_estado.get(), "pendiente"),
            "dificultad": self._selector_de_dificultad.get(),
        }
        if self._identificador_en_edicion is None:
            guardado_exitoso, _resultado = self.llamar_api(self.cliente_api.crear_tarea, **campos_de_la_tarea)
        else:
            guardado_exitoso, _resultado = self.llamar_api(
                self.cliente_api.editar_tarea, self._identificador_en_edicion, **campos_de_la_tarea
            )
        if guardado_exitoso:
            self._limpiar_formulario()
            self.ventana_principal.mostrar("estado_tareas")
