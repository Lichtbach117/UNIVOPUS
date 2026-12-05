"""Reglas de negocio de las evaluaciones: porcentajes, notas de 0 a 50 y cálculo del parcial final."""
from decimal import Decimal

from app.Componentes.Evaluacion import Evaluacion
from app.errores import EvaluacionNoEncontrada, MateriaNoEncontrada, ValidacionError
from app.logica_negocio.calculo_notas import (
    NOTA_MAXIMA,
    NOTA_MINIMA,
    PORCENTAJE_EVALUACIONES,
    PORCENTAJE_FINAL,
    a_decimal,
    calcular_resumen,
    texto_numero,
)


class EvaluacionServicio:
    """Valida y guarda las evaluaciones de cada materia y entrega su resumen de notas.

    El 30 % del parcial final es fijo y no se guarda: las evaluaciones de una materia solo
    pueden repartir el 70 % restante.
    """

    LIMITE_NOMBRE = 80

    def __init__(self, repo_evaluaciones, repo_materias):
        """Guarda los repositorios que necesita el servicio.

        Args:
            repo_evaluaciones (EvaluacionRepositorio): repositorio JSON de evaluaciones.
            repo_materias (MateriaRepositorio): repositorio de materias, para validar el id.
        """
        self._evaluaciones = repo_evaluaciones
        self._materias = repo_materias

    # ------------------------------------------------------------------ consulta
    def limpiar_referencias(self) -> int:
        """Elimina las evaluaciones de materias que ya no existen (por ejemplo, borradas a mano)."""
        ids_validos = {m.id for m in self._materias.listar() if m.id is not None}
        return self._evaluaciones.eliminar_huerfanas(ids_validos)

    def listar(self, materia_id: int) -> list[Evaluacion]:
        """Entrega las evaluaciones de una materia, de la más antigua a la más reciente.

        Raises:
            MateriaNoEncontrada: si la materia no existe.
        """
        self._exigir_materia(materia_id)
        return sorted(self._evaluaciones.listar(materia_id), key=lambda e: e.id or 0)

    def obtener(self, evaluacion_id: int) -> Evaluacion:
        """Busca una evaluación por su id.

        Raises:
            EvaluacionNoEncontrada: si no existe.
        """
        evaluacion = self._evaluaciones.obtener(evaluacion_id)
        if evaluacion is None:
            raise EvaluacionNoEncontrada(f"No existe la evaluación {evaluacion_id}.")
        return evaluacion

    def resumen_materia(self, materia_id: int) -> dict:
        """Entrega la materia, sus evaluaciones y el cálculo de cuánto necesita en el final.

        Returns:
            dict: {"materia": dict, "evaluaciones": list[dict], "resumen": dict}.

        Raises:
            MateriaNoEncontrada: si la materia no existe.
        """
        materia = self._exigir_materia(materia_id)
        evaluaciones = self.listar(materia_id)
        return {
            "materia": {"id": materia.id, "nombre": materia.nombre, "creditos": materia.creditos},
            "evaluaciones": [e.a_dict() for e in evaluaciones],
            "resumen": calcular_resumen(evaluaciones),
        }

    def resumen_general(self) -> list[dict]:
        """Entrega el resumen de notas de todas las materias, ordenadas por nombre."""
        self.limpiar_referencias()
        resultado = []
        for materia in sorted(self._materias.listar(), key=lambda m: m.nombre.lower()):
            evaluaciones = self._evaluaciones.listar(materia.id)
            resultado.append({
                "materia": {"id": materia.id, "nombre": materia.nombre, "creditos": materia.creditos},
                "resumen": calcular_resumen(evaluaciones),
            })
        return resultado

    # ------------------------------------------------------------------ escritura
    def crear(self, materia_id, nombre, porcentaje, nota=None) -> Evaluacion:
        """Valida y registra una evaluación nueva en una materia.

        Args:
            materia_id (int | str): id de la materia.
            nombre (str): nombre de la evaluación.
            porcentaje (int | float | str): peso entre 0 y 70 (se acepta «12,5»).
            nota (int | float | str | None): nota de 0 a 50, o vacío si aún no se conoce.

        Raises:
            MateriaNoEncontrada: si la materia no existe.
            ValidacionError: si algún dato no es válido o los porcentajes pasan de 70 %.
        """
        materia_id = self._entero(materia_id, "La materia")
        self._exigir_materia(materia_id)
        evaluacion = self._construir(nombre, porcentaje, nota)
        evaluacion.materia_id = materia_id
        self._validar_suma(materia_id, evaluacion.porcentaje)
        return self._evaluaciones.crear(evaluacion)

    def actualizar(self, evaluacion_id: int, nombre, porcentaje, nota=None) -> Evaluacion:
        """Modifica el nombre, el porcentaje y la nota de una evaluación existente.

        Raises:
            EvaluacionNoEncontrada: si no existe.
            ValidacionError: si algún dato no es válido o los porcentajes pasan de 70 %.
        """
        existente = self.obtener(evaluacion_id)
        evaluacion = self._construir(nombre, porcentaje, nota)
        evaluacion.id = evaluacion_id
        evaluacion.materia_id = existente.materia_id
        self._validar_suma(existente.materia_id, evaluacion.porcentaje, ignorar_id=evaluacion_id)
        return self._evaluaciones.actualizar(evaluacion)

    def cambiar_nota(self, evaluacion_id: int, nota) -> Evaluacion:
        """Cambia solo la nota de una evaluación (vacío la deja sin calificar).

        Raises:
            EvaluacionNoEncontrada: si no existe.
            ValidacionError: si la nota no está entre 0 y 50.
        """
        evaluacion = self.obtener(evaluacion_id)
        evaluacion.nota = self._nota(nota)
        return self._evaluaciones.actualizar(evaluacion)

    def eliminar(self, evaluacion_id: int) -> None:
        """Elimina una evaluación.

        Raises:
            EvaluacionNoEncontrada: si no existe.
        """
        if not self._evaluaciones.eliminar(evaluacion_id):
            raise EvaluacionNoEncontrada(f"No existe la evaluación {evaluacion_id}.")

    def porcentaje_disponible(self, materia_id: int, ignorar_id: int | None = None) -> float:
        """Cuánto del 70 % todavía se puede repartir en una materia."""
        usado = self._porcentaje_usado(materia_id, ignorar_id)
        return float(max(PORCENTAJE_EVALUACIONES - usado, Decimal(0)))

    # ------------------------------------------------------------------ validaciones
    def _exigir_materia(self, materia_id: int):
        materia = self._materias.obtener(materia_id)
        if materia is None:
            raise MateriaNoEncontrada(f"No existe la materia {materia_id}.")
        return materia

    @staticmethod
    def _entero(valor, nombre: str) -> int:
        try:
            return int(valor)
        except (TypeError, ValueError):
            raise ValidacionError(f"{nombre} seleccionada no es válida.")

    @staticmethod
    def _numero(valor, nombre: str) -> Decimal:
        try:
            return a_decimal(valor)
        except ValueError:
            raise ValidacionError(f"{nombre} debe ser un número.")

    def _nota(self, nota) -> float | None:
        """Valida una nota opcional de 0 a 50 y la redondea a 2 decimales."""
        if nota is None or str(nota).strip() == "":
            return None
        valor = self._numero(nota, "La nota")
        if not NOTA_MINIMA <= valor <= NOTA_MAXIMA:
            raise ValidacionError(
                f"La nota debe estar entre {texto_numero(float(NOTA_MINIMA))} y {texto_numero(float(NOTA_MAXIMA))}."
            )
        return float(round(valor, 2))

    def _construir(self, nombre, porcentaje, nota) -> Evaluacion:
        """Valida los datos de una evaluación y arma el objeto (sin materia ni id)."""
        nombre = (nombre or "").strip()
        if not nombre:
            raise ValidacionError("El nombre de la evaluación no puede estar vacío.")
        if len(nombre) > self.LIMITE_NOMBRE:
            raise ValidacionError(f"El nombre no puede superar {self.LIMITE_NOMBRE} caracteres.")
        valor = self._numero(porcentaje, "El porcentaje")
        if not 0 < valor <= PORCENTAJE_EVALUACIONES:
            raise ValidacionError(
                f"El porcentaje debe ser mayor que 0 y no puede superar {texto_numero(float(PORCENTAJE_EVALUACIONES))} %."
            )
        return Evaluacion(
            materia_id=0,
            nombre=nombre,
            porcentaje=float(round(valor, 2)),
            nota=self._nota(nota),
        )

    def _porcentaje_usado(self, materia_id: int, ignorar_id: int | None = None) -> Decimal:
        return sum(
            (a_decimal(e.porcentaje) for e in self._evaluaciones.listar(materia_id) if e.id != ignorar_id),
            Decimal(0),
        )

    def _validar_suma(self, materia_id: int, porcentaje: float, ignorar_id: int | None = None) -> None:
        """Comprueba que los porcentajes de la materia no pasen de 70 % (el 30 % es el final)."""
        usado = self._porcentaje_usado(materia_id, ignorar_id)
        if usado + a_decimal(porcentaje) > PORCENTAJE_EVALUACIONES:
            libre = max(PORCENTAJE_EVALUACIONES - usado, Decimal(0))
            raise ValidacionError(
                f"Los porcentajes de la materia no pueden pasar de {texto_numero(float(PORCENTAJE_EVALUACIONES))} % "
                f"(el {texto_numero(float(PORCENTAJE_FINAL))} % restante es el parcial final). "
                f"Solo quedan {texto_numero(float(libre))} % disponibles."
            )
