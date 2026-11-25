"""StudyTrack: gestor de tareas académicas por materia."""
import os
from pathlib import Path

from flask import Flask, flash, redirect, url_for

from app.errores import NoEncontrado
from app.Interfaz import rutas_inicio
from app.Interfaz import rutas_materias
from app.Interfaz import rutas_tareas
from app.logica_negocio.materia_servicio import MateriaServicio
from app.logica_negocio.tarea_servicio import TareaServicio
from app.persistencia.base_datos import BaseDatos
from app.persistencia.materia_repositorio import MateriaRepositorio
from app.persistencia.tarea_repositorio import TareaRepositorio


def create_app(ruta_json=None, url_bd=None):
    """Arma las capas de la aplicación y las conecta entre sí (inyección de dependencias).

    Crea la base de datos, los repositorios, los servicios y registra las rutas de Flask.

    Args:
        ruta_json (str | Path | None): ruta del JSON de materias; si es None se usa
            data/materias.json.
        url_bd (str | None): dirección de la base SQLite; si es None se usa
            data/studytrack.db. Las pruebas pasan archivos temporales aquí.

    Returns:
        Flask: la aplicación lista para ejecutarse.
    """
    base = Path(__file__).resolve().parent / "Interfaz"
    app = Flask(
        __name__,
        template_folder=str(base / "templates"),
        static_folder=str(base / "static"),
    )
    app.secret_key = os.environ.get("SECRET_KEY", "clave-local-de-desarrollo")

    base_datos = BaseDatos(url_bd)
    base_datos.crear_tablas()

    repo_materias = MateriaRepositorio(ruta_json)   # materias en JSON
    repo_tareas = TareaRepositorio(base_datos)      # tareas en SQLite

    materias = MateriaServicio(repo_materias, repo_tareas)
    tareas = TareaServicio(repo_tareas, repo_materias)

    app.register_blueprint(rutas_inicio.crear_blueprint(materias, tareas))
    app.register_blueprint(rutas_materias.crear_blueprint(materias, tareas))
    app.register_blueprint(rutas_tareas.crear_blueprint(materias, tareas))


    @app.errorhandler(NoEncontrado)
    def no_encontrado(error):
        """Muestra un aviso y vuelve al inicio cuando se pide una materia o tarea inexistente.

        Args:
            error (NoEncontrado): la excepción lanzada por los servicios.

        Returns:
            Response: redirección a la pantalla de inicio.
        """
        flash(str(error), "error")
        return redirect(url_for("inicio.index"))

    #TUVE QUE AGREGAR ESTO PORQUE NO ENCONTRE EL ERROR (ERA UN MAYUSCUAL JSJD)
    print("Buscando plantillas en:", app.jinja_loader.searchpath)
    print("Plantillas encontradas:", app.jinja_env.list_templates())
    return app
