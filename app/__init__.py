"""Univopus: gestor de tareas académicas por materia."""
import os
from pathlib import Path

from flask import Flask, flash, redirect, render_template, url_for

from app.errores import ErrorPersistencia, NoEncontrado
from app.Interfaz import rutas_calendario
from app.Interfaz import rutas_calificaciones
from app.Interfaz import rutas_exportacion
from app.Interfaz import rutas_inicio
from app.Interfaz import rutas_materias
from app.Interfaz import rutas_notas
from app.Interfaz import rutas_tareas
from app.logica_negocio.evaluacion_servicio import EvaluacionServicio
from app.logica_negocio.materia_servicio import MateriaServicio
from app.logica_negocio.nota_servicio import NotaServicio
from app.logica_negocio.tarea_servicio import TareaServicio
from app.persistencia.base_datos import BaseDatos
from app.persistencia.evaluacion_repositorio import EvaluacionRepositorio
from app.persistencia.materia_repositorio import MateriaRepositorio
from app.persistencia.nota_repositorio import NotaRepositorio
from app.persistencia.tarea_repositorio import TareaRepositorio
from app.utilidades.monitor_tareas import MonitorTareas
from app.Interfaz import rutas_api


def create_app(ruta_json=None, url_bd=None, ruta_alertas=None, dir_salida=None, ruta_notas=None ,iniciar_monitor=False,
               ruta_evaluaciones=None):
    """Arma las capas de la aplicación y las conecta entre si (inyección de dependencias).

    Crea la base de datos, los repositorios, los servicios, el monitor concurrente de
    alertas y registra las rutas de Flask.

    Args:
        ruta_json (str | Path | None): ruta del JSON de materias; si es None se usa
            data/materias.json.
        url_bd (str | None): dirección de la base SQLite; si es None se usa
            data/tareas.db. Las pruebas pasan archivos temporales aquí.
        ruta_alertas (str | Path | None): ruta del JSON de alertas del monitor; si es None
            se usa data/alertas.json.
        dir_salida (str | Path | None): directorio para copias exportadas (CSV/JSON); si es
            None se usa data/output/.
        iniciar_monitor (bool): si es True, inicia el hilo demonio del monitor al crear la app.
        ruta_evaluaciones (str | Path | None): ruta del JSON de evaluaciones (porcentajes y
            notas por materia); si es None se usa data/evaluaciones.json.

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
    repo_notas = NotaRepositorio(ruta_notas)        # notas en JSON
    repo_evaluaciones = EvaluacionRepositorio(ruta_evaluaciones)  # porcentajes y notas en JSON

    materias = MateriaServicio(repo_materias, repo_tareas, repo_evaluaciones)
    tareas = TareaServicio(repo_tareas, repo_materias)
    notas = NotaServicio(repo_notas, repo_materias)
    evaluaciones = EvaluacionServicio(repo_evaluaciones, repo_materias)

    # Elimina tareas huérfanas si materias.json cambió fuera de la app
    try:
        tareas.limpiar_huerfanas()
        evaluaciones.limpiar_referencias()
    except ErrorPersistencia:
        pass

    monitor = MonitorTareas(materias, tareas, ruta_alertas=ruta_alertas)
    monitor.ejecutar_ciclo()
    if iniciar_monitor:
        monitor.iniciar()
    app.monitor = monitor

    app.register_blueprint(rutas_inicio.crear_blueprint(materias, tareas, monitor))
    app.register_blueprint(rutas_materias.crear_blueprint(materias, tareas, monitor, evaluaciones))
    app.register_blueprint(rutas_tareas.crear_blueprint(materias, tareas, monitor))
    app.register_blueprint(rutas_calendario.crear_blueprint(materias, tareas))
    app.register_blueprint(rutas_notas.crear_blueprint(materias, notas))
    app.register_blueprint(rutas_calificaciones.crear_blueprint(materias, evaluaciones))
    app.register_blueprint(rutas_exportacion.crear_blueprint(materias, tareas, dir_salida, monitor))
    app.register_blueprint(rutas_api.crear_blueprint(materias, tareas, monitor, notas, evaluaciones))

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

    @app.errorhandler(ErrorPersistencia)
    def error_persistencia(error):
        return (
            render_template(
                "error.html",
                titulo="Error de persistencia de datos",
                mensaje=str(error),
            ),
            500,
        )

    return app
