"""Importador y restaurador de respaldos JSON generados por Univopus."""
import json

from app.errores import ValidacionError


def importar_respaldo_json(contenido: bytes, materias_servicio, tareas_servicio) -> dict:
    """Restaura materias y tareas desde un archivo JSON exportado por Univopus.

    Si una materia con el mismo nombre ya existe, se reutiliza sin duplicarla.
    Si una tarea con el mismo título y fecha límite ya existe en esa materia, se omite.

    Args:
        contenido (bytes): contenido crudo del archivo JSON subido.
        materias_servicio (MateriaServicio): servicio de materias para validar y crear.
        tareas_servicio (TareaServicio): servicio de tareas para validar y crear.

    Returns:
        dict: resumen con llaves materias_creadas, materias_omitidas,
            tareas_creadas y tareas_omitidas.

    Raises:
        ValidacionError: si el archivo no es UTF-8/JSON válido o no cumple el esquema.
    """
    if not contenido:
        raise ValidacionError("El archivo de respaldo está vacío.")
    try:
        datos = json.loads(contenido.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValidacionError("El archivo seleccionado no es un JSON válido.") from error

    if not isinstance(datos, dict):
        raise ValidacionError("El respaldo JSON debe contener un objeto raíz válido.")

    lista_materias = datos.get("materias")
    lista_tareas = datos.get("tareas")
    if not isinstance(lista_materias, list) or not isinstance(lista_tareas, list):
        raise ValidacionError("El respaldo debe incluir las listas «materias» y «tareas».")

    existentes_por_nombre = {m.nombre.lower(): m for m in materias_servicio.listar()}
    mapa_ids: dict[int, int] = {}
    resumen = {
        "materias_creadas": 0,
        "materias_omitidas": 0,
        "tareas_creadas": 0,
        "tareas_omitidas": 0,
    }

    for item in lista_materias:
        if not isinstance(item, dict):
            raise ValidacionError("Cada elemento en «materias» debe ser un objeto JSON.")
        nombre = (item.get("nombre") or "").strip()
        if not nombre:
            raise ValidacionError("El respaldo contiene una materia sin nombre.")
        clave = nombre.lower()
        id_origen = item.get("id")

        if clave in existentes_por_nombre:
            materia_destino = existentes_por_nombre[clave]
            resumen["materias_omitidas"] += 1
        else:
            materia_destino = materias_servicio.crear(
                nombre=nombre,
                creditos=item.get("creditos", 0),
                info_tecnica=item.get("info_tecnica", ""),
                profesor_nombre=item.get("profesor_nombre", ""),
                profesor_correo=item.get("profesor_correo", ""),
            )
            existentes_por_nombre[clave] = materia_destino
            resumen["materias_creadas"] += 1

        if isinstance(id_origen, int) and materia_destino.id is not None:
            mapa_ids[id_origen] = materia_destino.id

    tareas_existentes = {
        (t.materia_id, t.titulo.lower(), t.fecha_limite.isoformat())
        for t in tareas_servicio.listar()
    }

    for item in lista_tareas:
        if not isinstance(item, dict):
            raise ValidacionError("Cada elemento en «tareas» debe ser un objeto JSON.")
        id_destino = mapa_ids.get(item.get("materia_id"))
        if id_destino is None:
            nombre_mat = (item.get("materia") or "").strip().lower()
            materia_match = existentes_por_nombre.get(nombre_mat)
            if materia_match is not None:
                id_destino = materia_match.id

        if id_destino is None:
            resumen["tareas_omitidas"] += 1
            continue

        titulo = (item.get("titulo") or "").strip()
        fecha_str = str(item.get("fecha_limite") or "")
        huella = (id_destino, titulo.lower(), fecha_str)
        if huella in tareas_existentes:
            resumen["tareas_omitidas"] += 1
            continue

        creada = tareas_servicio.crear(
            materia_id=id_destino,
            titulo=titulo,
            fecha_limite=fecha_str,
            descripcion=item.get("descripcion", ""),
            estado=item.get("estado", "pendiente"),
            dificultad=item.get("dificultad", "media"),
        )
        tareas_existentes.add((creada.materia_id, creada.titulo.lower(), creada.fecha_limite.isoformat()))
        resumen["tareas_creadas"] += 1

    return resumen