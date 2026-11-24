"""Punto de entrada: levanta el servidor local de Flask."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
