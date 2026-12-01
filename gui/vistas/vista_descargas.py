"""Pantalla de descargas: guarda en el computador el respaldo JSON o el reporte CSV (función g)."""
from tkinter import filedialog, ttk

from gui.vistas.vista_base import VistaBase

FORMATOS_DE_DESCARGA = (
    ("json", "Respaldo completo (JSON)", "Materias y tareas con su información completa."),
    ("csv", "Reporte de tareas (CSV)", "Tabla de tareas compatible con Excel."),
)


class VistaDescargas(VistaBase):
    """Ofrece las mismas exportaciones que la pantalla de descargas de la versión web."""

    def __init__(self, contenedor_padre, ventana_principal):
        """Construye un cuadro con botón de descarga por cada formato.

        Args:
            contenedor_padre (ttk.Frame): contenedor donde se coloca la pantalla.
            ventana_principal (VentanaPrincipal): ventana dueña de la pantalla.
        """
        super().__init__(contenedor_padre, ventana_principal)
        self.crear_titulo("Descargas")
        for formato, titulo_del_formato, explicacion in FORMATOS_DE_DESCARGA:
            marco_del_formato = ttk.LabelFrame(self, text=titulo_del_formato, padding=12)
            marco_del_formato.pack(fill="x", pady=6)
            ttk.Label(marco_del_formato, text=explicacion).pack(side="left")
            ttk.Button(
                marco_del_formato,
                text="Descargar",
                command=lambda formato_elegido=formato: self._descargar(formato_elegido),
            ).pack(side="right")
        self._etiqueta_del_resultado = ttk.Label(self, text="")
        self._etiqueta_del_resultado.pack(anchor="w", pady=12)

    def actualizar(self) -> None:
        """No necesita datos del servidor; solo limpia el mensaje del último guardado."""
        self._etiqueta_del_resultado.config(text="")

    def _descargar(self, formato: str) -> None:
        """Pide el archivo al servidor y lo guarda donde el usuario elija.

        Args:
            formato (str): "json" o "csv".
        """
        descarga_exitosa, resultado = self.llamar_api(self.cliente_api.descargar_exportacion, formato)
        if not descarga_exitosa:
            return
        nombre_sugerido, contenido_del_archivo = resultado
        ruta_elegida = filedialog.asksaveasfilename(initialfile=nombre_sugerido, defaultextension=f".{formato}")
        if not ruta_elegida:
            return
        with open(ruta_elegida, "wb") as archivo_de_salida:
            archivo_de_salida.write(contenido_del_archivo)
        self._etiqueta_del_resultado.config(text=f"Guardado en {ruta_elegida}")
