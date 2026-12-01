"""Rutas de exportación (CSV, JSON, ZIP) e importación de respaldos JSON."""
from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from app.errores import ErrorNegocio, ValidacionError
from app.utilidades.exportador import obtener_exportador
from app.utilidades.importador import importar_respaldo_json


def crear_blueprint(materias, tareas, directorio_salida=None, monitor=None):
    """Crea el conjunto de rutas para descargar e importar respaldos.

    Args:
        materias (MateriaServicio): servicio de materias.
        tareas (TareaServicio): servicio de tareas.
        directorio_salida (str | Path | None): carpeta donde se guarda una copia de la exportación.

    Returns:
        Blueprint: rutas listas para registrarse en Flask.
    """
    bp = Blueprint("descargas", __name__, url_prefix="/descargas")

    @bp.route("/")
    def vista():
        """Muestra la pantalla de descargas e importación de respaldos."""
        lista_materias = materias.listar()
        lista_tareas = tareas.listar()
        return render_template(
            "descargas.html",
            total_materias=len(lista_materias),
            total_tareas=len(lista_tareas),
        )

    @bp.route("/<formato>")
    def exportar(formato):
        """Genera y envía el archivo en el formato solicitado (json, csv o zip)."""
        try:
            exportador = obtener_exportador(formato)
        except ValidacionError as error:
            flash(str(error), "error")
            return redirect(url_for("descargas.vista"))

        contenido, ruta = exportador.generar_archivo(
            materias=materias.listar(),
            tareas=tareas.listar(),
            mapa_materias=materias.mapa(),
            directorio_salida=directorio_salida,
        )
        return Response(
            contenido,
            mimetype=exportador.tipo_mime,
            headers={"Content-Disposition": f'attachment; filename="{ruta.name}"'},
        )

    @bp.route("/importar", methods=["POST"])
    def importar():
        """Recibe un archivo JSON de respaldo y restaura materias y tareas."""
        archivo = request.files.get("archivo")
        if archivo is None or not archivo.filename:
            flash("Seleccione un archivo JSON de respaldo.", "error")
            return redirect(url_for("descargas.vista"))

        try:
            resumen = importar_respaldo_json(archivo.read(), materias, tareas)
            if monitor is not None:
                monitor.ejecutar_ciclo()
            flash(
                f"Respaldo importado: {resumen['materias_creadas']} materia(s) y "
                f"{resumen['tareas_creadas']} tarea(s) agregadas "
                f"({resumen['materias_omitidas']} materias y "
                f"{resumen['tareas_omitidas']} tareas omitidas).",
                "ok",
            )
        except ErrorNegocio as error:
            flash(str(error), "error")
        return redirect(url_for("descargas.vista"))

    return bp