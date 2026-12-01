"""Estrategias intercambiables para ordenar tareas en el tablero (patrón Strategy)."""
from abc import ABC, abstractmethod

from app.Componentes.Tarea import Tarea
from app.errores import ValidacionError

PESO_DIFICULTAD = {"alta": 0, "media": 1, "baja": 2}
BONO_URGENCIA = {"alta": 3, "media": 1, "baja": 0}


class EstrategiaOrden(ABC):
    """Contrato común para las estrategias de ordenamiento de tareas."""

    @property
    @abstractmethod
    def clave(self) -> str:
        """Identificador usado en la URL (?orden=...)."""

    @property
    @abstractmethod
    def etiqueta(self) -> str:
        """Nombre legible para mostrar en el selector de la interfaz."""

    @abstractmethod
    def ordenar(self, tareas: list[Tarea]) -> list[Tarea]:
        """Devuelve una nueva lista ordenada según el criterio de la estrategia."""


class OrdenPorFecha(EstrategiaOrden):
    """Ordena las tareas de la fecha límite más cercana a la más lejana."""

    @property
    def clave(self) -> str:
        return "fecha"

    @property
    def etiqueta(self) -> str:
        return "Fecha límite"

    def ordenar(self, tareas: list[Tarea]) -> list[Tarea]:
        return sorted(tareas, key=lambda t: (t.fecha_limite, t.id or 0))


class OrdenPorDificultad(EstrategiaOrden):
    """Prioriza las tareas de dificultad alta, luego media y por último baja."""

    @property
    def clave(self) -> str:
        return "dificultad"

    @property
    def etiqueta(self) -> str:
        return "Dificultad (alta primero)"

    def ordenar(self, tareas: list[Tarea]) -> list[Tarea]:
        return sorted(
            tareas,
            key=lambda t: (PESO_DIFICULTAD.get(t.dificultad, 9), t.fecha_limite, t.id or 0),
        )


class OrdenPorUrgencia(EstrategiaOrden):
    """Combina vencimiento, cercanía de fecha límite y dificultad en un índice de prioridad."""

    @property
    def clave(self) -> str:
        return "urgencia"

    @property
    def etiqueta(self) -> str:
        return "Urgencia combinada"

    def ordenar(self, tareas: list[Tarea]) -> list[Tarea]:
        def puntaje(tarea: Tarea) -> tuple:
            vencida = 0 if tarea.esta_vencida() else 1
            indice = tarea.dias_restantes() - BONO_URGENCIA.get(tarea.dificultad, 0)
            return (vencida, indice, PESO_DIFICULTAD.get(tarea.dificultad, 9), tarea.id or 0)

        return sorted(tareas, key=puntaje)


ESTRATEGIAS_ORDEN: dict[str, EstrategiaOrden] = {
    "fecha": OrdenPorFecha(),
    "dificultad": OrdenPorDificultad(),
    "urgencia": OrdenPorUrgencia(),
}


def obtener_estrategia_orden(clave: str | None) -> EstrategiaOrden:
    """Entrega la estrategia de ordenamiento correspondiente a la clave indicada.

    Args:
        clave (str | None): "fecha", "dificultad" o "urgencia". Si es None/vacío usa "fecha".

    Raises:
        ValidacionError: si la clave no corresponde a ninguna estrategia registrada.
    """
    nombre = (clave or "fecha").strip().lower()
    estrategia = ESTRATEGIAS_ORDEN.get(nombre)
    if estrategia is None:
        disponibles = ", ".join(ESTRATEGIAS_ORDEN)
        raise ValidacionError(f"Criterio de orden no válido: «{clave}». Use: {disponibles}.")
    return estrategia