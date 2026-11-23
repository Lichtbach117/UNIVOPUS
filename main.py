from flask import Flask, request, render_template

app = Flask(__name__,
            template_folder="app/Interfaz/templates",
            static_folder="app/Interfaz/static") #prueba propia para recordar, no coloque bien la ruta y por eso me dio error (en linux importan mucho las mayusculas)

@app.route('/')
def home():
    """Muestra la página principal con el formulario.

    Atiende la solicitud GET a la ruta '/'.

    Returns:
        str: HTML de la plantilla index.html.
    """
    return render_template("index.html") # se me olvido colocar el return

if __name__ == '__main__':
    app.run(debug=True) #nota personal 2: si el puerto no sirve porque esta ocupado entonces agregar despues de debug, un port=5001