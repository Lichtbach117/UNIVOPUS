"""Punto de entrada de la ventana de escritorio: se abre cuando el usuario quiera.

Necesita que el servidor (backend.py) ya esté corriendo.
"""
from gui.ventana_principal import VentanaPrincipal


def abrir_ventana() -> None:
    """Abre la ventana de Univopus y espera a que el usuario la cierre."""
    VentanaPrincipal().mainloop()


if __name__ == "__main__":
    abrir_ventana()
