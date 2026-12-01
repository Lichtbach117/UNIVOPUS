# Univopus

Aplicación web local desarrollada en Python para centralizar la gestión de materias y tareas académicas. Incluye monitoreo concurrente de vencimientos y exportación de reportes.

---

## Tabla de contenido

- [Problema que resuelve](#problema-que-resuelve)
- [Objetivo general](#objetivo-general)
- [Funcionalidades principales](#funcionalidades-principales)
- [Tecnologías utilizadas](#tecnologías-utilizadas)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Instalación](#instalación)
- [Ejecución](#ejecución)
- [Pruebas](#ejecución-de-pruebas)
- [Rutas principales](#rutas-principales)
- [Estado actual y mejoras futuras](#estado-actual-y-mejoras-futuras)
- [Licencias de las dependencias](#licencias-de-las-dependencias)
- [Implementación en Linux](#implementación-en-linux)
  - [Archivos disponibles](#archivos-disponibles)
  - [Ejecución manual mediante el script](#1-ejecución-manual-mediante-el-script)
  - [Inicio automático con systemd](#2-inicio-automático-en-segundo-plano-con-systemd)
  - [Inicio mediante archivo `.desktop`](#3-inicio-mediante-archivo-desktop)
  - [Detener el proceso](#4-detener-el-proceso)
- [Acceso remoto mediante Tailscale](#acceso-remoto-mediante-tailscale)

## Problema que resuelve

Los estudiantes universitarios suelen manejar entregas, fechas límite, criterios de evaluación y datos de contacto docente en múltiples canales dispersos (chats, correos y notas sueltas). Esto dificulta identificar qué entregas son urgentes y aumenta el riesgo de incumplir plazos.

## Objetivo general

Proveer una solución web local, organizada y verificable que centralice la información de cada materia y el ciclo de vida de sus tareas académicas, priorizando los vencimientos en tiempo real y permitiendo respaldos portables.

## Funcionalidades principales

- **Panel de inicio y resumen operativo:** contadores de tareas pendientes, en progreso, vencidas y completadas, junto con las entregas más próximas a vencer.
- **CRUD de materias:** registro, consulta, edición y eliminación en cascada (con sus tareas asociadas) de materias, créditos, información técnica y datos del docente.
- **CRUD y tablero de tareas:** creación, edición, filtrado por materia y transición de estados (`pendiente`, `en_progreso`, `completada`), con cálculo automático de plazos y fechas de finalización.
- **Monitor concurrente en segundo plano:** hilo demonio (`MonitorTareas-BG`) que revisa periódicamente entregas vencidas o próximas a vencer, persiste `data/alertas.json` con protección `threading.Lock` y expone `GET /api/alertas`.
- **Exportación de datos:** descarga de respaldo completo en **JSON** y reporte tabular de tareas en **CSV** (compatible con Excel), conservando una copia local en `data/output/`.
- **Validaciones y manejo controlado de errores:** mensajes claros ante entradas inválidas, nombres duplicados, recursos inexistentes o formatos de exportación no soportados.

## Tecnologías utilizadas

| Componente | Tecnología y versión | Uso en el sistema |
| :--- | :--- | :--- |
| Lenguaje | Python 3.14.3 | Lógica de dominio, servicios, concurrencia y pruebas |
| Framework web | Flask 3.1.3 (Jinja2 3.1.6, Werkzeug 3.1.9) | Rutas HTTP, Blueprints, plantillas HTML y API JSON |
| ORM y base de datos | SQLAlchemy 2.1.9 + SQLite | Persistencia relacional de tareas (`data/tareas.db`) |
| Serialización y archivos | `json`, `csv` (biblioteca estándar) | Persistencia de materias (`data/materias.json`), alertas y exportaciones |
| Concurrencia | `threading` (`Thread`, `Lock`, `Event`) | Monitor de vencimientos en segundo plano y control de condiciones de carrera |
| Pruebas | pytest 9.2.0 | Pruebas unitarias, de concurrencia e integración HTTP |

## Estructura del proyecto

La siguiente estructura refleja la organización actual del repositorio:

```text
.
├── .venv/                         # Entorno virtual de Python
├── app/
│   ├── Componentes/               # Entidades de dominio (Materia, Tarea)
│   ├── Interfaz/                  # Blueprints de Flask, templates Jinja2 y CSS
│   ├── logica_negocio/            # Servicios y validaciones de negocio
│   ├── persistencia/              # Configuración SQLAlchemy y repositorios (SQLite y JSON)
│   ├── utilidades/                # Monitor concurrente y exportadores (Strategy CSV/JSON)
│   ├── __init__.py                # Application Factory e inyección de dependencias
│   └── errores.py                 # Jerarquía de excepciones del dominio
├── data/
│   ├── output/                    # Archivos generados por las exportaciones
│   ├── alertas.json               # Alertas generadas por el monitor (si existe)
│   ├── materias.json              # Persistencia de materias
│   └── tareas.db                  # Base de datos SQLite
├── documentation/
│   ├── borradores/                # Borradores del proyecto
│   ├── evidence/                  # Capturas y evidencias de ejecución y pruebas
│   └── project_report.pdf         # Informe técnico-académico
├── Linux/
│   ├── interfaz.desktop           # Acceso de inicio de sesión para entorno gráfico
│   ├── proyecto.service           # Servicio de usuario de systemd
│   └── Univopus_iniciar.sh        # Script de inicio del proyecto
├── tests/
│   ├── conftest.py
│   ├── test_concurrencia_y_exportacion.py
│   ├── test_rutas.py
│   └── test_servicios.py
├── .gitignore
├── LICENCE
├── main.py                        # Punto de entrada del servidor local
├── README.md
└── requirements.txt               # Dependencias del proyecto
```

> **Nota:** algunos archivos de `data/` se generan durante la ejecución. La estructura mostrada corresponde a la organización observada del proyecto y puede variar según los archivos creados localmente.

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

Inicia el servidor local de Flask junto con el monitor de alertas en segundo plano:

```bash
python main.py
```

Después, abre el navegador en:

```text
http://127.0.0.1:5000
```

Los archivos `data/tareas.db`, `data/materias.json` y `data/alertas.json` se generan automáticamente al iniciar y registrar datos.

## Ejecución de pruebas

Para ejecutar la suite de pruebas automatizadas:

```bash
python -m pytest -v
```

## Rutas principales

| Método | Ruta | Descripción |
| :--- | :--- | :--- |
| `GET` | `/` | Panel de inicio, contadores, tareas próximas y estado del monitor concurrente |
| `GET` | `/api/alertas` | Respuesta JSON con el último reporte generado por `MonitorTareas-BG` |
| `POST` | `/monitor/actualizar` | Fuerza un ciclo inmediato de revisión de vencimientos |
| `GET` / `POST` | `/materias/nueva` | Registro de una nueva materia con validación de unicidad y créditos |
| `GET` / `POST` | `/tareas/nueva` | Registro de una tarea asociada a una materia existente |
| `GET` | `/tareas/estado` | Tablero por columnas (`pendiente`, `en_progreso`, `completada`) con filtro por materia |
| `GET` | `/descargas/json` | Descarga de respaldo completo en JSON (y copia en `data/output/`) |
| `GET` | `/descargas/csv` | Descarga de reporte tabular de tareas en CSV (y copia en `data/output/`) |

Las capturas de ejecución y los resultados de las pruebas se encuentran disponibles en `documentation/evidence/`.

## Estado actual y mejoras futuras

- **Versión actual (`v0.9 beta`):** núcleo completo y operativo con CRUD de materias y tareas, persistencia híbrida (SQLite + JSON), monitor concurrente en segundo plano, exportación CSV/JSON y 11 pruebas automatizadas aprobadas.
- **Mejoras previstas para `v1.0` y versiones posteriores:**
  - Importación y restauración de respaldos desde JSON.
  - Ordenamiento configurable por dificultad y urgencia combinada en el tablero.
  - Vista de calendario, gestión de notas/horarios y soporte de modo oscuro.
  - Gestión de recursos adjuntos o enlaces por tarea.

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

# Implementación en Linux

Dentro del repositorio se encuentra la carpeta `Linux/`, que contiene los archivos preparados para iniciar Univopus manualmente o configurar su ejecución automática en segundo plano.

> **Recomendación:** para la versión web del proyecto, utiliza preferentemente el servicio de usuario de **systemd** (`proyecto.service`). El archivo `.desktop` está destinado al inicio desde un entorno gráfico y se contempla para la futura implementación de una interfaz de escritorio.

## Archivos disponibles

| Archivo | Función |
| :--- | :--- |
| `proyecto.service` | Configura el inicio y la ejecución del proyecto como servicio de usuario de systemd. |
| `Univopus_iniciar.sh` | Script que inicia el proyecto Python. Actualmente inicia la versión Python; la implementación para un ejecutable está pendiente. |
| `interfaz.desktop` | Archivo de entrada para el inicio desde un entorno gráfico. Está relacionado con la futura interfaz gráfica. |

Antes de configurar el inicio automático, revisa las rutas dentro de los archivos. Si el proyecto se encuentra en una ubicación diferente, actualiza las rutas correspondientes.

## 1. Ejecución manual mediante el script

El archivo `Univopus_iniciar.sh` puede ubicarse dentro de la carpeta `Linux/` del proyecto. Para ejecutarlo desde una terminal:

1. Entra en la carpeta donde se encuentra el script.
2. Dale permisos de ejecución:

   ```bash
   chmod +x Univopus_iniciar.sh
   ```

3. Ejecuta el script:

   ```bash
   ./Univopus_iniciar.sh
   ```

El script inicia el proyecto Python. La implementación para iniciar una versión ejecutable todavía está pendiente.

> **Importante:** el permiso correcto para conceder ejecución es `chmod +x`. El parámetro `-x` (sin el signo `+`) elimina el permiso de ejecución.

## 2. Inicio automático en segundo plano con systemd

El archivo `proyecto.service` permite iniciar Univopus automáticamente como un servicio de usuario y mantenerlo ejecutándose en segundo plano.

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

> **Importante:** el servicio depende de que las rutas `ExecStart` y `WorkingDirectory` sean correctas. Además, el script `.sh` indicado en `ExecStart` debe tener permisos de ejecución. Si modificas el archivo `.service`, vuelve a ejecutar `systemctl --user daemon-reload`.

## 3. Inicio mediante archivo `.desktop`

El archivo `interfaz.desktop` está pensado para configurar el inicio de la aplicación desde un entorno gráfico. La futura interfaz gráfica todavía se encuentra en desarrollo.

Para instalar el archivo en el inicio automático de la sesión del usuario, cópialo al directorio correspondiente:

```bash
mkdir -p ~/.config/autostart
cp Linux/interfaz.desktop ~/.config/autostart/
```

Antes de copiarlo, revisa su contenido:

- Comprueba que la ruta configurada apunte a la ubicación correcta del proyecto o del ejecutable que se desea iniciar.
- En el archivo `.desktop`, la clave habitual para ejecutar una aplicación es `Exec`.
- Si la configuración actual contiene `exec-once`, ten en cuenta que no es una clave estándar de los archivos `.desktop`; corresponde a configuraciones de ciertos entornos o gestores de ventanas y debe adaptarse según el entorno utilizado (por ejemplo, GNOME, KDE o XFCE).

**Consideración sobre el funcionamiento:** la configuración actual está vinculada a la futura interfaz gráfica. Según cómo esté implementada, cerrar la interfaz podría detener también el backend. Por ello, para mantener disponible la aplicación web en segundo plano, es preferible utilizar `proyecto.service`.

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

Si el proyecto se inició directamente mediante el script o con `python main.py`, puedes identificar el proceso que está escuchando en el puerto `5000`:

```bash
sudo ss -lptn 'sport = :5000'
```

El puerto `5000` puede cambiar según la configuración del servidor. La salida será similar a esta:

```text
Netid  State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
tcp    LISTEN  0       128     0.0.0.0:5000        0.0.0.0:*          users:(("python",pid=12345,fd=3))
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