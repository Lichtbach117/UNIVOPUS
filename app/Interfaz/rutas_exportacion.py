"""Rutas de exportación y descarga de archivos CSV y JSON."""
from flask import Blueprint, Response, flash, redirect, render_template, url_for

from app.errores import ValidacionError
from app.utilidades.exportador import obtener_exportador


def crear_blueprint(materias, tareas, directorio_salida=None):
    """Crea el conjunto de rutas para descargar reportes y respaldos.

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
        """Muestra la pantalla de descargas con las opciones de exportación disponibles."""
        lista_materias = materias.listar()
        lista_tareas = tareas.listar()
        return render_template(
            "descargas.html",
            total_materias=len(lista_materias),
            total_tareas=len(lista_tareas),
        )

    @bp.route("/<formato>")
    def exportar(formato):
        """Genera y envia el archivo en el formato solicitado (json o csv)."""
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

    return bp