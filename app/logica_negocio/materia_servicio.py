"""Reglas de negocio de las materias."""
from app.Componentes.Materia import Materia
from app.errores import MateriaNoEncontrada, ValidacionError


class MateriaServicio:
    """Aplica las reglas de negocio sobre las materias.

    Es la capa intermedia entre las rutas de Flask y los repositorios: valida los datos
    antes de guardarlos y mantiene coherentes el JSON de materias y la base de tareas.
    """

    def __init__(self, repo_materias, repo_tareas, repo_evaluaciones=None):
        """Guarda los repositorios que necesita el servicio.

        Args:
            repo_materias (MateriaRepositorio): repositorio que guarda las materias en JSON.
            repo_tareas (TareaRepositorio): repositorio de tareas; se usa para borrar las
                tareas de una materia cuando esta se elimina.
            repo_evaluaciones (EvaluacionRepositorio | None): repositorio de evaluaciones
                (porcentajes y notas); si se entrega, sus registros se borran junto con la materia.
        """
        self._materias = repo_materias
        self._tareas = repo_tareas
        self._evaluaciones = repo_evaluaciones

    def listar(self) -> list[Materia]:
        """Entrega todas las materias ordenadas alfabéticamente.

        Returns:
            list[Materia]: las materias ordenadas por nombre, sin distinguir mayúsculas.
        """
        return sorted(self._materias.listar(), key=lambda m: m.nombre.lower())

    def mapa(self) -> dict[int, Materia]:
        """Entrega las materias indexadas por id, útil para mostrar el nombre de cada tarea.

        Returns:
            dict[int, Materia]: diccionario {id de la materia: materia}.
        """
        return {materia.id: materia for materia in self._materias.listar()}

    def obtener(self, materia_id: int) -> Materia:
        """Busca una materia por su id.

        Args:
            materia_id (int): id de la materia buscada.

        Returns:
            Materia: la materia encontrada.

        Raises:
            MateriaNoEncontrada: si no existe una materia con ese id.
        """
        materia = self._materias.obtener(materia_id)
        if materia is None:
            raise MateriaNoEncontrada(f"No existe la materia {materia_id}.")
        return materia

    def crear(self, nombre, creditos=0, info_tecnica="",
              profesor_nombre="", profesor_correo="") -> Materia:
        """Valida los datos y registra una materia nueva.
        Antes de asignar un nuevo id, purga posibles tareas huérfanas en SQLite para
        evitar que un id reutilizado adopte tareas de una materia borrada manualmente.

        Args:
            nombre (str): nombre de la materia; no puede estar vacío ni repetirse.
            creditos (int | str): créditos académicos, entre 0 y 20.
            info_tecnica (str): información técnica de la materia.
            profesor_nombre (str): nombre del profesor.
            profesor_correo (str): correo del profesor; si se escribe debe contener "@".

        Returns:
            Materia: la materia creada, con su id asignado.

        Raises:
            ValidacionError: si algún dato no es válido o el nombre ya existe.
        """
        materia = self._construir(nombre, creditos, info_tecnica,
                                  profesor_nombre, profesor_correo)
        self._validar_nombre_unico(materia.nombre)
        ids_validos = {m.id for m in self._materias.listar() if m.id is not None}
        self._tareas.eliminar_huerfanas(ids_validos)
        if self._evaluaciones is not None:
            self._evaluaciones.eliminar_huerfanas(ids_validos)
        return self._materias.crear(materia)

    def actualizar(self, materia_id, nombre, creditos=0, info_tecnica="",
                   profesor_nombre="", profesor_correo="") -> Materia:
        """Valida los datos y modifica una materia existente.

        Args:
            materia_id (int): id de la materia que se modifica.
            nombre (str): nuevo nombre; no puede estar vacío ni repetir el de otra materia.
            creditos (int | str): nuevos créditos, entre 0 y 20.
            info_tecnica (str): nueva información técnica.
            profesor_nombre (str): nuevo nombre del profesor.
            profesor_correo (str): nuevo correo del profesor.

        Returns:
            Materia: la materia ya modificada.

        Raises:
            MateriaNoEncontrada: si no existe una materia con ese id.
            ValidacionError: si algún dato no es válido o el nombre ya lo usa otra materia.
        """
        self.obtener(materia_id)
        materia = self._construir(nombre, creditos, info_tecnica,
                                  profesor_nombre, profesor_correo)
        self._validar_nombre_unico(materia.nombre, ignorar_id=materia_id)
        materia.id = materia_id
        return self._materias.actualizar(materia)

    def eliminar(self, materia_id: int) -> int:
        """Elimina una materia junto con todas sus tareas.

        Args:
            materia_id (int): id de la materia a eliminar.

        Returns:
            int: cantidad de tareas que se eliminaron junto con la materia.

        Raises:
            MateriaNoEncontrada: si no existe una materia con ese id.
        """
        self.obtener(materia_id)
        borradas = self._tareas.eliminar_por_materia(materia_id)
        if self._evaluaciones is not None:
            self._evaluaciones.eliminar_por_materia(materia_id)
        self._materias.eliminar(materia_id)
        return borradas

    @staticmethod
    def _construir(nombre, creditos, info_tecnica, profesor_nombre, profesor_correo) -> Materia:
        """Valida los datos recibidos y arma el objeto Materia con ellos ya limpios.

        Args:
            nombre (str): nombre de la materia.
            creditos (int | str): créditos, que pueden llegar como texto desde el formulario.
            info_tecnica (str): información técnica.
            profesor_nombre (str): nombre del profesor.
            profesor_correo (str): correo del profesor.

        Returns:
            Materia: materia con los textos sin espacios sobrantes y los créditos como entero.

        Raises:
            ValidacionError: si el nombre está vacío, los créditos no son un entero entre
                0 y 20, o el correo no contiene "@".
        """
        nombre = (nombre or "").strip()
        if not nombre:
            raise ValidacionError("El nombre de la materia no puede estar vacío.")
        try:
            creditos = int(creditos or 0)
        except (TypeError, ValueError):
            raise ValidacionError("Los créditos deben ser un número entero.")
        if not 0 <= creditos <= 20:
            raise ValidacionError("Los créditos deben estar entre 0 y 20.")
        correo = (profesor_correo or "").strip()
        if correo and "@" not in correo:
            raise ValidacionError("El correo del profesor no es válido.")
        return Materia(
            nombre=nombre,
            creditos=creditos,
            info_tecnica=(info_tecnica or "").strip(),
            profesor_nombre=(profesor_nombre or "").strip(),
            profesor_correo=correo,
        )

    def _validar_nombre_unico(self, nombre: str, ignorar_id: int | None = None) -> None:
        """Verifica que ninguna otra materia tenga el mismo nombre (sin distinguir mayúsculas).

        Args:
            nombre (str): nombre que se quiere usar.
            ignorar_id (int | None): id de la materia que se está editando, para que no
                choque consigo misma.

        Raises:
            ValidacionError: si otra materia ya tiene ese nombre.
        """
        for existente in self._materias.listar():
            if existente.id != ignorar_id and existente.nombre.lower() == nombre.lower():
                raise ValidacionError(f"Ya existe una materia llamada «{existente.nombre}».")
