"""Repositorio de evaluaciones: guarda y lee los porcentajes y notas de cada materia en JSON."""
import json
import threading
from pathlib import Path

from app.Componentes.Evaluacion import Evaluacion
from app.errores import ErrorPersistencia
from app.persistencia.base_datos import DIRECTORIO_DATOS


class EvaluacionRepositorio:
    """Acceso a datos CRUD de evaluaciones en JSON, con candado y escritura atómica."""

    def __init__(self, ruta: str | Path | None = None):
        """Prepara la ruta del JSON y el candado de escritura.

        Args:
            ruta (str | Path | None): ruta del archivo; si es None se usa data/evaluaciones.json.
        """
        self._ruta = Path(ruta) if ruta else DIRECTORIO_DATOS / "evaluaciones.json"
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        self._candado = threading.Lock()

    def _leer(self) -> list[dict]:
        """Lee el archivo completo (lista vacía si no existe).

        Raises:
            ErrorPersistencia: si el archivo existe pero no es un JSON válido.
        """
        if not self._ruta.exists():
            return []
        try:
            with open(self._ruta, "r", encoding="utf-8") as archivo:
                return json.load(archivo)
        except json.JSONDecodeError as error:
            raise ErrorPersistencia(f"El archivo {self._ruta.name} está dañado.") from error

    def _escribir(self, datos: list[dict]) -> None:
        """Guarda la lista completa usando un archivo temporal que luego reemplaza al original."""
        temporal = self._ruta.with_suffix(".tmp")
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=4)
        temporal.replace(self._ruta)

    def listar(self, materia_id: int | None = None) -> list[Evaluacion]:
        """Entrega las evaluaciones, opcionalmente solo las de una materia.

        Args:
            materia_id (int | None): si se indica, filtra por esa materia.
        """
        with self._candado:
            evaluaciones = [Evaluacion.desde_dict(item) for item in self._leer()]
        if materia_id is not None:
            evaluaciones = [e for e in evaluaciones if e.materia_id == materia_id]
        return evaluaciones

    def obtener(self, evaluacion_id: int) -> Evaluacion | None:
        """Busca una evaluación por su id (None si no existe)."""
        for evaluacion in self.listar():
            if evaluacion.id == evaluacion_id:
                return evaluacion
        return None

    def crear(self, evaluacion: Evaluacion) -> Evaluacion:
        """Guarda una evaluación nueva y le asigna el siguiente id disponible."""
        with self._candado:
            datos = self._leer()
            evaluacion.id = max((item["id"] for item in datos), default=0) + 1
            datos.append(evaluacion.a_dict())
            self._escribir(datos)
        return evaluacion

    def actualizar(self, evaluacion: Evaluacion) -> Evaluacion:
        """Reemplaza los datos de una evaluación existente (se identifica por su id)."""
        with self._candado:
            datos = self._leer()
            for indice, existente in enumerate(datos):
                if existente["id"] == evaluacion.id:
                    datos[indice] = evaluacion.a_dict()
                    break
            self._escribir(datos)
        return evaluacion

    def eliminar(self, evaluacion_id: int) -> bool:
        """Elimina una evaluación; devuelve False si no existía."""
        with self._candado:
            datos = self._leer()
            restantes = [item for item in datos if item["id"] != evaluacion_id]
            if len(restantes) == len(datos):
                return False
            self._escribir(restantes)
            return True

    def eliminar_por_materia(self, materia_id: int) -> int:
        """Elimina todas las evaluaciones de una materia y devuelve cuántas eran."""
        with self._candado:
            datos = self._leer()
            restantes = [item for item in datos if item.get("materia_id") != materia_id]
            borradas = len(datos) - len(restantes)
            if borradas:
                self._escribir(restantes)
            return borradas

    def eliminar_huerfanas(self, ids_validos: set[int]) -> int:
        """Elimina las evaluaciones cuya materia ya no existe y devuelve cuántas eran."""
        with self._candado:
            datos = self._leer()
            restantes = [item for item in datos if item.get("materia_id") in ids_validos]
            borradas = len(datos) - len(restantes)
            if borradas:
                self._escribir(restantes)
            return borradas
