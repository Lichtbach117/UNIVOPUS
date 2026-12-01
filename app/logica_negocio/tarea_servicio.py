"""Reglas de negocio de las tareas."""
from datetime import date

from app.Componentes.Tarea import DIFICULTADES, ESTADOS, Tarea
from app.errores import MateriaNoEncontrada, TareaNoEncontrada, ValidacionError
from app.logica_negocio.estrategias_orden import obtener_estrategia_orden


class TareaServicio:
    """Aplica las reglas de negocio sobre las tareas.

    Valida los datos, verifica que la materia de cada tarea exista en el JSON y arma los
    resúmenes que muestra la interfaz (inicio y tablero de estados).
    """

    def __init__(self, repo_tareas, repo_materias):
        """Guarda los repositorios que necesita el servicio.

        Args:
            repo_tareas (TareaRepositorio): repositorio que guarda las tareas en SQLite.
            repo_materias (MateriaRepositorio): repositorio de materias en JSON; se usa
                para comprobar que la materia de una tarea exista.
        """
        self._tareas = repo_tareas
        self._materias = repo_materias

    def limpiar_huerfanas(self) -> int:
        """Elimina de SQLite cualquier tarea cuya materia ya no exista en materias.json.

        Returns:
            int: cantidad de tareas huérfanas eliminadas.
        """
        ids_validos = {m.id for m in self._materias.listar() if m.id is not None}
        return self._tareas.eliminar_huerfanas(ids_validos)

    def listar(self, materia_id=None, estado=None) -> list[Tarea]:
        """Entrega las tareas, opcionalmente filtradas, de la fecha límite más cercana a la más lejana.

        Args:
            materia_id (int | None): si se indica, solo las tareas de esa materia.
            estado (str | None): si se indica, solo las tareas en ese estado.

        Returns:
            list[Tarea]: las tareas que cumplen el filtro.
        """
        self.limpiar_huerfanas()
        return self._tareas.listar(materia_id=materia_id, estado=estado)

    def obtener(self, tarea_id: int) -> Tarea:
        """Busca una tarea por su id.

        Args:
            tarea_id (int): id de la tarea buscada.

        Returns:
            Tarea: la tarea encontrada.

        Raises:
            TareaNoEncontrada: si no existe una tarea con ese id.
        """
        tarea = self._tareas.obtener(tarea_id)
        if tarea is None:
            raise TareaNoEncontrada(f"No existe la tarea {tarea_id}.")
        if self._materias.obtener(tarea.materia_id) is None:
            self._tareas.eliminar(tarea_id)
            raise TareaNoEncontrada(f"No existe la tarea {tarea_id}.")
        return tarea

    def resumen(self) -> dict:
        """Calcula los datos de la pantalla de inicio.

        Returns:
            dict: con las llaves "pendientes", "en_progreso", "completadas" y "vencidas"
                (cantidades) y "proximas" (hasta 8 tareas no completadas, las que vencen
                primero).
        """
        todas = self.listar()
        activas = [t for t in todas if not t.esta_completada]
        return {
            "pendientes": sum(1 for t in todas if t.estado == "pendiente"),
            "en_progreso": sum(1 for t in todas if t.estado == "en_progreso"),
            "completadas": sum(1 for t in todas if t.esta_completada),
            "vencidas": sum(1 for t in activas if t.esta_vencida()),
            "proximas": activas[:8],
        }

    def tablero(self, materia_id=None, orden: str = "fecha") -> dict[str, list[Tarea]]:
        """Agrupa las tareas por estado para mostrarlas en columnas.

        Args:
            materia_id (int | None): si se indica, solo se agrupan las tareas de esa materia.

        Returns:
            dict[str, list[Tarea]]: una lista de tareas por cada estado de ESTADOS, en ese orden.
        """
        estrategia = obtener_estrategia_orden(orden)
        tablero = {estado: [] for estado in ESTADOS}
        for tarea in self.listar(materia_id=materia_id):
            tablero[tarea.estado].append(tarea)
        return {estado: estrategia.ordenar(lista) for estado, lista in tablero.items()}

    def crear(self, materia_id, titulo, fecha_limite, descripcion="",
              estado="pendiente", dificultad="media") -> Tarea:
        """Valida los datos y registra una tarea nueva.

        Args:
            materia_id (int | str): id de la materia a la que pertenece la tarea.
            titulo (str): título de la tarea (obligatorio, máximo 120 caracteres).
            fecha_limite (date | str): fecha límite, como date o como texto AAAA-MM-DD.
            descripcion (str): detalle de lo que hay que hacer.
            estado (str): uno de ESTADOS.
            dificultad (str): una de DIFICULTADES.

        Returns:
            Tarea: la tarea creada, con su id asignado.

        Raises:
            MateriaNoEncontrada: si la materia indicada no existe en el JSON.
            ValidacionError: si el título, la fecha, el estado o la dificultad no son válidos.
        """
        materia_id, titulo, fecha, estado, dificultad = self._validar(
            materia_id, titulo, fecha_limite, estado, dificultad)
        tarea = Tarea(materia_id=materia_id, titulo=titulo,
                      descripcion=(descripcion or "").strip(),
                      fecha_limite=fecha, dificultad=dificultad, estado="pendiente")
        tarea.cambiar_estado(estado)
        return self._tareas.crear(tarea)

    def actualizar(self, tarea_id, materia_id, titulo, fecha_limite, descripcion="",
                   estado="pendiente", dificultad="media") -> Tarea:
        """Valida los datos y modifica una tarea existente.

        Args:
            tarea_id (int): id de la tarea que se modifica.
            materia_id (int | str): id de la materia (puede cambiarse de materia).
            titulo (str): nuevo título.
            fecha_limite (date | str): nueva fecha límite.
            descripcion (str): nueva descripción.
            estado (str): nuevo estado, uno de ESTADOS.
            dificultad (str): nueva dificultad, una de DIFICULTADES.

        Returns:
            Tarea: la tarea ya modificada.

        Raises:
            TareaNoEncontrada: si no existe una tarea con ese id.
            MateriaNoEncontrada: si la materia indicada no existe en el JSON.
            ValidacionError: si algún dato no es válido.
        """
        tarea = self.obtener(tarea_id)
        materia_id, titulo, fecha, estado, dificultad = self._validar(
            materia_id, titulo, fecha_limite, estado, dificultad)
        tarea.materia_id = materia_id
        tarea.titulo = titulo
        tarea.descripcion = (descripcion or "").strip()
        tarea.fecha_limite = fecha
        tarea.dificultad = dificultad
        tarea.cambiar_estado(estado)
        return self._tareas.actualizar(tarea)

    def cambiar_estado(self, tarea_id: int, nuevo_estado: str) -> Tarea:
        """Mueve una tarea a otro estado (pendiente, en progreso o completada).

        Args:
            tarea_id (int): id de la tarea.
            nuevo_estado (str): el estado de destino, uno de ESTADOS.

        Returns:
            Tarea: la tarea con su nuevo estado.

        Raises:
            TareaNoEncontrada: si no existe una tarea con ese id.
            ValidacionError: si nuevo_estado no es un estado válido.
        """
        if nuevo_estado not in ESTADOS:
            raise ValidacionError("El estado no es válido.")
        tarea = self.obtener(tarea_id)
        tarea.cambiar_estado(nuevo_estado)
        return self._tareas.actualizar(tarea)

    def eliminar(self, tarea_id: int) -> None:
        """Elimina una tarea.

        Args:
            tarea_id (int): id de la tarea a eliminar.

        Raises:
            TareaNoEncontrada: si no existe una tarea con ese id.
        """
        if not self._tareas.eliminar(tarea_id):
            raise TareaNoEncontrada(f"No existe la tarea {tarea_id}.")

    def _validar(self, materia_id, titulo, fecha_limite, estado, dificultad):
        """Valida y normaliza los datos de una tarea antes de guardarla.

        Args:
            materia_id (int | str): id de la materia, que puede llegar como texto del formulario.
            titulo (str): título de la tarea.
            fecha_limite (date | str): fecha límite como date o como texto AAAA-MM-DD.
            estado (str): estado de la tarea.
            dificultad (str): dificultad de la tarea.

        Returns:
            tuple: (materia_id como int, título sin espacios sobrantes, fecha como date,
                estado, dificultad).

        Raises:
            ValidacionError: si no se eligió materia, el título está vacío o pasa de 120
                caracteres, la fecha no es válida, o el estado o la dificultad no existen.
            MateriaNoEncontrada: si la materia elegida no existe en el JSON de materias.
        """
        try:
            materia_id = int(materia_id)
        except (TypeError, ValueError):
            raise ValidacionError("Seleccione una materia.")
        if self._materias.obtener(materia_id) is None:
            raise MateriaNoEncontrada(f"La materia {materia_id} no existe.")

        titulo = (titulo or "").strip()
        if not titulo:
            raise ValidacionError("El título de la tarea no puede estar vacío.")
        if len(titulo) > 120:
            raise ValidacionError("El título no puede superar 120 caracteres.")

        if isinstance(fecha_limite, date):
            fecha = fecha_limite
        else:
            try:
                fecha = date.fromisoformat(str(fecha_limite))
            except ValueError:
                raise ValidacionError("La fecha límite no es válida (use AAAA-MM-DD).")

        if estado not in ESTADOS:
            raise ValidacionError("El estado no es válido.")
        if dificultad not in DIFICULTADES:
            raise ValidacionError("La dificultad no es válida.")
        return materia_id, titulo, fecha, estado, dificultad
