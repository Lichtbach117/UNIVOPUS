"""Repositorio de tareas: guarda y consulta las tareas en SQLite con SQLAlchemy."""
from sqlalchemy import delete, select

from app.Componentes.Tarea import Tarea


class TareaRepositorio:
    """Acceso a los datos de las tareas (crear, consultar, actualizar y eliminar).

    Es la única clase que conoce las consultas de SQLAlchemy; el resto del sistema le pide
    cosas a este repositorio y no toca la base de datos directamente.
    """

    def __init__(self, base_datos):
        """Guarda la base de datos desde la que se crean las sesiones.

        Args:
            base_datos (BaseDatos): objeto que entrega las sesiones de SQLAlchemy.
        """
        self._bd = base_datos

    def crear(self, tarea: Tarea) -> Tarea:
        """Guarda una tarea nueva.

        Args:
            tarea (Tarea): la tarea a guardar.

        Returns:
            Tarea: la misma tarea, ya con su id asignado por la base de datos.
        """
        with self._bd.sesion() as sesion:
            sesion.add(tarea)
            sesion.commit()
        return tarea

    def obtener(self, tarea_id: int) -> Tarea | None:
        """Busca una tarea por su id.

        Args:
            tarea_id (int): id de la tarea buscada.

        Returns:
            Tarea | None: la tarea, o None si no existe.
        """
        with self._bd.sesion() as sesion:
            return sesion.get(Tarea, tarea_id)

    def listar(self, materia_id: int | None = None, estado: str | None = None) -> list[Tarea]:
        """Entrega las tareas, opcionalmente filtradas, ordenadas por fecha límite.

        Args:
            materia_id (int | None): si se indica, solo las tareas de esa materia.
            estado (str | None): si se indica, solo las tareas en ese estado.

        Returns:
            list[Tarea]: las tareas, de la fecha límite más cercana a la más lejana.
        """
        consulta = select(Tarea)
        if materia_id is not None:
            consulta = consulta.where(Tarea.materia_id == materia_id)
        if estado is not None:
            consulta = consulta.where(Tarea.estado == estado)
        consulta = consulta.order_by(Tarea.fecha_limite, Tarea.id)
        with self._bd.sesion() as sesion:
            return list(sesion.scalars(consulta))

    def actualizar(self, tarea: Tarea) -> Tarea:
        """Guarda los cambios de una tarea que ya existe.

        Args:
            tarea (Tarea): la tarea con los datos modificados (se identifica por su id).

        Returns:
            Tarea: la tarea recibida.
        """
        with self._bd.sesion() as sesion:
            sesion.merge(tarea)
            sesion.commit()
        return tarea

    def eliminar(self, tarea_id: int) -> bool:
        """Elimina una tarea por su id.

        Args:
            tarea_id (int): id de la tarea a eliminar.

        Returns:
            bool: True si se eliminó, False si no existía.
        """
        with self._bd.sesion() as sesion:
            tarea = sesion.get(Tarea, tarea_id)
            if tarea is None:
                return False
            sesion.delete(tarea)
            sesion.commit()
            return True

    def eliminar_por_materia(self, materia_id: int) -> int:
        """Elimina todas las tareas de una materia (se usa cuando se borra la materia).

        Args:
            materia_id (int): id de la materia cuyas tareas se eliminan.

        Returns:
            int: cantidad de tareas eliminadas.
        """
        with self._bd.sesion() as sesion:
            resultado = sesion.execute(delete(Tarea).where(Tarea.materia_id == materia_id))
            sesion.commit()
            return resultado.rowcount
        
    def eliminar_huerfanas(self, ids_materias_validas: set[int]) -> int:
        """Elimina todas las tareas cuya materia ya no existe en materias.json.

        Args:
            ids_materias_validas (set[int]): ids de las materias existentes actualmente.

        Returns:
            int: cantidad de tareas huérfanas eliminadas.
        """
        consulta = delete(Tarea)
        if ids_materias_validas:
            consulta = consulta.where(Tarea.materia_id.not_in(ids_materias_validas))
        with self._bd.sesion() as sesion:
            resultado = sesion.execute(consulta)
            sesion.commit()
            return resultado.rowcount