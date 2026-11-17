# Propuesta de Proyecto Final: StudyTrack

**Curso:** Programación Avanzada
**Tipo de proyecto:** Sistema de gestión (aplicación web local con Flask)
**Nombre provisional:** StudyTrack (gestor de tareas académicas por materia)

---

## 1. Ficha de la propuesta

**Problema.** Los estudiantes manejan varias materias con tareas, fechas y datos del curso dispersos (chats, notas, correos). Se pierden entregas y no existe una vista única de qué es urgente.

**Objetivo general.** Desarrollar una aplicación web local que centralice la información de las materias y la gestión de tareas académicas, priorizando por fecha límite, estado y dificultad.

**Usuarios esperados.** Estudiantes universitarios (usuario principal), con posibilidad de crecer a varios usuarios.

**Alcance.**

- Incluye: materias, tareas, vistas de pendientes y completadas, filtros, reportes y exportaciones, recordatorios automáticos.
- Extra, si hay tiempo: adjuntos por tarea (archivos, rutas, enlaces web).
- No incluye: despliegue en la nube, aplicación móvil, sincronización entre dispositivos.

---

## 2. Funcionalidades

| Prioridad | Funcionalidad |
|---|---|
| Núcleo | CRUD de **materias** (nombre, créditos, información técnica, datos del profesor) |
| Núcleo | CRUD de **tareas** por materia (título, descripción, fecha límite, estado, dificultad) |
| Núcleo | Vistas **Pendientes** y **Completadas**, con opción de marcar como completada |
| Núcleo | Filtros y orden (por materia, fecha, dificultad, estado) |
| Núcleo | Detección de tareas vencidas o próximas a vencer |
| Núcleo | Exportar e importar datos (JSON/CSV) |
| Extra | **Recursos** por tarea: archivo subido, ruta local o enlace web |
| Extra | Panel resumen (tareas por materia, porcentaje de avance) |

---

## 3. Modelo de datos (SQLAlchemy / SQLite)

- **Materia:** id, nombre, créditos, información técnica, nombre/correo/horario del profesor.
- **Tarea:** id, materia_id (FK), título, descripción, fecha_límite, estado (pendiente / en progreso / completada), dificultad (baja / media / alta), fecha_creación, fecha_completada.
- **Recurso** (extra): id, tarea_id (FK), tipo (archivo / ruta / enlace), valor.

Relaciones: Materia 1—N Tarea y Tarea 1—N Recurso. Si se desea separar al profesor, puede ser una entidad **Profesor** (1—N con Materia).

---

## 4. Arquitectura y patrones de diseño

Arquitectura en **capas**, con los siguientes patrones:

- **MVC / capas:** rutas Flask y plantillas HTML (vista/controlador), servicios (lógica de negocio), repositorios (acceso a datos) y modelos.
- **Repositorio:** `MateriaRepository` y `TareaRepository` encapsulan SQLAlchemy, de modo que la lógica de negocio no depende de la base de datos.
- **Strategy:** estrategias de ordenamiento o priorización (por fecha, por dificultad, urgencia combinada), intercambiables.
- **Factory (opcional):** creación de recursos según su tipo (archivo, ruta, enlace) con su validación propia.

**Justificación para el informe:** separación de responsabilidades, bajo acoplamiento y facilidad para probar (principios SOLID, en especial S, O y D).

---

## 5. Cumplimiento de los temas del curso (tabla preliminar)

| Tema | Cómo se evidencia |
|---|---|
| Python + POO | Clases de dominio, servicios y repositorios con responsabilidades claras |
| Git | Ramas por funcionalidad, commits pequeños y descriptivos, todos los integrantes con commits |
| SQLite + SQLAlchemy | Modelos Materia, Tarea y Recurso con relaciones y llaves foráneas |
| CRUD | Completo para materias y tareas, desde formularios web |
| Archivos | Importación/exportación CSV y JSON, archivo de configuración, adjuntos |
| Serialización | Respaldo y restauración en JSON de materias y tareas |
| Concurrencia | Hilo en segundo plano que revisa fechas límite y marca tareas vencidas o genera recordatorios; opcionalmente `ThreadPoolExecutor` para validar enlaces web y cola productor-consumidor para exportaciones. Cada hilo debe usar su propia sesión de SQLAlchemy |
| Cliente-servidor | El navegador es el cliente y Flask el servidor en `localhost`. Se documentan rutas, métodos HTTP (GET/POST), códigos de respuesta y el ciclo solicitud-respuesta |
| Flask | Rutas, formularios con validación, plantillas Jinja2 |
| Agentes de IA | Bitácora desde el inicio: herramienta, prompts, qué se aceptó, qué se corrigió y cómo se verificó |
| Pruebas | `tests/` con pytest para servicios y repositorios, más pruebas de rutas |
| Documentación | README.md profesional y `documentation/project_report.pdf` |

---

## 6. Estructura sugerida del repositorio

```
studytrack/
├── app/
│   ├── components/      (modelos: Materia, Tarea, Recurso)
│   ├── business_logic/  (servicios, estrategias)
│   ├── persistence/     (repositorios, configuración de BD)
│   ├── utilities/       (concurrencia, importar/exportar)
│   └── interface/       (rutas Flask, templates, static)
├── data/
│   ├── input/
│   └── output/
├── documentation/
│   ├── project_report.pdf
│   └── evidence/
├── tests/
├── requirements.txt
├── README.md            (único .md en la raíz)
└── main.py
```

---

## 7. Entregas y evaluación

- **Fase 1 (miércoles 18 de noviembre de 2026):** exponer problema, alcance, funcionalidades, modelo de datos y arquitectura, con la tabla de cumplimiento preliminar.
- **Fase 2 (25 y 26 de noviembre de 2026):** repositorio completo en Classroom 50, demostración, evidencias y sustentación de máximo 10 minutos.
- **Evaluación (50 puntos):** 30 por el producto entregado y 20 por la sustentación técnica. Todos los integrantes deben poder explicar el código completo, incluida la parte hecha con apoyo de IA.

---

## 8. Plan de trabajo sugerido

1. Repositorio y estructura, modelos y base de datos.
2. CRUD de materias y tareas con vistas de pendientes y completadas.
3. Filtros, estrategias de orden, exportar/importar JSON/CSV.
4. Hilo en segundo plano y pruebas.
5. README, informe y capturas (no dejarlos para el final).
6. Extra: recursos adjuntos, solo si el núcleo ya está estable.

**Recomendaciones:**

- Presentar los adjuntos explícitamente como "mejora futura" en la Fase 1 para no comprometerse de más.
- Recordar que en la raíz del repositorio solo puede haber un archivo `.md`: el `README.md`. Este documento no debe subirse a la raíz.
