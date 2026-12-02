# Univopus

Aplicación desarrollada en Python para centralizar la gestión de materias, tareas y notas académicas. Cuenta con una **interfaz web** (con modo claro/oscuro), una **interfaz de escritorio** en Tkinter, una **API REST** para la comunicación entre clientes, un **monitor concurrente** de vencimientos en segundo plano, calendario mensual, y exportación/importación de respaldos.

> **Importante:** Las funciones de integración con el sistema operativo (inicio automático, `systemd` y scripts de `Linux/`) fueron probadas en la distribución Linux CachyOS. Aunque deberían funcionar en otras distribuciones basadas en FHS, no están adaptadas al ecosistema Windows ni a sistemas declarativos como NixOS. La aplicación web, la API, la GUI y la suite de pruebas funcionan de forma multiplataforma.

---

## Tabla de contenido

- [Problema que resuelve](#problema-que-resuelve)
- [Objetivo general](#objetivo-general)
- [Funcionalidades principales](#funcionalidades-principales)
- [Tecnologías utilizadas](#tecnologías-utilizadas)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Instalación](#instalación)
- [Ejecución](#ejecución)
  - [Servidor web en desarrollo](#1-servidor-web-en-desarrollo)
  - [Servidor para ejecución normal o en segundo plano](#2-servidor-para-ejecución-normal-o-en-segundo-plano)
  - [Interfaz de escritorio](#3-interfaz-de-escritorio)
- [Ejecución de pruebas](#ejecución-de-pruebas)
- [Rutas principales de la aplicación web](#rutas-principales-de-la-aplicación-web)
- [API REST](#api-rest)
- [Estado actual y mejoras futuras](#estado-actual-y-mejoras-futuras)
- [Licencias de las dependencias](#licencias-de-las-dependencias)
- [Modo de depuración (Debug)](#modo-de-depuración-debug)
- [Implementación en Linux](#implementación-en-linux)
  - [Archivos disponibles](#archivos-disponibles)
  - [Ejecución manual del backend](#1-ejecución-manual-del-backend)
  - [Inicio automático con systemd](#2-inicio-automático-en-segundo-plano-con-systemd)
  - [Inicio de la interfaz gráfica](#3-inicio-de-la-interfaz-gráfica)
  - [Detener el proceso](#4-detener-el-proceso)
- [Acceso remoto mediante Tailscale](#acceso-remoto-mediante-tailscale)
- [Administración de servicios en Linux](#administración-de-servicios-en-linux)
  - [Comandos disponibles](#comandos-disponibles)
  - [Funcionamiento general](#funcionamiento-general)
  - [Consideraciones y precauciones](#consideraciones-y-precauciones)

---

## Problema que resuelve

Los estudiantes universitarios suelen manejar entregas, fechas límite, apuntes, criterios de evaluación y datos de contacto docente en múltiples canales dispersos (chats, correos y notas sueltas). Esto dificulta identificar qué entregas son urgentes y aumenta el riesgo de incumplir plazos.

## Objetivo general

Proveer una solución organizada y verificable que centralice la información de cada materia, sus notas académicas y el ciclo de vida de sus tareas, priorizando los vencimientos en tiempo real y permitiendo respaldos portables y restaurables.

## Funcionalidades principales

- **Panel de inicio y resumen operativo:** contadores de tareas pendientes, en progreso, vencidas y completadas, junto con las entregas más próximas a vencer.
- **CRUD de materias e integridad automática:** registro, consulta, edición y eliminación en cascada (con sus tareas asociadas) de materias, créditos, información técnica y datos del docente. Incluye purga automática de tareas huérfanas entre `materias.json` y `tareas.db` para evitar inconsistencias o reutilización indebida de identificadores.
- **CRUD y tablero de tareas con patrón Strategy:** creación, edición, filtrado por materia, ordenamiento configurable (**fecha límite**, **dificultad** o **urgencia combinada**) y transición de estados (`pendiente`, `en_progreso`, `completada`), con cálculo automático de plazos y fechas de finalización.
- **Calendario mensual (`/calendario/`):** cuadrícula semanal con las tareas ubicadas en su fecha límite, navegación entre meses y enlace directo para registrar una tarea con la fecha preseleccionada.
- **Notas académicas (`/notas/`):** módulo CRUD de apuntes persistidos en `data/notas.json` (con `threading.Lock` y escritura atómica), filtro por materia y desvinculación automática a *General* cuando se elimina su materia asociada.
- **Monitor concurrente sincronizado en segundo plano:** hilo demonio (`MonitorTareas-BG`) que revisa periódicamente entregas vencidas o próximas a vencer, se actualiza al instante tras operaciones CRUD, persiste `data/alertas.json` con protección `threading.Lock` y expone `GET /api/alertas`.
- **API REST:** endpoints JSON para consultar el estado del servidor, obtener resúmenes, administrar materias y tareas, cambiar estados y solicitar una revisión inmediata del monitor.
- **Interfaz web y modo oscuro:** acceso desde el navegador mediante Flask, con plantillas Jinja2, hoja de estilos responsiva `estilo.css` y cambio de tema claro/oscuro persistente en `localStorage`.
- **Interfaz de escritorio:** aplicación desarrollada con Tkinter que consume la API REST para mostrar el resumen, administrar materias y tareas, consultar el tablero y descargar reportes. La interfaz de escritorio necesita que el backend esté iniciado.
- **Exportación e importación de datos:** descarga de respaldo completo en **JSON**, reporte tabular de tareas en **CSV** (compatible con Excel) y paquete comprimido **ZIP** (`ExportadorZIP` mediante patrón Strategy), conservando copia local en `data/output/`, además de **importación/restauración desde JSON** evitando duplicados.
- **Validaciones y manejo controlado de errores:** mensajes claros ante entradas inválidas, nombres duplicados, recursos inexistentes (`NoEncontrado`), archivos JSON dañados (`ErrorPersistencia`) o formatos de exportación no soportados.

## Tecnologías utilizadas

| Componente | Tecnología y versión | Uso en el sistema |
| :--- | :--- | :--- |
| Lenguaje | Python 3.14.3 | Lógica de dominio, servicios, concurrencia, API y pruebas |
| Framework web | Flask 3.1.3 (Jinja2 3.1.6, Werkzeug 3.1.9) | Rutas HTTP, Blueprints, plantillas HTML y API JSON |
| Interfaz de escritorio | Tkinter (`tkinter` y `ttk`, biblioteca estándar) | Ventana de escritorio y pantallas de Univopus |
| Comunicación entre GUI y backend | API REST sobre HTTP; `urllib` y `json` (biblioteca estándar) | Peticiones y respuestas JSON entre la interfaz de escritorio y Flask |
| ORM y base de datos | SQLAlchemy 2.1.9 + SQLite | Persistencia relacional de tareas (`data/tareas.db`) |
| Serialización, archivos y compresión | `json`, `csv`, `zipfile`, `calendar` (biblioteca estándar) | Persistencia de materias/notas/alertas, calendario, exportación CSV/JSON/ZIP e importación JSON |
| Concurrencia | `threading` (`Thread`, `Lock`, `Event`) | Monitor de vencimientos en segundo plano y control de condiciones de carrera |
| Pruebas | pytest 9.2.0 | Suite de 20 pruebas unitarias, de concurrencia e integración HTTP |

> **Nota:** Tkinter, `urllib`, `zipfile` y `calendar` forman parte de la biblioteca estándar de Python, por lo que no se instalan mediante `requirements.txt` por separado. La disponibilidad de Tkinter depende de que la instalación de Python del sistema incluya sus componentes gráficos.

## Estructura del proyecto

La siguiente estructura refleja la organización del repositorio, incluyendo el backend, la interfaz web, la interfaz de escritorio, la API y los archivos de ejecución para Linux:

```text
.
├── .venv/                              # Entorno virtual local de Python (si existe)
├── app/
│   ├── Componentes/                    # Entidades de dominio (Materia, Tarea, Nota)
│   ├── Interfaz/
│   │   ├── static/                     # Hojas de estilo CSS (claro/oscuro) y recursos estáticos
│   │   ├── templates/                  # Plantillas HTML de Jinja2 (incluye calendario, notas y error)
│   │   ├── rutas_api.py                # Endpoints JSON de la API REST
│   │   ├── rutas_calendario.py         # Rutas del calendario mensual de entregas
│   │   ├── rutas_exportacion.py        # Rutas de descarga CSV/JSON/ZIP e importación JSON
│   │   ├── rutas_inicio.py             # Inicio web y consulta de alertas
│   │   ├── rutas_materias.py           # Rutas web para materias
│   │   ├── rutas_notas.py              # Rutas web CRUD para notas académicas
│   │   └── rutas_tareas.py             # Rutas web para tareas y tablero con Strategy
│   ├── logica_negocio/                 # Servicios, validaciones y estrategias de ordenamiento
│   ├── persistencia/                   # Configuración SQLAlchemy y repositorios (SQLite y JSON)
│   ├── utilidades/                     # Monitor concurrente, exportadores (Strategy) e importador JSON
│   ├── __init__.py                     # Application Factory e inyección de dependencias
│   └── errores.py                      # Jerarquía de excepciones del dominio
├── data/
│   ├── output/                         # Archivos generados por las exportaciones (CSV, JSON, ZIP)
│   ├── alertas.json                    # Alertas generadas por el monitor (si existe)
│   ├── materias.json                   # Persistencia de materias
│   ├── notas.json                      # Persistencia de notas académicas
│   └── tareas.db                       # Base de datos SQLite
├── documentation/
│   ├── borradores/                     # Borradores y propuestas del proyecto
│   ├── evidence/                       # Capturas y evidencias de ejecución y pruebas
│   └── project_report.pdf              # Informe técnico-académico
├── gui/
│   ├── vistas/                         # Pantallas de la interfaz de escritorio
│   │   ├── vista_base.py
│   │   ├── vista_descargas.py
│   │   ├── vista_estado_tareas.py
│   │   ├── vista_inicio.py
│   │   ├── vista_materias.py
│   │   └── vista_registrar_tarea.py
│   ├── cliente_api.py                  # Cliente HTTP que consume la API REST
│   ├── constantes.py                   # Configuración compartida de la GUI
│   └── ventana_principal.py            # Ventana principal de Tkinter
├── Linux/
│   ├── interfaz.desktop                # Acceso de inicio desde el entorno gráfico
│   ├── proyecto.service                # Servicio de usuario de systemd
│   ├── Univopus_gui.sh                 # Inicia el servicio si hace falta y abre la GUI
│   ├── Univopus_iniciar.sh             # Script de inicio del servidor
│   ├── instalar.sh                     # Script para el manejo de los procesos y demonios
│   └── univopus.jpg                    # Imagen para el gestor de aplicaciones
├── tests/
│   ├── conftest.py                     # Configuración y fixtures aislados de pruebas
│   ├── test_concurrencia_y_exportacion.py
│   ├── test_rutas.py
│   └── test_servicios.py
├── .gitignore
├── LICENCE
├── backend.py                          # Punto de entrada del servidor sin modo debug
├── main.py                             # Punto de entrada del servidor para desarrollo
├── main_gui.py                         # Punto de entrada de la interfaz de escritorio
├── README.md
└── requirements.txt                    # Dependencias fijadas
```

> **Nota:** los archivos dentro de `data/` se generan automáticamente durante la ejecución. La carpeta `.venv/` corresponde al entorno virtual local y no se versiona en el repositorio.

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/prog-avanzada-2026/programacion-avanzada-proyecto-final-programacion-avanzada-group-2.git
cd programacion-avanzada-proyecto-final-programacion-avanzada-group-2
```

### 2. Crear y activar el entorno virtual

Ejecuta los comandos correspondientes al sistema operativo.

**Windows (PowerShell o CMD):**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar las dependencias

Con el entorno virtual activado:

```bash
pip install -r requirements.txt
```

## Ejecución

Univopus cuenta con puntos de entrada separados para el servidor web en desarrollo, el servidor destinado a funcionar sin modo debug y la interfaz de escritorio.

### 1. Servidor web en desarrollo

Inicia el servidor Flask para trabajar en el proyecto:

```bash
python main.py
```

Abre el navegador en:

```text
http://127.0.0.1:5000
```

Este punto de entrada utiliza el modo debug y el recargador de Flask para facilitar el desarrollo. El monitor se inicia desde el proceso que atiende las peticiones, evitando que el recargador lo inicialice dos veces.

### 2. Servidor para ejecución normal o en segundo plano

Para iniciar el backend sin modo debug y con el monitor concurrente activo, ejecuta:

```bash
python backend.py
```

Este punto de entrada utiliza `create_app(iniciar_monitor=True)`, registra la detención del monitor al cerrar el proceso y ejecuta Flask con `debug=False`. El puerto predeterminado es `5000` y puede cambiarse mediante la variable de entorno `UNIVOPUS_PUERTO`.

La interfaz web estará disponible en `http://127.0.0.1:5000`, salvo que se haya configurado otro puerto.

Los archivos `data/tareas.db`, `data/materias.json`, `data/notas.json` y `data/alertas.json` se generan o actualizan automáticamente durante la ejecución.

### 3. Interfaz de escritorio

La interfaz de escritorio se ejecuta por separado y consume el backend mediante la API REST. Primero debe estar iniciado el servidor con `main.py` o `backend.py`. Después, abre otra terminal, activa el mismo entorno virtual y ejecuta:

```bash
python main_gui.py
```

La ventana se conecta por defecto a:

```text
http://127.0.0.1:5000
```

Para conectar la GUI a otra dirección, puede configurarse la variable de entorno `UNIVOPUS_DIRECCION` antes de iniciar `main_gui.py`.

> **Importante:** `main_gui.py` abre la ventana de escritorio, pero no inicia por sí mismo el servidor Flask. Si el backend no está activo o la dirección configurada no es correcta, la interfaz no podrá consultar ni modificar los datos.

## Ejecución de pruebas

Para ejecutar la suite completa de **20 pruebas automatizadas**:

```bash
python -m pytest -v
```

*(En carpetas sincronizadas con OneDrive en Windows, puede ejecutarse con `python -m pytest -v -p no:cacheprovider` para evitar advertencias de caché).*

El proyecto cuenta con pruebas unitarias de servicios e integridad referencial, estrategias de ordenamiento, concurrencia con `Lock` y `ThreadPoolExecutor`, exportación CSV/JSON/ZIP, importación JSON, rutas web (calendario, notas, errores controlados) y API de alertas. Las capturas de ejecución se encuentran en `documentation/evidence/`.

## Rutas principales de la aplicación web

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/` | Panel de inicio, contadores, tareas próximas y estado del monitor concurrente |
| `GET` | `/api/alertas` | Respuesta JSON con el último reporte generado por `MonitorTareas-BG` |
| `POST` | `/monitor/actualizar` | Fuerza un ciclo inmediato de revisión de vencimientos desde la interfaz web |
| `GET` | `/materias/` | Listado de materias |
| `GET` / `POST` | `/materias/nueva` | Registro de una nueva materia con validación de unicidad y créditos |
| `GET` | `/materias/<id>` | Detalle de una materia y sus tareas asociadas |
| `GET` / `POST` | `/materias/<id>/editar` | Consulta y edición de una materia |
| `POST` | `/materias/<id>/eliminar` | Eliminación en cascada de una materia, sus tareas y refresco del monitor |
| `GET` / `POST` | `/tareas/nueva` | Registro de una tarea asociada a una materia existente (acepta `?materia=` y `?fecha=`) |
| `GET` | `/tareas/estado` | Tablero por columnas con filtro `?materia=` y orden Strategy `?orden=fecha\|dificultad\|urgencia` |
| `GET` / `POST` | `/tareas/<id>/editar` | Consulta y edición de una tarea |
| `POST` | `/tareas/<id>/estado` | Cambio del estado de una tarea |
| `POST` | `/tareas/<id>/eliminar` | Eliminación de una tarea |
| `GET` | `/calendario/` | Vista de calendario mensual de tareas (acepta `?anio=` y `?mes=`) |
| `GET` | `/notas/` | Listado de notas académicas con filtro opcional `?materia=` |
| `GET` / `POST` | `/notas/nueva` | Creación de una nota académica (general o asociada a una materia) |
| `GET` / `POST` | `/notas/<id>/editar` | Edición de una nota existente |
| `POST` | `/notas/<id>/eliminar` | Eliminación de una nota |
| `GET` | `/descargas/` | Panel de exportación y formulario de restauración desde JSON |
| `GET` | `/descargas/json` | Descarga de respaldo completo en JSON (y copia en `data/output/`) |
| `GET` | `/descargas/csv` | Descarga de reporte tabular de tareas en CSV (y copia en `data/output/`) |
| `GET` | `/descargas/zip` | Descarga de paquete ZIP con JSON, CSV y resumen (y copia en `data/output/`) |
| `POST` | `/descargas/importar` | Restauración de materias y tareas desde un archivo JSON sin duplicar registros |

## API REST

La API REST permite que otros clientes, como la interfaz de escritorio de Tkinter, se comuniquen con Univopus mediante peticiones HTTP y respuestas JSON. Sus rutas se agrupan bajo el prefijo `/api`.

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/api/salud` | Comprueba que el servidor está disponible |
| `GET` | `/api/alertas` | Devuelve el estado y el último reporte del monitor concurrente |
| `POST` | `/api/monitor/actualizar` | Ejecuta inmediatamente un ciclo de revisión del monitor |
| `GET` | `/api/resumen` | Devuelve contadores y tareas próximas a vencer |
| `GET` | `/api/materias` | Lista todas las materias |
| `POST` | `/api/materias` | Crea una materia |
| `PUT` | `/api/materias/<materia_id>` | Actualiza una materia existente |
| `DELETE` | `/api/materias/<materia_id>` | Elimina una materia y sus tareas asociadas |
| `GET` | `/api/tareas` | Lista tareas; admite filtros opcionales `?materia=ID` y `?estado=ESTADO` |
| `POST` | `/api/tareas` | Crea una tarea |
| `PUT` | `/api/tareas/<tarea_id>` | Actualiza una tarea existente |
| `POST` | `/api/tareas/<tarea_id>/estado` | Cambia el estado de una tarea |
| `DELETE` | `/api/tareas/<tarea_id>` | Elimina una tarea |

Las rutas de la API devuelven datos JSON. De forma general, los errores de negocio se responden con código HTTP `400` y los recursos inexistentes con código `404`.

> **Nota técnica:** `/api/alertas` se encuentra definido junto a las rutas de inicio y monitor (`rutas_inicio.py`); las demás rutas de la API REST se agrupan en `rutas_api.py`. Ambos Blueprints se registran automáticamente desde `create_app()`.

## Estado actual y mejoras futuras

- **Versión actual (`v1.0`):** producto final completo y verificado con CRUD de materias, tareas y notas; persistencia híbrida (SQLite + JSON) con purga automática de tareas huérfanas; monitor concurrente sincronizado en tiempo real; tablero con ordenamiento por patrón Strategy; calendario mensual; modo oscuro persistente; exportación CSV/JSON/ZIP e importación JSON; API REST; interfaz web y de escritorio (Tkinter); integración con servicios en Linux y **20 pruebas automatizadas aprobadas**.
- **Mejoras previstas para versiones posteriores:**
  - Gestión de recursos adjuntos o enlaces web por tarea.
  - Respaldo automático programado en segundo plano.
  - Soporte multiusuario con autenticación.
  - Integración de vistas de calendario y notas en la interfaz de escritorio Tkinter y empaquetado como ejecutable.

## Licencias de las dependencias

Se utilizó `pip-licenses` para consultar las licencias de las bibliotecas utilizadas en el proyecto.

| Nombre | Versión | Licencia |
| :--- | :--- | :--- |
| Flask | 3.1.3 | BSD-3-Clause |
| Jinja2 | 3.1.6 | BSD License |
| MarkupSafe | 3.0.4 | BSD-3-Clause |
| Pygments | 2.21.0 | BSD-2-Clause |
| SQLAlchemy | 2.1.9 | MIT |
| Werkzeug | 3.1.9 | BSD-3-Clause |
| blinker | 1.9.0 | MIT License |
| click | 8.5.1 | BSD-3-Clause |
| iniconfig | 2.3.1 | MIT |
| itsdangerous | 2.2.0 | BSD License |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pluggy | 1.7.0 | MIT |
| pytest | 9.2.0 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |

---

## Modo de depuración (Debug)

Univopus utiliza configuraciones diferentes según el tipo de ejecución:

| Configuración | `main.py` (Desarrollo) | `backend.py` (Ejecución normal) |
| :--- | :--- | :--- |
| `debug` | `True` (controlable con `FLASK_DEBUG`) | `False` |
| Recargador automático | Activado por Flask en modo debug | Desactivado |
| Monitor de tareas | Se inicia en el proceso que atiende las peticiones | Se inicia al crear la aplicación |

### ¿Para qué sirve?

- **Debug activado:** muestra errores detallados y habilita el depurador de Flask, facilitando la identificación de problemas durante el desarrollo.
- **Debug desactivado:** evita exponer detalles internos mediante el depurador interactivo y es la configuración adecuada para ejecutar el backend en segundo plano.
- **Control del recargador:** el recargador puede iniciar un proceso adicional. En `main.py`, el arranque del monitor se condiciona al proceso que atiende las peticiones para evitar inicializar el hilo de monitoreo dos veces.
- **Separación de responsabilidades:** `main.py` se utiliza para desarrollar y `backend.py` para ejecutar el servidor sin modo debug. `main_gui.py` abre la ventana de escritorio y necesita que el backend ya esté funcionando.

**Importante:** no se debe habilitar el depurador interactivo de Flask en servicios de producción ni en servidores expuestos a Internet. Para el servicio de Linux se recomienda ejecutar `backend.py` con `debug=False`.

---

# Implementación en Linux

Dentro del repositorio se encuentra la carpeta `Linux/`, que contiene los archivos preparados para iniciar Univopus manualmente, ejecutar el backend en segundo plano y abrir la interfaz de escritorio.

> **Recomendación:** para mantener disponible la versión web y la API, utiliza preferentemente el servicio de usuario de **systemd** (`proyecto.service`) ejecutando `backend.py` sin modo debug. Para abrir la interfaz gráfica, utiliza `Univopus_gui.sh`. El archivo `.desktop` debe apuntar al script de inicio gráfico cuando se quiera abrir la ventana de escritorio.

## Archivos disponibles

| Archivo | Función |
| :--- | :--- |
| `proyecto.service` | Configura el inicio y la ejecución del backend como servicio de usuario de systemd. |
| `Univopus_iniciar.sh` | Script de inicio del servidor. Debe activar el entorno virtual y ejecutar `backend.py` para el arranque sin debug. |
| `Univopus_gui.sh` | Abre la interfaz de escritorio y, si encuentra el servicio de usuario instalado pero detenido, intenta iniciarlo antes de abrir la GUI. |
| `interfaz.desktop` | Archivo de entrada para iniciar la aplicación desde un entorno gráfico. Debe apuntar a `Univopus_gui.sh` si se desea abrir la interfaz de escritorio. |
| `instalar.sh` | Script para instalarcion automatica de archivos de autoinicio y demonios, ademas de administración de los mismos |


Antes de configurar el inicio automático, revisa las rutas dentro de los archivos. Si el proyecto se encuentra en una ubicación diferente, actualiza las rutas correspondientes.

> **Verificación de configuración:** en la copia del proyecto que se revisó, `Univopus_iniciar.sh` terminaba ejecutando `python main.py`. Para que `proyecto.service` utilice el arranque sin modo debug descrito en esta sección, la última línea del script debe ser `python backend.py`. Si ya actualizaste ese script, no necesitas realizar ningún cambio adicional.

## 1. Ejecución manual del backend

El archivo `Univopus_iniciar.sh` puede ubicarse dentro de la carpeta `Linux/` del proyecto. Antes de ejecutarlo, comprueba que:

- La ruta del proyecto y la ruta del entorno virtual sean correctas.
- El script active el entorno virtual del proyecto.
- La última instrucción ejecute `python backend.py` para iniciar el servidor sin modo debug.

Para ejecutarlo desde una terminal:

1. Entra en la carpeta donde se encuentra el script.
2. Dale permisos de ejecución:

   ```bash
   chmod +x Univopus_iniciar.sh
   ```

3. Ejecuta el script:

   ```bash
   ./Univopus_iniciar.sh
   ```

> **Importante:** el permiso correcto para conceder ejecución es `chmod +x`. El parámetro `-x` (sin el signo `+`) elimina el permiso de ejecución. El script debe ejecutar `backend.py` si se va a utilizar como punto de entrada para el servicio de segundo plano.

## 2. Inicio automático en segundo plano con systemd

El archivo `proyecto.service` permite iniciar Univopus automáticamente como un servicio de usuario y mantener el backend ejecutándose en segundo plano.

### Configurar el servicio

1. Abre `Linux/proyecto.service`.
2. Comprueba y, si es necesario, modifica estas propiedades:
   - **`ExecStart`:** ruta completa al script `.sh` que se ejecutará.
   - **`WorkingDirectory`:** ruta absoluta de la carpeta raíz del proyecto.
3. Copia el archivo `proyecto.service` al directorio de servicios de usuario:

   ```bash
   mkdir -p ~/.config/systemd/user
   cp Linux/proyecto.service ~/.config/systemd/user/
   ```

   Si el archivo se encuentra en otra ubicación, ajusta la ruta del comando `cp`.

### Activar el servicio

Después de copiar y configurar el archivo, ejecuta:

```bash
systemctl --user daemon-reload
systemctl --user enable --now proyecto.service
```

Estos comandos recargan la configuración de systemd y habilitan e inician el servicio.

### Comandos útiles para administrar el servicio

| Acción | Comando |
| :--- | :--- |
| Consultar el estado | `systemctl --user status proyecto.service` |
| Ver los registros en vivo | `journalctl --user -u proyecto.service -f` |
| Detener el servicio | `systemctl --user stop proyecto.service` |
| Desactivar el inicio automático | `systemctl --user disable proyecto.service` |
| Detener y desactivar el inicio automático | `systemctl --user disable --now proyecto.service` |
| Reiniciar el servicio | `systemctl --user restart proyecto.service` |

> **Importante:** el servicio depende de que las rutas `ExecStart` y `WorkingDirectory` sean correctas. Además, el script `.sh` indicado en `ExecStart` debe tener permisos de ejecución y debe iniciar `backend.py`, no el punto de entrada de desarrollo. Si modificas el archivo `.service`, vuelve a ejecutar `systemctl --user daemon-reload`.

## 3. Inicio de la interfaz gráfica

El archivo `Univopus_gui.sh` está destinado a abrir la interfaz de escritorio. El script busca la carpeta raíz del proyecto, comprueba si el servicio `proyecto.service` está instalado y, si está detenido, intenta iniciarlo. Después activa el entorno virtual (si está disponible) y ejecuta `main_gui.py`.

Para ejecutarlo manualmente:

```bash
chmod +x Linux/Univopus_gui.sh
./Linux/Univopus_gui.sh
```

Para configurar el inicio desde el entorno gráfico, copia `interfaz.desktop` al directorio de inicio automático de la sesión:

```bash
mkdir -p ~/.config/autostart
cp Linux/interfaz.desktop ~/.config/autostart/
```

Antes de copiarlo, revisa su contenido:

- La clave habitual para iniciar una aplicación en un archivo `.desktop` es `Exec`.
- `Exec` debe contener la ruta absoluta a `Linux/Univopus_gui.sh` si se desea abrir la ventana de escritorio.
- Si la configuración actual contiene `Exec-once`, sustitúyela por `Exec`: `Exec-once` no es una clave estándar de los archivos `.desktop` y puede no ser reconocida por GNOME, KDE o XFCE.
- Comprueba que la ruta al script sea correcta y que tenga permisos de ejecución.

**Consideración sobre el funcionamiento:** la ventana de escritorio es un cliente del backend. Cerrar la ventana no debería detener el servicio `proyecto.service`; el backend puede permanecer activo en segundo plano para atender la interfaz web y las peticiones de la API.

## 4. Detener el proceso

La forma recomendada de detener Univopus depende de cómo se haya iniciado.

### Si se inició mediante systemd

Utiliza:

```bash
systemctl --user stop proyecto.service
```

Para impedir que vuelva a iniciarse automáticamente en la siguiente sesión:

```bash
systemctl --user disable proyecto.service
```

También puedes detenerlo y desactivar el inicio automático en un solo comando:

```bash
systemctl --user disable --now proyecto.service
```

### Si se inició manualmente y necesitas localizar el proceso por puerto

Si el proyecto se inició directamente mediante el script o con `python backend.py` / `python main.py`, puedes identificar el proceso que está escuchando en el puerto `5000`:

```bash
sudo ss -lptn 'sport = :5000'
```

El puerto `5000` puede cambiar según la configuración del servidor. La salida será similar a esta:

```text
Netid  State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
tcp    LISTEN  0       128     127.0.0.1:5000      0.0.0.0:*           users:(("python",pid=12345,fd=3))
```

En este ejemplo, `12345` es el PID del proceso. El PID real será diferente en cada ejecución. Para finalizar ese proceso, sustituye el número por el PID que aparezca en tu terminal:

```bash
sudo kill 12345
```

> **Nota:** si el proceso está administrado por systemd, es mejor detenerlo con `systemctl` en lugar de finalizarlo directamente mediante su PID.

---

# Acceso remoto mediante Tailscale

Univopus también puede ponerse a disposición de otros dispositivos mediante **Tailscale**. Esta alternativa permite acceder al servidor que se ejecuta localmente desde otros dispositivos, utilizando la red de Tailscale y, en este caso, Tailscale Funnel para publicar el puerto del servicio.

## Configuración inicial

Los siguientes comandos corresponden a distribuciones basadas en Arch Linux que utilizan `pacman`.

1. Instalar Tailscale:

   ```bash
   sudo pacman -S tailscale
   ```

2. Habilitar e iniciar el servicio de Tailscale:

   ```bash
   sudo systemctl enable --now tailscaled
   ```

3. Vincular el dispositivo a la red de Tailscale:

   ```bash
   tailscale up
   ```

4. Publicar el puerto `5000` mediante Tailscale Funnel:

   ```bash
   tailscale funnel -bg 5000
   ```

   Este comando configura el acceso al servicio que escucha en el puerto `5000`.

## Enlace de acceso

El enlace registrado para acceder a la aplicación es:

<https://lichtbach.tail110e87.ts.net/>

## Deshabilitar Tailscale

Si deseas deshabilitar el servicio de Tailscale para que no se inicie con el computador ni permanezca ejecutándose en segundo plano, utiliza:

```bash
sudo systemctl disable --now tailscaled
```

Esto detiene y deshabilita el servicio `tailscaled`.

> **Aviso de seguridad:** Tailscale Funnel puede hacer que el servicio sea accesible desde Internet mediante un enlace público. Antes de habilitarlo, verifica que la aplicación no exponga información privada o datos académicos sensibles y que cuente con las medidas de acceso y protección adecuadas. Deshabilitar `tailscaled` detiene el servicio del cliente, pero si deseas administrar específicamente la publicación de Funnel, revisa también su estado y configuración con las herramientas de Tailscale.

# Administración de servicios en Linux

Univopus incorpora un script de administración (`Linux/instalar.sh`) que permite instalar, iniciar y detener los servicios del proyecto mediante comandos. Su funcionamiento se apoya en **systemd**, encargado de gestionar el backend en segundo plano, y en el servicio del sistema `tailscaled`, utilizado por Tailscale.

## Comandos disponibles

| Comando | Función |
| :--- | :--- |
| `bash Linux/instalar.sh instalar` | Instala el servicio `proyecto.service` y el lanzador gráfico `univopus.desktop`. También habilita el inicio automático del backend. |
| `bash Linux/instalar.sh iniciar` | Inicia el backend de Univopus mediante systemd. |
| `bash Linux/instalar.sh terminar` | Detiene el backend, sin eliminar su configuración ni desactivar el inicio automático. |
| `bash Linux/instalar.sh iniciar tailscale` | Inicia el servicio de Tailscale. |
| `bash Linux/instalar.sh terminar tailscale` | Detiene el servicio de Tailscale. |
| `bash Linux/instalar.sh matar` | Intenta detener tanto el backend como Tailscale. |
| `bash Linux/instalar.sh quitar` | Detiene y deshabilita el servicio de Univopus y elimina sus archivos de instalación (`.service` y `.desktop`). |
| `bash Linux/instalar.sh ayuda` | Muestra la lista de comandos disponibles. |

## Funcionamiento general

- **Instalación:** identifica automáticamente la ubicación del proyecto, comprueba la existencia del entorno virtual, concede permisos de ejecución a los scripts y genera los archivos de configuración en los directorios correspondientes del usuario.
- **Backend:** se administra mediante `proyecto.service`, lo que permite mantener Flask y el monitor concurrente funcionando en segundo plano sin depender de la ventana gráfica.
- **Tailscale:** permite iniciar o detener el servicio de conexión de red mediante `systemctl`. Para configurar inicialmente la conexión del dispositivo puede ser necesario ejecutar `sudo tailscale up`.
- **Detención general:** el comando `matar` intenta detener ambos servicios de manera independiente. Si uno falla, igualmente intenta detener el otro.

## Consideraciones y precauciones

> **Importante:** estos comandos administran servicios del sistema. Antes de ejecutarlos, asegúrate de comprender sus efectos.

1. **Permisos administrativos:** las operaciones de Tailscale utilizan `sudo` porque administran un servicio del sistema. Es posible que soliciten la contraseña del usuario.

2. **Diferencia entre detener y desinstalar:** `terminar` solamente detiene el backend. No elimina archivos ni desactiva el inicio automático. Para quitar la instalación se utiliza `quitar`.

3. **Cuidado con Tailscale:** ejecutar `terminar tailscale` detiene `tailscaled` en todo el equipo, por lo que también puede interrumpir las conexiones de otros servicios que dependan de Tailscale.

4. **Comando `matar`:** detiene los servicios administrados por systemd, pero no desinstala Tailscale ni elimina sus configuraciones. Tampoco garantiza detener procesos de Python iniciados manualmente fuera de systemd.

5. **Rutas del proyecto:** si se mueve la carpeta de Univopus, se debe ejecutar nuevamente `instalar` para regenerar los archivos de configuración con la nueva ubicación.

6. **Entorno virtual:** la instalación requiere que exista `.venv/bin/python` y que las dependencias del proyecto estén instaladas.

7. **Configuración del servicio:** verifica que `proyecto.service` utilice las rutas correctas y que `Univopus_iniciar.sh` ejecute `backend.py`, para mantener el servidor sin modo debug.

8. **Acceso remoto:** Tailscale Funnel puede publicar el servicio mediante un enlace accesible desde Internet. Antes de habilitarlo, comprueba que la aplicación no exponga información académica o datos privados sin protección.

**Recomendación:** utiliza `iniciar` y `terminar` para administrar normalmente el backend. Reserva `matar` para situaciones en las que necesites detener tanto Univopus como el servicio de Tailscale. Utiliza `quitar` únicamente cuando desees retirar la instalación del sistema.