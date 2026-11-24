"""Repositorio de materias: guarda y lee las materias en un archivo JSON."""
import json
import threading
from pathlib import Path

from app.Componentes.Materia import Materia
from app.errores import ErrorPersistencia
from app.persistencia.base_datos import DIRECTORIO_DATOS


class MateriaRepositorio:
    """Acceso a los datos de las materias (crear, consultar, actualizar y eliminar) en JSON.

    Usa un candado para que dos hilos no escriban el archivo al mismo tiempo, y escribe en
    un archivo temporal que luego reemplaza al original para no dejarlo a medias.
    """

    def __init__(self, ruta: str | Path | None = None):
        """Prepara la ruta del JSON y el candado de escritura.

        Args:
            ruta (str | Path | None): ruta del archivo JSON. Si es None se usa
                data/materias.json dentro del proyecto. La carpeta se crea si no existe.
        """
        self._ruta = Path(ruta) if ruta else DIRECTORIO_DATOS / "materias.json"
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        self._candado = threading.Lock()

    def _leer(self) -> list[dict]:
        """Lee el contenido completo del archivo JSON.

        Returns:
            list[dict]: lista de materias como diccionarios (vacía si el archivo no existe).

        Raises:
            ErrorPersistencia: si el archivo existe pero no tiene un JSON válido.
        """
        if not self._ruta.exists():
            return []
        try:
            with open(self._ruta, "r", encoding="utf-8") as archivo:
                return json.load(archivo)
        except json.JSONDecodeError as error:
            raise ErrorPersistencia(f"El archivo {self._ruta.name} está dañado.") from error

    def _escribir(self, datos: list[dict]) -> None:
        """Guarda la lista completa de materias en el archivo JSON.

        Args:
            datos (list[dict]): materias como diccionarios, listas para serializarse.
        """
        temporal = self._ruta.with_suffix(".tmp")
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=4)
        temporal.replace(self._ruta)

    def listar(self) -> list[Materia]:
        """Entrega todas las materias guardadas.

        Returns:
            list[Materia]: las materias, en el orden en que se crearon.

        Raises:
            ErrorPersistencia: si el archivo JSON está dañado.
        """
        with self._candado:
            return [Materia.desde_dict(diccionario) for diccionario in self._leer()]

    def obtener(self, materia_id: int) -> Materia | None:
        """Busca una materia por su id.

        Args:
            materia_id (int): id de la materia buscada.

        Returns:
            Materia | None: la materia, o None si no existe.
        """
        for materia in self.listar():
            if materia.id == materia_id:
                return materia
        return None

    def crear(self, materia: Materia) -> Materia:
        """Guarda una materia nueva y le asigna el siguiente id disponible.

        Args:
            materia (Materia): la materia a guardar (su id se ignora y se reemplaza).

        Returns:
            Materia: la misma materia, ya con su id asignado.
        """
        with self._candado:
            datos = self._leer()
            materia.id = max((item["id"] for item in datos), default=0) + 1
            datos.append(materia.a_dict())
            self._escribir(datos)
        return materia

    def actualizar(self, materia: Materia) -> Materia:
        """Reemplaza los datos de una materia existente (se identifica por su id).

        Args:
            materia (Materia): la materia con los datos nuevos y el id de la que se modifica.

        Returns:
            Materia: la materia recibida.
        """
        with self._candado:
            datos = self._leer()
            for indice, existente in enumerate(datos):
                if existente["id"] == materia.id:
                    datos[indice] = materia.a_dict()
                    break
            self._escribir(datos)
        return materia

    def eliminar(self, materia_id: int) -> bool:
        """Elimina una materia por su id.

        Args:
            materia_id (int): id de la materia a eliminar.

        Returns:
            bool: True si se eliminó, False si no existía.
        """
        with self._candado:
            datos = self._leer()
            restantes = [item for item in datos if item["id"] != materia_id]
            if len(restantes) == len(datos):
                return False
            self._escribir(restantes)
            return True
