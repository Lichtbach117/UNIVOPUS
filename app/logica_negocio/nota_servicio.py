"""Reglas de negocio para las notas académicas."""
from datetime import datetime

from app.Componentes.Nota import Nota
from app.errores import MateriaNoEncontrada, NotaNoEncontrada, ValidacionError


class NotaServicio:
    """Gestiona validaciones, orden y coherencia de las notas con las materias."""

    def __init__(self, repo_notas, repo_materias):
        self._notas = repo_notas
        self._materias = repo_materias

    def limpiar_referencias(self) -> int:
        """Desvincula notas que apunten a materias ya eliminadas."""
        ids_validos = {m.id for m in self._materias.listar() if m.id is not None}
        return self._notas.desvincular_materias_invalidas(ids_validos)

    def listar(self, materia_id: int | None = None) -> list[Nota]:
        """Entrega las notas ordenadas de la más reciente a la más antigua."""
        self.limpiar_referencias()
        notas = self._notas.listar()
        if materia_id is not None:
            notas = [n for n in notas if n.materia_id == materia_id]
        return sorted(notas, key=lambda n: (n.fecha_actualizacion, n.id or 0), reverse=True)

    def obtener(self, nota_id: int) -> Nota:
        self.limpiar_referencias()
        nota = self._notas.obtener(nota_id)
        if nota is None:
            raise NotaNoEncontrada(f"No existe la nota {nota_id}.")
        return nota

    def crear(self, titulo, contenido="", materia_id=None) -> Nota:
        nota = self._construir(titulo, contenido, materia_id)
        return self._notas.crear(nota)

    def actualizar(self, nota_id: int, titulo, contenido="", materia_id=None) -> Nota:
        self.obtener(nota_id)
        nota = self._construir(titulo, contenido, materia_id)
        nota.id = nota_id
        return self._notas.actualizar(nota)

    def eliminar(self, nota_id: int) -> None:
        if not self._notas.eliminar(nota_id):
            raise NotaNoEncontrada(f"No existe la nota {nota_id}.")

    def _construir(self, titulo, contenido, materia_id) -> Nota:
        titulo = (titulo or "").strip()
        if not titulo:
            raise ValidacionError("El título de la nota no puede estar vacío.")
        if len(titulo) > 120:
            raise ValidacionError("El título de la nota no puede superar 120 caracteres.")

        mat_id: int | None = None
        if materia_id not in (None, ""):
            try:
                mat_id = int(materia_id)
            except (TypeError, ValueError):
                raise ValidacionError("La materia seleccionada no es válida.")
            if self._materias.obtener(mat_id) is None:
                raise MateriaNoEncontrada(f"La materia {mat_id} no existe.")

        return Nota(
            titulo=titulo,
            contenido=(contenido or "").strip(),
            materia_id=mat_id,
            fecha_actualizacion=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )