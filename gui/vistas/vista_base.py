"""Clase base de todas las pantallas de la ventana."""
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
        etiqueta_del_titulo = ttk.Label(self, text=texto_del_titulo, font=("TkDefaultFont", 16, "bold"))
        etiqueta_del_titulo.pack(anchor="w", pady=(0, 12))
        return etiqueta_del_titulo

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
