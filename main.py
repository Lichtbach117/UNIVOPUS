"""Punto de entrada: levanta el servidor local de Flask y el monitor en segundo plano."""
import atexit
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    modo_debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    # En modo debug, Werkzeug lanza un proceso padre (reloader) y uno hijo (servidor).
    # Solo arrancamos el hilo demonio y los avisos en el proceso que realmente atiende peticiones.
    if not modo_debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        app.monitor.iniciar()
        atexit.register(app.monitor.detener)
        print("Servidor local de Flask levantado en: http://127.0.0.1:5000/")
        print("Servidor web levantado en: https://lichtbach.tail110e87.ts.net/")
        url_publica = os.environ.get("UNIVOPUS_PUBLIC_URL")
        if url_publica:
            print(f"Acceso remoto configurado en: {url_publica}")
    app.run(debug=modo_debug)
