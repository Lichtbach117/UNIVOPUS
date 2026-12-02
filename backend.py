"""Arranque del servidor SIN modo debug y CON el monitor, pensado para correr en segundo plano.

Es lo que ejecuta el servicio de systemd (Linux/proyecto.service). main.py sigue siendo
para desarrollar: usa debug y recarga automática.
"""
import atexit
import os

from app import create_app

aplicacion = create_app(iniciar_monitor=True)
atexit.register(aplicacion.monitor.detener)

if __name__ == "__main__":
    aplicacion.run(
        host="127.0.0.1",
        port=int(os.environ.get("UNIVOPUS_PUERTO", 5000)),
        debug=False,
    )
