"""Valores compartidos por la ventana y sus pantallas."""
import os

DIRECCION_POR_DEFECTO = "http://127.0.0.1:5000"

# Enlace público de Tailscale Funnel (el mismo del README). Se puede cambiar sin tocar el código
# definiendo la variable de entorno UNIVOPUS_TAILSCALE.
DIRECCION_DE_TAILSCALE = os.environ.get("UNIVOPUS_TAILSCALE", "https://lichtbach.tail110e87.ts.net/")

# Indicador de conexión con el backend.
INTERVALO_DE_COMPROBACION_EN_MILISEGUNDOS = 5000
INTERVALO_DE_LECTURA_DE_RESULTADOS_EN_MILISEGUNDOS = 250
COLOR_DE_CONEXION_ACTIVA = "#2e7d32"
COLOR_DE_SIN_CONEXION = "#c62828"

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