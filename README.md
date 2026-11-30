# Univopus

Aplicación web local en Python para centralizar la gestión de materias y tareas académicas, con monitoreo concurrente de vencimientos y exportación de reportes.

## Problema que resuelve

Los estudiantes universitarios suelen manejar entregas, fechas límite, criterios de evaluación y datos de contacto docente en múltiples canales dispersos (chats, correos, notas sueltas). Esto dificulta identificar qué entregas son urgentes y aumenta el riesgo de incumplir plazos.

## Objetivo general

Proveer una solución web local, organizada y verificable que centralice la información de cada materia y el ciclo de vida de sus tareas académicas, priorizando vencimientos en tiempo real y permitiendo respaldos portables.

## Funcionalidades principales

- **Panel de inicio y resumen operativo:** Contadores de tareas pendientes, en progreso, vencidas y completadas, junto con las entregas más próximas a vencer.
- **CRUD de materias:** Registro, consulta, edición y eliminación en cascada (con sus tareas asociadas) de materias, créditos, información técnica y datos del docente.
- **CRUD y tablero de tareas:** Creación, edición, filtrado por materia y transición de estados (`pendiente`, `en_progreso`, `completada`) con cálculo automático de plazos y fechas de finalización.
- **Monitor concurrente en segundo plano:** Hilo demonio (`MonitorTareas-BG`) que revisa periódicamente entregas vencidas o próximas a vencer, persiste `data/alertas.json` con protección `threading.Lock` y expone `GET /api/alertas`.
- **Exportación de datos:** Descarga de respaldo completo en **JSON** y reporte tabular de tareas en **CSV** (compatible con Excel), conservando copia local en `data/output/`.
- **Validaciones y manejo controlado de errores:** Mensajes claros ante entradas inválidas, nombres duplicados, recursos inexistentes o formatos de exportación no soportados.

## Tecnologías utilizadas

| Componente | Tecnología y versión | Uso en el sistema |
| :--- | :--- | :--- |
| Lenguaje | Python 3.14.3 | Lógica de dominio, servicios, concurrencia y pruebas |
| Framework web | Flask 3.1.3 (Jinja2 3.1.6, Werkzeug 3.1.9) | Rutas HTTP, Blueprints, plantillas HTML y API JSON |
| ORM y base de datos | SQLAlchemy 2.1.9 + SQLite | Persistencia relacional de tareas (`data/tareas.db`) |
| Serialización y archivos | `json`, `csv` (biblioteca estándar) | Persistencia de materias (`data/materias.json`), alertas y exportaciones |
| Concurrencia | `threading` (`Thread`, `Lock`, `Event`) | Monitor de vencimientos en segundo plano y control de condiciones de carrera |
| Pruebas | pytest 9.2.0 | Pruebas unitarias, de concurrencia e integración HTTP |

## Estructura general del repositorio

```text
.
├── app/
│   ├── Componentes/          # Entidades de dominio (Materia, Tarea)
│   ├── Interfaz/             # Blueprints de Flask, templates Jinja2 y CSS
│   │   ├── static/
│   │   └── templates/
│   ├── logica_negocio/       # Servicios y validaciones de negocio
│   ├── persistencia/         # Configuración SQLAlchemy y repositorios (SQLite y JSON)
│   ├── utilidades/           # Monitor concurrente y exportadores (Strategy CSV/JSON)
│   ├── __init__.py           # Application Factory e inyección de dependencias
│   └── errores.py            # Jerarquía de excepciones del dominio
├── data/                     # Almacenamiento local en tiempo de ejecución (ignorado por Git)
├── documentation/            # Informe técnico-académico (project_report.pdf) y evidencias
│   └── evidence/
├── tests/                    # Suite de pruebas automatizadas con pytest
├── main.py                   # Punto de entrada del servidor local
├── requirements.txt          # Dependencias fijadas
└── README.md
```

## Instalación

1. Clonar el repositorio y entrar al directorio del proyecto:
    ```bash
    git clone https://github.com/prog-avanzada-2026/programacion-avanzada-proyecto-final-programacion-avanzada-group-2.git
    cd programacion-avanzada-proyecto-final-programacion-avanzada-group-2
    ```

2. Crear y activar el entorno virtual:

    Para la creación y activación del entorno virtual colocar esto en la terminal dependiendo del sistema operativo:

    - En Windows (PowerShell o CMD):
    ```powershell
    python -m venv .venv
    .venv\Scripts\activate
    ```

    - En Linux / macOS:
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3. Instalar las dependencias:

    Para la instalación de las bibliotecas/dependencias del programa colocar esto en la terminal:

    ```powershell
    pip install -r requirements.txt
    ```

## Ejecución

Iniciar el servidor local de Flask junto con el monitor de alertas en segundo plano:

```bash
python main.py
```

Abrir el navegador en `http://127.0.0.1:5000`. Los archivos `data/tareas.db`, `data/materias.json` y `data/alertas.json` se generan automáticamente al iniciar y registrar datos.

### Ejecución de pruebas

```bash
python -m pytest -v
```

