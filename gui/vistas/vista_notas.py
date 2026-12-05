"""Pantalla de notas (apuntes de texto) con filtro por materia (función f)."""
import tkinter
from tkinter import messagebox, ttk

from gui import estilos
from gui.vistas.vista_base import VistaBase

SIN_MATERIA = "Sin materia"
TODAS_LAS_MATERIAS = "Todas las materias"


class VistaNotas(VistaBase):
    """Permite ver, crear, editar y eliminar apuntes, igual que la sección Notas de la versión web."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye la lista de apuntes (izquierda) y el editor (derecha).

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self.crear_titulo("Notas")
        self._materias = []
        self._notas_por_identificador = {}
        self._identificador_en_edicion = None

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        lista = ttk.Frame(cuerpo, style="Tarjeta.TFrame", padding=10)
        lista.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ttk.Label(lista, text="Mis apuntes", style="TarjetaTitulo.TLabel").pack(anchor="w")
        self._selector_del_filtro = ttk.Combobox(lista, state="readonly", width=32)
        self._selector_del_filtro.pack(fill="x", pady=(6, 8))
        self._selector_del_filtro.bind("<<ComboboxSelected>>", lambda evento: self.actualizar())
        self._tabla = ttk.Treeview(
            lista, columns=("titulo", "materia", "fecha"), show="headings", height=14, selectmode="browse"
        )
        for columna, titulo, ancho in (("titulo", "Título", 170), ("materia", "Materia", 120), ("fecha", "Actualizada", 100)):
            self._tabla.heading(columna, text=titulo)
            self._tabla.column(columna, width=ancho)
        self._tabla.pack(fill="both", expand=True)
        self._tabla.bind("<<TreeviewSelect>>", lambda evento: self._cargar_seleccionada())

        editor = ttk.Frame(cuerpo, style="Tarjeta.TFrame", padding=12)
        editor.grid(row=0, column=1, sticky="nsew")
        editor.columnconfigure(0, weight=1)
        editor.rowconfigure(5, weight=1)
        self._titulo_del_editor = ttk.Label(editor, text="Nueva nota", style="TarjetaTitulo.TLabel")
        self._titulo_del_editor.grid(row=0, column=0, sticky="w")
        ttk.Label(editor, text="Título", style="Tarjeta.Apagado.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self._entrada_del_titulo = ttk.Entry(editor)
        self._entrada_del_titulo.grid(row=2, column=0, sticky="ew")
        ttk.Label(editor, text="Materia", style="Tarjeta.Apagado.TLabel").grid(row=3, column=0, sticky="w", pady=(8, 0))
        self._selector_de_materia = ttk.Combobox(editor, state="readonly")
        self._selector_de_materia.grid(row=4, column=0, sticky="ew")
        marco_del_texto = ttk.Frame(editor, style="Plano.TFrame")
        marco_del_texto.grid(row=5, column=0, sticky="nsew", pady=(10, 0))
        marco_del_texto.columnconfigure(0, weight=1)
        marco_del_texto.rowconfigure(0, weight=1)
        self._entrada_del_contenido = tkinter.Text(marco_del_texto, height=12, wrap="word", undo=True)
        self._entrada_del_contenido.grid(row=0, column=0, sticky="nsew")
        barra_de_desplazamiento = ttk.Scrollbar(marco_del_texto, command=self._entrada_del_contenido.yview)
        barra_de_desplazamiento.grid(row=0, column=1, sticky="ns")
        self._entrada_del_contenido.config(yscrollcommand=barra_de_desplazamiento.set)

        botones = ttk.Frame(editor, style="Plano.TFrame")
        botones.grid(row=6, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(botones, text="Eliminar", style="Peligro.TButton", command=self._eliminar).pack(side="left")
        self._boton_guardar = ttk.Button(botones, text="Guardar nota", style="Primario.TButton", command=self._guardar)
        self._boton_guardar.pack(side="right")
        ttk.Button(botones, text="Nueva", command=self._limpiar_formulario).pack(side="right", padx=(0, 8))

    # ------------------------------------------------------------------ datos
    def actualizar(self) -> None:
        """Pide materias y apuntes al servidor y redibuja la lista (respetando el filtro elegido)."""
        materias_exitoso, materias = self.llamar_api(self.cliente_api.listar_materias)
        if not materias_exitoso:
            return
        self._materias = materias
        nombres = [materia["nombre"] for materia in materias]
        posicion_del_filtro = self._selector_del_filtro.current()
        self._selector_del_filtro.config(values=[TODAS_LAS_MATERIAS] + nombres)
        self._selector_del_filtro.current(posicion_del_filtro if 0 <= posicion_del_filtro <= len(nombres) else 0)
        posicion_de_la_materia = self._selector_de_materia.current()
        self._selector_de_materia.config(values=[SIN_MATERIA] + nombres)
        self._selector_de_materia.current(posicion_de_la_materia if 0 <= posicion_de_la_materia <= len(nombres) else 0)

        posicion = self._selector_del_filtro.current()
        identificador_del_filtro = None if posicion <= 0 else materias[posicion - 1]["id"]
        notas_exitoso, notas = self.llamar_api(self.cliente_api.listar_notas, identificador_del_filtro)
        if not notas_exitoso:
            return
        nombre_por_identificador = {materia["id"]: materia["nombre"] for materia in materias}
        self._notas_por_identificador = {nota["id"]: nota for nota in notas}
        self._tabla.delete(*self._tabla.get_children())
        for indice, nota in enumerate(notas):
            self._tabla.insert(
                "", "end", iid=str(nota["id"]), tags=(estilos.etiqueta_de_fila(indice),),
                values=(
                    nota["titulo"],
                    nombre_por_identificador.get(nota["materia_id"], SIN_MATERIA),
                    (nota.get("fecha_actualizacion") or "—")[:10],
                ),
            )
        estilos.recolorear_widgets_clasicos(self._tabla)
        if self._identificador_en_edicion not in self._notas_por_identificador:
            self._limpiar_formulario()

    def _identificador_de_la_materia_elegida(self) -> int | None:
        """Entrega el id de la materia elegida en el editor (None si es «Sin materia»)."""
        posicion = self._selector_de_materia.current()
        return None if posicion <= 0 else self._materias[posicion - 1]["id"]

    def _cargar_seleccionada(self) -> None:
        """Pasa el apunte elegido en la lista al editor."""
        seleccion = self._tabla.selection()
        if not seleccion:
            return
        nota = self._notas_por_identificador[int(seleccion[0])]
        self._identificador_en_edicion = nota["id"]
        self._titulo_del_editor.config(text=f"Editar nota #{nota['id']}")
        self._entrada_del_titulo.delete(0, "end")
        self._entrada_del_titulo.insert(0, nota["titulo"])
        posicion = 0
        for indice, materia in enumerate(self._materias, start=1):
            if materia["id"] == nota["materia_id"]:
                posicion = indice
        self._selector_de_materia.current(posicion)
        self._entrada_del_contenido.delete("1.0", "end")
        self._entrada_del_contenido.insert("1.0", nota["contenido"])

    def _limpiar_formulario(self) -> None:
        """Deja el editor vacío para escribir una nota nueva."""
        self._identificador_en_edicion = None
        self._titulo_del_editor.config(text="Nueva nota")
        self._entrada_del_titulo.delete(0, "end")
        self._entrada_del_contenido.delete("1.0", "end")
        if self._selector_de_materia.cget("values"):
            self._selector_de_materia.current(0)
        self._tabla.selection_remove(*self._tabla.selection())

    def _guardar(self) -> None:
        """Crea o modifica el apunte según el modo del editor."""
        campos = {
            "titulo": self._entrada_del_titulo.get(),
            "contenido": self._entrada_del_contenido.get("1.0", "end-1c"),
            "materia_id": self._identificador_de_la_materia_elegida(),
        }
        if self._identificador_en_edicion is None:
            guardado_exitoso, _resultado = self.llamar_api(self.cliente_api.crear_nota, **campos)
        else:
            guardado_exitoso, _resultado = self.llamar_api(
                self.cliente_api.editar_nota, self._identificador_en_edicion, **campos
            )
        if guardado_exitoso:
            self._limpiar_formulario()
            self.actualizar()
            self.ventana_principal.avisar("Nota guardada.")

    def _eliminar(self) -> None:
        """Elimina el apunte que se está editando, después de pedir confirmación."""
        if self._identificador_en_edicion is None:
            self.ventana_principal.avisar("Seleccione una nota de la lista para eliminarla.")
            return
        titulo = self._notas_por_identificador[self._identificador_en_edicion]["titulo"]
        if not messagebox.askyesno("Eliminar nota", f"Se eliminará «{titulo}». ¿Continuar?"):
            return
        eliminacion_exitosa, _resultado = self.llamar_api(self.cliente_api.eliminar_nota, self._identificador_en_edicion)
        if eliminacion_exitosa:
            self._limpiar_formulario()
            self.actualizar()
