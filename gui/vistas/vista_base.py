"""Clase base de todas las pantallas de la ventana."""
import tkinter
from tkinter import ttk

from gui.cliente_api import ErrorAPI


class VistaBase(ttk.Frame):
    """Una pantalla de la ventana (inicio, registrar tarea, estado, materias o descargas).

    Cada pantalla hereda de esta clase y debe implementar actualizar().
    """

    def __init__(self, contenedor_padre, ventana_principal):
        """Crea el marco de la pantalla.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña; de ella se toman el cliente
                de la API y la barra de estado.
        """
        super().__init__(contenedor_padre, padding=16)
        self.ventana_principal = ventana_principal
        self.cliente_api = ventana_principal.cliente_api

    def actualizar(self) -> None:
        """Vuelve a pedir los datos al servidor y redibuja la pantalla.

        Raises:
            NotImplementedError: si la pantalla hija no lo implementó.
        """
        raise NotImplementedError

    def crear_titulo(self, texto_del_titulo: str) -> ttk.Label:
        """Dibuja el título grande de la pantalla.

        Args:
            texto_del_titulo (str): el título.

        Returns:
            ttk.Label: la etiqueta creada, ya colocada.
        """
        etiqueta_del_titulo = ttk.Label(self, text=texto_del_titulo, style="Titulo.TLabel")
        etiqueta_del_titulo.pack(anchor="w", pady=(0, 12))
        return etiqueta_del_titulo

    def crear_subtitulo(self, texto_del_subtitulo: str) -> ttk.Label:
        """Dibuja un subtítulo de sección (más pequeño que el título).

        Args:
            texto_del_subtitulo (str): el texto del subtítulo.

        Returns:
            ttk.Label: la etiqueta creada; el llamador decide cómo colocarla.
        """
        return ttk.Label(self, text=texto_del_subtitulo, style="Subtitulo.TLabel")

    @staticmethod
    def crear_zona_con_desplazamiento(contenedor) -> ttk.Frame:
        """Crea una zona con barra de desplazamiento vertical para contenido que no cabe en pantalla.

        Args:
            contenedor (ttk.Frame): marco donde se coloca la zona (queda llena por dentro).

        Returns:
            ttk.Frame: el marco interior, donde se colocan los widgets que se deben poder desplazar.
        """
        lienzo = tkinter.Canvas(contenedor, highlightthickness=0, borderwidth=0)
        lienzo.color_de_fondo = "fondo"  # estilos.recolorear_widgets_clasicos usa este nombre de color
        barra = ttk.Scrollbar(contenedor, orient="vertical", command=lienzo.yview)
        lienzo.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        lienzo.pack(side="left", fill="both", expand=True)
        interior = ttk.Frame(lienzo, padding=(0, 0, 12, 0))
        ventana_interior = lienzo.create_window((0, 0), window=interior, anchor="nw")
        interior.bind("<Configure>", lambda evento: lienzo.configure(scrollregion=lienzo.bbox("all")))
        lienzo.bind("<Configure>", lambda evento: lienzo.itemconfigure(ventana_interior, width=evento.width))

        def desplazar_con_la_rueda(evento) -> None:
            """Desplaza la zona solo si el puntero está encima de ella y el contenido no cabe."""
            destino = lienzo.winfo_containing(evento.x_root, evento.y_root)
            while destino is not None and destino is not lienzo:
                destino = destino.master
            if destino is None or interior.winfo_height() <= lienzo.winfo_height():
                return
            if evento.num == 4:
                lienzo.yview_scroll(-2, "units")
            elif evento.num == 5:
                lienzo.yview_scroll(2, "units")
            else:
                lienzo.yview_scroll(-2 if evento.delta > 0 else 2, "units")

        for secuencia in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            lienzo.bind_all(secuencia, desplazar_con_la_rueda, add="+")
        return interior

    @staticmethod
    def ajustar_texto_al_ancho(etiqueta: ttk.Label, marco: ttk.Frame, margen: int = 40) -> None:
        """Hace que una etiqueta con mucho texto se parta en varias líneas según el ancho del marco.

        Args:
            etiqueta (ttk.Label): la etiqueta a ajustar.
            marco (ttk.Frame): el marco cuyo ancho se toma de referencia.
            margen (int): píxeles que se dejan libres a los lados.
        """
        marco.bind("<Configure>", lambda evento: etiqueta.config(wraplength=max(200, evento.width - margen)), add="+")

    def llamar_api(self, funcion_del_cliente, *argumentos, **argumentos_con_nombre):
        """Ejecuta una llamada a la API; si falla, avisa en la barra de estado.

        Args:
            funcion_del_cliente (callable): método de ClienteAPI a ejecutar.
            *argumentos: argumentos posicionales de la llamada.
            **argumentos_con_nombre: argumentos con nombre de la llamada.

        Returns:
            tuple: (True, resultado) si salió bien; (False, None) si hubo un ErrorAPI.
        """
        try:
            resultado = funcion_del_cliente(*argumentos, **argumentos_con_nombre)
        except ErrorAPI as error:
            self.ventana_principal.avisar(str(error))
            return False, None
        self.ventana_principal.limpiar_aviso()
        return True, resultado
