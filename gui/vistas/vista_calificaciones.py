"""Pantalla de calificaciones: porcentajes, notas y cálculo del parcial final (función h)."""
import tkinter
from tkinter import messagebox, ttk

from gui import estilos
from gui.vistas.vista_base import VistaBase

# Estado que calcula el servidor -> sufijo de los estilos de estilos.py
SUFIJO_POR_ESTADO = {
    "aprobada": "Aprobada",
    "imposible": "Imposible",
    "necesita": "Necesita",
    "en_curso": "En_curso",
    "sin_notas": "Sin_notas",
}
TEXTO_DEL_ESTADO_EN_LA_LISTA = {
    "aprobada": "Aprobada",
    "imposible": "No alcanza",
    "necesita": "Necesita",
    "en_curso": "En curso",
    "sin_notas": "Sin notas",
}


def texto_de_numero(valor) -> str:
    """Formatea un número sin ceros sobrantes (28.0 → «28», 28.40 → «28.4», None → «—»)."""
    if valor is None:
        return "—"
    return f"{float(valor):.2f}".rstrip("0").rstrip(".")


class VistaCalificaciones(VistaBase):
    """Permite registrar los porcentajes y notas de una materia y ver cuánto necesita en el final.

    El parcial final siempre vale 30 %. El cálculo lo hace el servidor (mismo que la versión web);
    esta pantalla solo envía los datos y dibuja el resultado.
    """

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye la lista de materias, la pestaña de resumen y la de evaluaciones.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self.crear_titulo("Calificaciones")
        ttk.Label(
            self,
            text="Notas de 0 a 50 · el parcial final siempre vale 30 % · desde 29.5 se redondea a 30 y se aprueba.",
            style="Apagado.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        self._identificador_de_materia = None
        self._detalle = None
        self._identificador_en_edicion = None
        self._evaluaciones_por_identificador = {}
        self._base_del_simulador = None
        self._peso_del_final = 0.3
        self._nota_minima = 29.5
        self._nota_objetivo = 30.0

        cuerpo = ttk.Frame(self)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        self._crear_lista_de_materias(cuerpo)
        self._pestanas = ttk.Notebook(cuerpo)
        self._pestanas.grid(row=0, column=1, sticky="nsew")
        pestana_resumen = ttk.Frame(self._pestanas, padding=12)
        pestana_evaluaciones = ttk.Frame(self._pestanas, padding=12)
        self._pestanas.add(pestana_resumen, text="Resumen y parcial final")
        self._pestanas.add(pestana_evaluaciones, text="Evaluaciones")
        self._crear_pestana_de_resumen(pestana_resumen)
        self._crear_pestana_de_evaluaciones(pestana_evaluaciones)

    # ------------------------------------------------------------------ construcción
    def _crear_lista_de_materias(self, cuerpo: ttk.Frame) -> None:
        """Dibuja la tarjeta de la izquierda con una fila por materia y su estado."""
        tarjeta = ttk.Frame(cuerpo, style="Tarjeta.TFrame", padding=10)
        tarjeta.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ttk.Label(tarjeta, text="Materias", style="TarjetaTitulo.TLabel").pack(anchor="w", pady=(0, 6))
        self._tabla_de_materias = ttk.Treeview(
            tarjeta, columns=("materia", "estado"), show="headings", height=14, selectmode="browse"
        )
        self._tabla_de_materias.heading("materia", text="Materia")
        self._tabla_de_materias.heading("estado", text="Estado")
        self._tabla_de_materias.column("materia", width=130)
        self._tabla_de_materias.column("estado", width=82, stretch=False)
        self._tabla_de_materias.pack(fill="y", expand=True)
        self._tabla_de_materias.bind("<<TreeviewSelect>>", lambda evento: self._al_elegir_materia())

    def _crear_pestana_de_resumen(self, pestana: ttk.Frame) -> None:
        """Dibuja el resultado, los datos clave, la barra de porcentajes, los escenarios y el simulador.

        Todo va dentro de una zona con desplazamiento para que nada quede oculto en ventanas pequeñas.
        """
        pestana = self.crear_zona_con_desplazamiento(pestana)
        self._marco_del_resultado = ttk.Frame(pestana, style="ResultadoSin_notas.TFrame", padding=14)
        self._marco_del_resultado.pack(fill="x")
        self._marco_del_resultado.columnconfigure(1, weight=1)
        columna_de_la_cifra = ttk.Frame(self._marco_del_resultado, style="Plano.TFrame")
        columna_de_la_cifra.grid(row=0, column=0, padx=(0, 18), sticky="n")
        self._cifra = ttk.Label(columna_de_la_cifra, text="—", style="CifraSin_notas.TLabel", anchor="center")
        self._cifra.pack()
        self._subtitulo_de_la_cifra = ttk.Label(
            columna_de_la_cifra, text="", style="Tarjeta.Apagado.TLabel", wraplength=170, justify="center"
        )
        self._subtitulo_de_la_cifra.pack()
        columna_del_mensaje = ttk.Frame(self._marco_del_resultado, style="Plano.TFrame")
        columna_del_mensaje.grid(row=0, column=1, sticky="nsew")
        ttk.Label(columna_del_mensaje, text="Parcial final (30 %)", style="TarjetaTitulo.TLabel").pack(anchor="w")
        self._mensaje = ttk.Label(columna_del_mensaje, text="", style="Tarjeta.TLabel", justify="left", wraplength=480)
        self._mensaje.pack(anchor="w", pady=(4, 0))
        self._avisos = ttk.Label(columna_del_mensaje, text="", style="Tarjeta.Apagado.TLabel", justify="left", wraplength=480)
        self._avisos.pack(anchor="w", pady=(4, 0))
        self.ajustar_texto_al_ancho(self._mensaje, self._marco_del_resultado, margen=240)
        self.ajustar_texto_al_ancho(self._avisos, self._marco_del_resultado, margen=240)

        fila_de_datos = ttk.Frame(pestana)
        fila_de_datos.pack(fill="x", pady=8)
        self._datos = {}
        for posicion, (clave, titulo) in enumerate((
            ("acumulado", "Acumulado"),
            ("calificado", "Calificado"),
            ("pendiente", "Por calificar"),
            ("rango", "Rango posible"),
        )):
            fila_de_datos.columnconfigure(posicion, weight=1, uniform="datos")
            tarjeta = ttk.Frame(fila_de_datos, style="Tarjeta.TFrame", padding=(10, 5))
            tarjeta.grid(row=0, column=posicion, sticky="ew", padx=(0 if posicion == 0 else 6, 0))
            valor = ttk.Label(tarjeta, text="—", style="Dato.TLabel")
            valor.pack(anchor="w")
            ttk.Label(tarjeta, text=titulo, style="Tarjeta.Apagado.TLabel").pack(anchor="w")
            self._datos[clave] = valor

        ttk.Label(pestana, text="Distribución de porcentajes", style="Subtitulo.TLabel").pack(anchor="w")
        self._barra = tkinter.Canvas(pestana, height=34)
        self._barra.pack(fill="x", pady=(4, 2))
        self._barra.bind("<Configure>", lambda evento: self._dibujar_barra())
        ttk.Label(
            pestana,
            text="Azul: con nota · Amarillo: sin nota · Gris: sin registrar · Morado: final (fijo)",
            style="Apagado.TLabel",
        ).pack(anchor="w")

        self._marco_de_escenarios = ttk.Frame(pestana)
        ttk.Label(self._marco_de_escenarios, text="¿Y si…? Escenarios para lo que falta", style="Subtitulo.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(10, 4)
        )
        self._marco_de_escenarios.columnconfigure(0, weight=1)
        self._filas_de_escenarios = []

        self._marco_del_simulador = ttk.Frame(self._marco_del_resultado, style="Plano.TFrame")
        self._marco_del_simulador.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        controles = ttk.Frame(self._marco_del_simulador, style="Plano.TFrame")
        controles.pack(anchor="w")
        ttk.Label(controles, text="Simulador:", style="TarjetaTitulo.TLabel").pack(side="left")
        ttk.Label(controles, text="si saco", style="Tarjeta.TLabel").pack(side="left", padx=(10, 4))
        self._nota_simulada = tkinter.StringVar()
        ttk.Entry(controles, textvariable=self._nota_simulada, width=7).pack(side="left")
        ttk.Label(controles, text="en el parcial final", style="Tarjeta.TLabel").pack(side="left", padx=(4, 0))
        self._resultado_del_simulador = ttk.Label(self._marco_del_simulador, text="", style="Tarjeta.Apagado.TLabel")
        self._resultado_del_simulador.pack(anchor="w", pady=(4, 0))
        self._nota_simulada.trace_add("write", lambda *argumentos: self._simular())

    def _crear_pestana_de_evaluaciones(self, pestana: ttk.Frame) -> None:
        """Dibuja la tabla de evaluaciones, sus botones y el formulario para agregar o editar."""
        self._tabla_de_evaluaciones = ttk.Treeview(
            pestana, columns=("nombre", "porcentaje", "nota", "aporta"), show="headings", height=5, selectmode="browse"
        )
        for columna, titulo, ancho in (
            ("nombre", "Evaluación", 180), ("porcentaje", "Porcentaje", 90), ("nota", "Nota (0–50)", 110), ("aporta", "Aporta", 80),
        ):
            self._tabla_de_evaluaciones.heading(columna, text=titulo)
            self._tabla_de_evaluaciones.column(columna, width=ancho, stretch=(columna == "nombre"))
        self._tabla_de_evaluaciones.pack(fill="both", expand=True)
        self._tabla_de_evaluaciones.bind("<Double-1>", lambda evento: self._cargar_para_editar())

        fila_de_acciones = ttk.Frame(pestana)
        fila_de_acciones.pack(fill="x", pady=6)
        ttk.Button(fila_de_acciones, text="Editar seleccionada", command=self._cargar_para_editar).pack(side="left")
        ttk.Button(fila_de_acciones, text="Eliminar seleccionada", style="Peligro.TButton", command=self._eliminar).pack(side="right")

        self._marco_del_formulario = ttk.LabelFrame(pestana, text="Agregar evaluación", padding=10)
        self._marco_del_formulario.pack(fill="x", pady=(6, 0))
        self._entradas = {}
        for columna, (clave, titulo, ancho) in enumerate((
            ("nombre", "Nombre", 20), ("porcentaje", "Porcentaje", 10), ("nota", "Nota (opcional)", 12),
        )):
            ttk.Label(self._marco_del_formulario, text=titulo).grid(row=0, column=columna, sticky="w", padx=(0 if columna == 0 else 10, 0))
            entrada = ttk.Entry(self._marco_del_formulario, width=ancho)
            entrada.grid(row=1, column=columna, sticky="ew", padx=(0 if columna == 0 else 10, 0), pady=(2, 0))
            self._entradas[clave] = entrada
        self._marco_del_formulario.columnconfigure(0, weight=1)
        self._etiqueta_disponible = ttk.Label(self._marco_del_formulario, text="", style="Apagado.TLabel")
        self._etiqueta_disponible.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        botones = ttk.Frame(self._marco_del_formulario)
        botones.grid(row=3, column=0, columnspan=3, sticky="e", pady=(8, 0))
        ttk.Button(botones, text="Limpiar", command=self._limpiar_formulario).pack(side="left", padx=(0, 6))
        self._boton_guardar = ttk.Button(botones, text="Agregar", style="Primario.TButton", command=self._guardar)
        self._boton_guardar.pack(side="left")
        for entrada in self._entradas.values():
            entrada.bind("<Return>", lambda evento: self._guardar())

    # ------------------------------------------------------------------ datos
    def actualizar(self) -> None:
        """Pide el resumen de todas las materias y vuelve a dibujar la lista y la materia elegida."""
        consulta_exitosa, tarjetas = self.llamar_api(self.cliente_api.listar_calificaciones)
        if not consulta_exitosa:
            return
        self._tabla_de_materias.delete(*self._tabla_de_materias.get_children())
        for posicion, tarjeta in enumerate(tarjetas):
            estado = tarjeta["resumen"]["estado"]
            etiquetas = [estilos.etiqueta_de_fila(posicion)]
            if estado == "aprobada":
                etiquetas.append("aprobada")
            elif estado == "imposible":
                etiquetas.append("riesgo")
            self._tabla_de_materias.insert(
                "", "end", iid=str(tarjeta["materia"]["id"]),
                values=(tarjeta["materia"]["nombre"], TEXTO_DEL_ESTADO_EN_LA_LISTA[estado]), tags=etiquetas,
            )
        estilos.recolorear_widgets_clasicos(self._tabla_de_materias)

        identificadores = [tarjeta["materia"]["id"] for tarjeta in tarjetas]
        if not identificadores:
            self._identificador_de_materia = None
            self._detalle = None
            self._mostrar_sin_materias()
            return
        if self._identificador_de_materia not in identificadores:
            self._identificador_de_materia = identificadores[0]
        self._tabla_de_materias.selection_set(str(self._identificador_de_materia))
        self._cargar_detalle()

    def _al_elegir_materia(self) -> None:
        """Cambia la materia mostrada cuando se hace clic en otra fila de la lista."""
        seleccion = self._tabla_de_materias.selection()
        if not seleccion or int(seleccion[0]) == self._identificador_de_materia:
            return
        self._identificador_de_materia = int(seleccion[0])
        self._limpiar_formulario()
        self._cargar_detalle()

    def _cargar_detalle(self) -> None:
        """Pide al servidor las evaluaciones y el cálculo de la materia elegida y los dibuja."""
        consulta_exitosa, detalle = self.llamar_api(
            self.cliente_api.obtener_calificaciones_de_materia, self._identificador_de_materia
        )
        if not consulta_exitosa:
            return
        self._detalle = detalle
        self._evaluaciones_por_identificador = {e["id"]: e for e in detalle["evaluaciones"]}
        self._pintar_resumen(detalle["resumen"])
        self._pintar_evaluaciones(detalle["evaluaciones"], detalle["resumen"])
        self._actualizar_porcentaje_disponible()
        self._dibujar_barra()

    def _mostrar_sin_materias(self) -> None:
        """Deja la pantalla vacía con un mensaje cuando todavía no hay materias."""
        self._cifra.config(text="—", style="CifraSin_notas.TLabel")
        self._subtitulo_de_la_cifra.config(text="")
        self._mensaje.config(text="Primero crea una materia en la pantalla «Materias» para registrar sus notas.")
        self._avisos.config(text="")
        self._tabla_de_evaluaciones.delete(*self._tabla_de_evaluaciones.get_children())
        self._barra.delete("all")
        self._marco_de_escenarios.pack_forget()

    # ------------------------------------------------------------------ dibujo del resumen
    def _pintar_resumen(self, resumen: dict) -> None:
        """Muestra el resultado del cálculo: lo que se necesita en el final, datos clave y escenarios.

        Args:
            resumen (dict): el campo «resumen» que entrega /api/materias/<id>/calificaciones.
        """
        sufijo = SUFIJO_POR_ESTADO[resumen["estado"]]
        self._marco_del_resultado.config(style=f"Resultado{sufijo}.TFrame")
        necesaria = resumen["necesaria_en_final"]
        if resumen["estado"] == "aprobada":
            cifra, subtitulo = "Aprobada", "nota mínima asegurada"
        elif resumen["estado"] == "imposible":
            cifra, subtitulo = "No alcanza", "ni con 50 en el final"
        elif necesaria is not None:
            cifra = texto_de_numero(necesaria)
            subtitulo = "necesitas en el final (de 50)" + ("" if resumen["completo"] else " · estimado")
        else:
            cifra, subtitulo = "?", "faltan notas"
        self._cifra.config(text=cifra, style=f"Cifra{sufijo}.TLabel")
        self._subtitulo_de_la_cifra.config(text=subtitulo)
        self._mensaje.config(text=resumen["mensaje"])
        self._avisos.config(text="\n".join(f"Aviso: {aviso}" for aviso in resumen["avisos"]))

        self._datos["acumulado"].config(
            text=f"{texto_de_numero(resumen['acumulado'])} / {texto_de_numero(resumen['nota_aprobatoria'])}"
        )
        self._datos["calificado"].config(text=f"{texto_de_numero(resumen['porcentaje_calificado'])} %")
        self._datos["pendiente"].config(text=f"{texto_de_numero(resumen['porcentaje_pendiente'])} %")
        self._datos["rango"].config(
            text=f"{texto_de_numero(resumen['minimo_posible'])} – {texto_de_numero(resumen['maximo_posible'])}"
        )

        for widget in self._filas_de_escenarios:
            widget.destroy()
        self._filas_de_escenarios = []
        if resumen["completo"]:
            self._marco_de_escenarios.pack_forget()
        else:
            for posicion, escenario in enumerate(resumen["escenarios"], start=1):
                if escenario["ya_aprobada"]:
                    necesario, estilo = "Ya apruebas (0 basta)", "ChipAprobada.TLabel"
                elif not escenario["alcanzable"]:
                    necesario, estilo = "No alcanza", "ChipImposible.TLabel"
                else:
                    necesario, estilo = f"Necesitas {texto_de_numero(escenario['necesaria_en_final'])} en el final", "ChipNecesita.TLabel"
                izquierda = ttk.Label(self._marco_de_escenarios, text=escenario["etiqueta"])
                derecha = ttk.Label(self._marco_de_escenarios, text=necesario, style=estilo)
                izquierda.grid(row=posicion, column=0, sticky="w", pady=2)
                derecha.grid(row=posicion, column=1, sticky="e", pady=2)
                self._filas_de_escenarios += [izquierda, derecha]
            self._marco_de_escenarios.pack(fill="x")
        self._base_del_simulador = resumen["acumulado_proyectado"]
        self._peso_del_final = resumen["porcentaje_final"] / 100
        self._nota_minima = resumen["nota_minima_redondeada"]
        self._nota_objetivo = resumen["nota_aprobatoria"]
        self._simular()

    def _pintar_evaluaciones(self, evaluaciones: list[dict], resumen: dict) -> None:
        """Llena la tabla de evaluaciones y agrega al final la fila fija del parcial final.

        Args:
            evaluaciones (list[dict]): las evaluaciones de la materia.
            resumen (dict): el resumen calculado por el servidor.
        """
        self._tabla_de_evaluaciones.delete(*self._tabla_de_evaluaciones.get_children())
        for posicion, evaluacion in enumerate(evaluaciones):
            nota = evaluacion["nota"]
            aporta = "—" if nota is None else f"{texto_de_numero(round(nota * evaluacion['porcentaje'] / 100, 2))} pts"
            self._tabla_de_evaluaciones.insert(
                "", "end", iid=str(evaluacion["id"]), tags=(estilos.etiqueta_de_fila(posicion),),
                values=(evaluacion["nombre"], f"{texto_de_numero(evaluacion['porcentaje'])} %", texto_de_numero(nota), aporta),
            )
        if resumen["estado"] == "aprobada":
            pedida = "0 basta"
        elif resumen["estado"] == "imposible":
            pedida = "No alcanza"
        elif resumen["necesaria_en_final"] is not None:
            pedida = f"Necesitas {texto_de_numero(resumen['necesaria_en_final'])}"
        else:
            pedida = "—"
        self._tabla_de_evaluaciones.insert(
            "", "end", iid="final", tags=("final",),
            values=("Parcial final (fijo)", f"{texto_de_numero(resumen['porcentaje_final'])} %", pedida, "—"),
        )
        estilos.recolorear_widgets_clasicos(self._tabla_de_evaluaciones)

    def _dibujar_barra(self) -> None:
        """Dibuja la barra horizontal con el peso de cada evaluación y del parcial final."""
        self._barra.delete("all")
        if not self._detalle:
            return
        ancho = self._barra.winfo_width()
        alto = int(self._barra.cget("height"))
        if ancho < 40:
            return
        colores = estilos.paleta()
        resumen = self._detalle["resumen"]
        posicion = 0.0

        def segmento(porcentaje: float, fondo: str, letra: str, texto: str) -> None:
            nonlocal posicion
            largo = ancho * porcentaje / 100
            if largo <= 0:
                return
            self._barra.create_rectangle(posicion, 2, posicion + largo, alto - 2, fill=fondo, outline=colores["superficie"], width=2)
            maximo = int(largo / 7)
            if largo > 44 and maximo > 1:
                visible = texto if len(texto) <= maximo else texto[: maximo - 1] + "…"
                self._barra.create_text(posicion + largo / 2, alto / 2, text=visible, fill=letra, font=("TkDefaultFont", 9, "bold"))
            posicion += largo

        for evaluacion in self._detalle["evaluaciones"]:
            con_nota = evaluacion["nota"] is not None
            segmento(
                evaluacion["porcentaje"],
                colores["primario"] if con_nota else colores["aviso_bg"],
                colores["sobre_primario"] if con_nota else colores["aviso_texto"],
                evaluacion["nombre"],
            )
        segmento(resumen["porcentaje_sin_registrar"], colores["borde"], colores["apagado"], "Libre")
        segmento(resumen["porcentaje_final"], colores["final"], "#ffffff", "Final 30 %")

    def _simular(self) -> None:
        """Calcula la definitiva si en el parcial final se saca la nota escrita en el simulador."""
        texto = self._nota_simulada.get().strip().replace(",", ".")
        etiqueta = self._resultado_del_simulador
        if self._base_del_simulador is None:
            etiqueta.config(text="Registra al menos una nota para simular.", style="Tarjeta.Apagado.TLabel")
            return
        if not texto:
            etiqueta.config(text="Escribe una nota de 0 a 50.", style="Tarjeta.Apagado.TLabel")
            return
        try:
            nota = float(texto)
        except ValueError:
            etiqueta.config(text="Escribe un número.", style="Tarjeta.Apagado.TLabel")
            return
        if not 0 <= nota <= 50:
            etiqueta.config(text="La nota debe estar entre 0 y 50.", style="Tarjeta.Apagado.TLabel")
            return
        exacta = self._base_del_simulador + nota * self._peso_del_final
        aprueba = exacta + 1e-9 >= self._nota_minima
        completo = self._detalle is not None and self._detalle["resumen"]["completo"]
        prefijo = "Tu definitiva sería" if completo else "Tu definitiva proyectada sería"
        redondeo = f" (se redondea a {texto_de_numero(self._nota_objetivo)})" if aprueba and exacta < self._nota_objetivo else ""
        veredicto = "apruebas." if aprueba else (
            f"no alcanzas (desde {texto_de_numero(self._nota_minima)} se redondea a {texto_de_numero(self._nota_objetivo)})."
        )
        etiqueta.config(
            text=f"{prefijo} {texto_de_numero(round(exacta, 2))}{redondeo}: {veredicto}",
            style="ChipAprobada.TLabel" if aprueba else "ChipImposible.TLabel",
        )

    # ------------------------------------------------------------------ formulario
    def _actualizar_porcentaje_disponible(self) -> None:
        """Muestra cuánto del 70 % todavía se puede repartir (suma el de la evaluación que se edita)."""
        if not self._detalle:
            return
        resumen = self._detalle["resumen"]
        disponible = resumen["porcentaje_evaluaciones"] - resumen["porcentaje_registrado"]
        if self._identificador_en_edicion is not None:
            disponible += self._evaluaciones_por_identificador[self._identificador_en_edicion]["porcentaje"]
        self._etiqueta_disponible.config(
            text=f"Disponible: {texto_de_numero(max(disponible, 0))} % de {texto_de_numero(resumen['porcentaje_evaluaciones'])} % "
                 f"(el 30 % restante es el parcial final)"
        )

    def _limpiar_formulario(self) -> None:
        """Deja el formulario vacío y vuelve al modo «agregar evaluación»."""
        self._identificador_en_edicion = None
        self._marco_del_formulario.config(text="Agregar evaluación")
        self._boton_guardar.config(text="Agregar")
        for entrada in self._entradas.values():
            entrada.delete(0, "end")
        self._actualizar_porcentaje_disponible()

    def _evaluacion_seleccionada(self) -> dict | None:
        """Entrega la evaluación elegida en la tabla (avisa si no hay una o si es el parcial final)."""
        seleccion = self._tabla_de_evaluaciones.selection()
        if not seleccion:
            self.ventana_principal.avisar("Seleccione una evaluación de la tabla.")
            return None
        if seleccion[0] == "final":
            self.ventana_principal.avisar("El parcial final es fijo (30 %): no se edita ni se elimina.")
            return None
        return self._evaluaciones_por_identificador[int(seleccion[0])]

    def _cargar_para_editar(self) -> None:
        """Pasa la evaluación elegida al formulario para modificarla."""
        evaluacion = self._evaluacion_seleccionada()
        if evaluacion is None:
            return
        self._limpiar_formulario()
        self._identificador_en_edicion = evaluacion["id"]
        self._marco_del_formulario.config(text=f"Editar evaluación: {evaluacion['nombre']}")
        self._boton_guardar.config(text="Guardar cambios")
        self._entradas["nombre"].insert(0, evaluacion["nombre"])
        self._entradas["porcentaje"].insert(0, texto_de_numero(evaluacion["porcentaje"]))
        if evaluacion["nota"] is not None:
            self._entradas["nota"].insert(0, texto_de_numero(evaluacion["nota"]))
        self._actualizar_porcentaje_disponible()
        self._entradas["nombre"].focus_set()

    def _guardar(self) -> None:
        """Envía el formulario al servidor (agrega o modifica según el modo) y recalcula todo."""
        if self._identificador_de_materia is None:
            self.ventana_principal.avisar("Primero crea una materia.")
            return
        campos = {clave: entrada.get() for clave, entrada in self._entradas.items()}
        if self._identificador_en_edicion is None:
            guardado_exitoso, _resultado = self.llamar_api(
                self.cliente_api.crear_evaluacion, self._identificador_de_materia, **campos
            )
        else:
            guardado_exitoso, _resultado = self.llamar_api(
                self.cliente_api.editar_evaluacion, self._identificador_en_edicion, **campos
            )
        if guardado_exitoso:
            self._limpiar_formulario()
            self.actualizar()

    def _eliminar(self) -> None:
        """Elimina la evaluación elegida, después de pedir confirmación."""
        evaluacion = self._evaluacion_seleccionada()
        if evaluacion is None:
            return
        if not messagebox.askyesno("Eliminar evaluación", f"Se eliminará «{evaluacion['nombre']}». ¿Continuar?"):
            return
        eliminacion_exitosa, _resultado = self.llamar_api(self.cliente_api.eliminar_evaluacion, evaluacion["id"])
        if eliminacion_exitosa:
            self._limpiar_formulario()
            self.actualizar()
