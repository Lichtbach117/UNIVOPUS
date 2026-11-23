from flask import Flask, request, render_template

app = Flask(__name__)

@app.route('/')
def home():
    """Muestra la página principal con el formulario.

    Atiende la solicitud GET a la ruta '/'.

    Returns:
        str: HTML de la plantilla index.html.
    """

if __name__ == '__main__':
    app.run(debug=True)