## Ejemplos de uso y rutas principales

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

Las capturas de ejecución y resultados de pruebas se encuentran disponibles en `documentation/evidence/`.

## Estado actual y mejoras futuras

- **Versión actual (`v0.9 beta`):** Núcleo completo y operativo con CRUD de materias y tareas, persistencia híbrida (SQLite + JSON), monitor concurrente en segundo plano, exportación CSV/JSON y 11 pruebas automatizadas aprobadas.
- **Mejoras previstas para `v1.0` y versiones posteriores:**
    - Importación y restauración de respaldos desde JSON.
    - Ordenamiento configurable por dificultad y urgencia combinada en el tablero.
    - Vista de calendario, gestión de notas/horarios y soporte de modo oscuro.
    - Gestión de recursos adjuntos o enlaces por tarea.

## Licencias de las dependencias:
- Se usó pip-licenses para las ver las dependencias de las librerias utilizadas como Flask
 Name               Version  License                    
 Flask              3.1.3    BSD-3-Clause               
 Jinja2             3.1.6    BSD License                
 MarkupSafe         3.0.4    BSD-3-Clause               
 Pygments           2.21.0   BSD-2-Clause               
 SQLAlchemy         2.1.9    MIT                        
 Werkzeug           3.1.9    BSD-3-Clause               
 blinker            1.9.0    MIT License                
 click              8.5.1    BSD-3-Clause               
 iniconfig          2.3.1    MIT                        
 itsdangerous       2.2.0    BSD License                
 packaging          26.4     Apache-2.0 OR BSD-2-Clause 
 pluggy             1.7.0    MIT License                
 pytest             9.2.0    MIT                        
 typing_extensions  4.16.0   PSF-2.0   

## Implementación con linux:
- abra una carpeta llamada Linux en la cual estara todos los archivos necesarios para la ejecucion del proyecto tanto para iniciar automaticamente como para que se ejecute en segundo plano.

- interfaz.desktop: archivo de configuración de la aplicacion cuando se implemente una interfaz grafica (proximamente), si se usa un gestor diferente como KDE, GNOME, XFCE entonces cambiar o eliminar el exec-once por solo Exec; en este mismo se debera cambiar la ruta si es diferente. Aunque el archivo se encuentre en la carpeta Linux del proyecto, este se debera colocar en el directorio ~/.config/autostart. IMPORTANTE: el entorno grafico se abre automaticametne aunque no quieras, si se cierrar el backend deja de funcionar.

- proyecto.service: archivo de configuración para que inicie automaticamente el proyecto en segundo plano, tanto el ExecStart como el WorkingDirectory deben ser cambiados si se encuentra en una ruta diferente, el ExecStart especifica el archivo que se ejecutara (el .sh) y el WorkingDirectory es la ruta donde se encuentra el proyecto. Este archivo se debe colocar en ~/.config/systemd/user (si la carpeta no existe, entonces es necesario crearla, esto no afecta en nada a otros procesos), luego se debe ejecutar los comandos siguientes para activar la ejecución en segundo plano: "systemctl --user daemon-reload", luego "systemctl --user enable --now proyecto.service", comandos utililes: "systemctl --user status proyecto.service   # ver estado", "journalctl --user -u proyecto.service -f   # ver logs en vivo", "systemctl --user disable proyecto.service  #desactivar el autoinicio"

- Univopus_iniciar.sh: archivo que inicia el proyecto python puro (falta la implementacion para el ejecutable). Este se puede ubicar en cualquier ubicación solo es necesario ejecutarlo para que el proyecto funcione. Para ejecutarlo desde terminal primero se le debe dar permisos de ejecución con "chmod -x Univopus_iniciar.sh" y luego se usa el comando en terminal "./Univopus_iniciar.sh".

!NOTA¡: el .service es preferible para la implementación web, y el .desktop para cuando este estamos trabajando en una interfaz grafica, aunque se trabajara que la interfaz grafica permita desplegar el proyecto tambien en html.
IMPORTANTE: el archivo se puede ejecutar por si solo en cualquier parte con el permiso de ejecucion, pero si se usa los archivos .service y .desktop se debe es importante que ese archivo .sh tambien tenga los permisos de ejecución (el especificado por las rutas), de lo contrario no se ejecutara el proyecto. pueden existir 2 archivos .sh, pero es importante que el que se ejecuta con .desktop y .service tenga los permisos de ejecución.

## Implementación con tailscale:
- implementacion para la red general ejecutar en cualquier dispositivo gracias al uso de "tailscale" el cual permite ejecutar el codigo lllocalmente, y que se pueda ejecutar en cualquier dispositivo mediante un link y de manera gratuita, primero se instala el cliente de tailscale en el dispositivo y se sigue el flujo de comandos siguientes:
1. sudo pacman -S tailscale
2. sudo systemctl enable --now tailscaled
3. tailscale up
4. tailscale funnel -bg 5000 -> esto enlaza el puerto 5000 del dispositivo con el link de la red general.
- el enlaze generado para entrar es: https://lichtbach.tail110e87.ts.net/