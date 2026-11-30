"""Punto de entrada: levanta el servidor local de Flask y el monitor en segundo plano."""
import atexit
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    modo_debug = True
    # En modo debug, Werkzeug lanza un proceso padre (reloader) y uno hijo (servidor).
    # Solo arrancamos el hilo demonio en el proceso que realmente atiende las peticiones.
    if not modo_debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        app.monitor.iniciar()
        atexit.register(app.monitor.detener)
    print("Servidor local de Flask levantado. Abrir con http://localhost:5000/")
    print("Servidor html web levantado en: https://lichtbach.tail110e87.ts.net/")
    app.run(debug=modo_debug)
