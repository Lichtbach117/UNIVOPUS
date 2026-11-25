"""Exportadores de datos de Univopus en CSV y JSON (patrón Strategy)."""
from abc import ABC, abstractmethod
import csv
from datetime import datetime
import io
import json
from pathlib import Path

from app.errores import ValidacionError
from app.persistencia.base_datos import DIRECTORIO_DATOS


class ExportadorBase(ABC):
    """Contrato comun para todas las estrategias de exportación de archivos."""

    @property
    @abstractmethod
    def extension(self) -> str:
        """Extensión del archivo generado."""

    @property
    @abstractmethod
    def tipo_mime(self) -> str:
        """Cabecera Content-Type correspondiente al formato."""

    @abstractmethod
    def serializar(self, materias: list, tareas: list, mapa_materias: dict) -> bytes:
        """Convierte las materias y tareas al formato especifico en bytes.

        Args:
            materias (list[Materia]): todas las materias registradas.
            tareas (list[Tarea]): todas las tareas registradas.
            mapa_materias (dict[int, Materia]): indice {id: Materia} para resolver nombres.

        Returns:
            bytes: contenido serializado listo para guardar en disco o enviar por HTTP.
        """

    def generar_archivo(
        self,
        materias: list,
        tareas: list,
        mapa_materias: dict,
        directorio_salida: str | Path | None = None,
    ) -> tuple[bytes, Path]:
        """Serializa los datos y guarda una copia de respaldo en data/output/.

        Returns:
            tuple[bytes, Path]: contenido generado y ruta del archivo guardado.
        """
        carpeta = Path(directorio_salida) if directorio_salida else DIRECTORIO_DATOS / "output"
        carpeta.mkdir(parents=True, exist_ok=True)
        contenido = self.serializar(materias, tareas, mapa_materias)
        ruta = carpeta / f"univopus_export.{self.extension}"
        ruta.write_bytes(contenido)
        return contenido, ruta


class ExportadorJSON(ExportadorBase):
    """Estrategia de respaldo completo (materias y tareas) en formato JSON estructurado."""

    @property
    def extension(self) -> str:
        return "json"

    @property
    def tipo_mime(self) -> str:
        return "application/json; charset=utf-8"

    def serializar(self, materias: list, tareas: list, mapa_materias: dict) -> bytes:
        payload = {
            "aplicacion": "Univopus",
            "generado_en": datetime.now().isoformat(timespec="seconds"),
            "total_materias": len(materias),
            "total_tareas": len(tareas),
            "materias": [m.a_dict() for m in materias],
            "tareas": [
                {
                    "id": t.id,
                    "materia_id": t.materia_id,
                    "materia": mapa_materias[t.materia_id].nombre
                    if t.materia_id in mapa_materias
                    else "(materia no encontrada)",
                    "titulo": t.titulo,
                    "descripcion": t.descripcion,
                    "fecha_limite": t.fecha_limite.isoformat(),
                    "estado": t.estado,
                    "dificultad": t.dificultad,
                    "fecha_creacion": t.fecha_creacion.isoformat(timespec="seconds")
                    if t.fecha_creacion
                    else None,
                    "fecha_completada": t.fecha_completada.isoformat(timespec="seconds")
                    if t.fecha_completada
                    else None,
                }
                for t in tareas
            ],
        }
        return json.dumps(payload, ensure_ascii=False, indent=4).encode("utf-8")


class ExportadorCSV(ExportadorBase):
    """Estrategia de exportación tabular de tareas en formato CSV compatible con Excel."""

    @property
    def extension(self) -> str:
        return "csv"

    @property
    def tipo_mime(self) -> str:
        return "text/csv; charset=utf-8"

    def serializar(self, materias: list, tareas: list, mapa_materias: dict) -> bytes:
        buffer = io.StringIO()
        campos = [
            "id",
            "materia",
            "titulo",
            "descripcion",
            "fecha_limite",
            "estado",
            "dificultad",
            "plazo",
        ]
        escritor = csv.DictWriter(buffer, fieldnames=campos)
        escritor.writeheader()
        for t in tareas:
            materia = mapa_materias.get(t.materia_id)
            escritor.writerow(
                {
                    "id": t.id,
                    "materia": materia.nombre if materia else "(materia no encontrada)",
                    "titulo": t.titulo,
                    "descripcion": t.descripcion,
                    "fecha_limite": t.fecha_limite.isoformat(),
                    "estado": t.estado,
                    "dificultad": t.dificultad,
                    "plazo": t.descripcion_plazo(),
                }
            )
        # utf-8-sig agrega BOM para que Excel en Windows muestre tildes correctamente
        return buffer.getvalue().encode("utf-8-sig")


ESTRATEGIAS_EXPORTACION: dict[str, ExportadorBase] = {
    "json": ExportadorJSON(),
    "csv": ExportadorCSV(),
}


def obtener_exportador(formato: str) -> ExportadorBase:
    """Devuelve la estrategia de exportación según el formato solicitado.

    Args:
        formato (str): nombre del formato ("json" o "csv").

    Raises:
        ValidacionError: si el formato no está soportado.
    """
    exportador = ESTRATEGIAS_EXPORTACION.get((formato or "").lower())
    if exportador is None:
        disponibles = ", ".join(sorted(ESTRATEGIAS_EXPORTACION))
        raise ValidacionError(f"Formato no soportado: «{formato}». Use: {disponibles}.")
    return exportador