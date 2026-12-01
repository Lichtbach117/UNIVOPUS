"""Valores compartidos por la ventana y sus pantallas."""

DIRECCION_POR_DEFECTO = "http://127.0.0.1:5000"

ESTADOS_DISPONIBLES = (
    ("pendiente", "Pendiente"),
    ("en_progreso", "En progreso"),
    ("completada", "Completada"),
)
NOMBRE_DE_CADA_ESTADO = dict(ESTADOS_DISPONIBLES)
TITULO_DE_COLUMNA_POR_ESTADO = {
    "pendiente": "Pendientes",
    "en_progreso": "En progreso",
    "completada": "Completadas",
}
DIFICULTADES_DISPONIBLES = ("baja", "media", "alta")
