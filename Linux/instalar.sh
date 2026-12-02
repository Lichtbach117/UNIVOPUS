#!/usr/bin/env bash
#
# ADMINISTRADOR DE UNIVOPUS PARA LINUX
#
# Uso:
#   bash instalar.sh instalar
#   bash instalar.sh instalar --proyecto /ruta/al/proyecto
#   bash instalar.sh iniciar
#   bash instalar.sh terminar
#   bash instalar.sh iniciar tailscale
#   bash instalar.sh terminar tailscale
#   bash instalar.sh matar
#   bash instalar.sh quitar
#   bash instalar.sh ayuda
#
# Compatible con instalador ubicado fuera del proyecto.
#

set -Eeuo pipefail


# ============================================================
# 1. CONFIGURACIÓN INICIAL
# ============================================================

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"

ACCION="${1:-ayuda}"

if [[ $# -gt 0 ]]; then
    shift
fi

SUBACCION=""
PROYECTO_ARGUMENTO=""


# ============================================================
# 2. PROCESAR ARGUMENTOS
# ============================================================

while [[ $# -gt 0 ]]; do

    case "$1" in

        --proyecto)
            if [[ -z "${2:-}" ]]; then
                echo "ERROR: Debes indicar la ruta del proyecto."
                exit 1
            fi

            PROYECTO_ARGUMENTO="$2"
            shift 2
            ;;

        tailscale)
            SUBACCION="tailscale"
            shift
            ;;

        *)
            echo "ERROR: Argumento desconocido: $1"
            exit 2
            ;;

    esac

done


# ============================================================
# 3. BUSCAR AUTOMÁTICAMENTE LA RAÍZ DEL PROYECTO
# ============================================================

buscar_raiz_proyecto() {

    local directorio="$1"

    [[ -d "$directorio" ]] || return 1

    directorio="$(cd -- "$directorio" && pwd -P)"

    while true; do

        if [[ -d "$directorio/app" &&
              -f "$directorio/requirements.txt" &&
              -f "$directorio/Linux/proyecto.service" &&
              -f "$directorio/Linux/interfaz.desktop" ]]; then

            echo "$directorio"
            return 0

        fi

        # Llegamos a la raíz del sistema.
        [[ "$directorio" == "/" ]] && break

        directorio="$(dirname "$directorio")"

    done

    return 1
}


# ============================================================
# 4. DETERMINAR LA UBICACIÓN DEL PROYECTO
# ============================================================

if [[ "$ACCION" == "instalar" || "$ACCION" == "--instalar" ]]; then

    RUTA_DEL_PROYECTO=""

    # OPCIÓN 1: ruta especificada manualmente.
    if [[ -n "$PROYECTO_ARGUMENTO" ]]; then

        if ! RUTA_DEL_PROYECTO="$(buscar_raiz_proyecto "$PROYECTO_ARGUMENTO")"; then

            echo "ERROR: No se encontró un proyecto Univopus válido."
            echo "Ruta indicada: $PROYECTO_ARGUMENTO"
            exit 1

        fi

    else

        # OPCIÓN 2: buscar desde el directorio actual.
        RUTA_DEL_PROYECTO="$(buscar_raiz_proyecto "$PWD" 2>/dev/null || true)"

        # OPCIÓN 3: buscar desde la ubicación del instalador.
        if [[ -z "$RUTA_DEL_PROYECTO" ]]; then

            RUTA_DEL_PROYECTO="$(buscar_raiz_proyecto "$SCRIPT_DIR" 2>/dev/null || true)"

        fi

        # Si no se encuentra, solicitar ruta manual.
        if [[ -z "$RUTA_DEL_PROYECTO" ]]; then

            echo "ERROR: No se pudo localizar Univopus."
            echo
            echo "Indica la ruta manualmente:"
            echo
            echo "bash instalar.sh instalar --proyecto /ruta/al/proyecto"

            exit 1

        fi

    fi

    LINUX_DIR="$RUTA_DEL_PROYECTO/Linux"

    echo
    echo "Proyecto encontrado:"
    echo "$RUTA_DEL_PROYECTO"
    echo

fi


# ============================================================
# 5. DIRECTORIOS DE INSTALACIÓN
# ============================================================

NOMBRE_SERVICIO="proyecto.service"

ARCHIVO_DEL_SERVICIO="$HOME/.config/systemd/user/$NOMBRE_SERVICIO"

ARCHIVO_DEL_LANZADOR="$HOME/.local/share/applications/univopus.desktop"


# ============================================================
# 6. FUNCIONES AUXILIARES
# ============================================================

error() {
    echo "ERROR: $*" >&2
}

aviso() {
    echo "AVISO: $*" >&2
}


comprobar_systemd_usuario() {

    if ! command -v systemctl >/dev/null 2>&1; then

        error "No se encontró systemctl."
        return 1

    fi

    if ! systemctl --user show-environment >/dev/null 2>&1; then

        error "No se pudo acceder a systemd del usuario actual."
        return 1

    fi

}


comprobar_servicio_instalado() {

    if [[ ! -f "$ARCHIVO_DEL_SERVICIO" ]]; then

        error "El servicio no está instalado."

        echo "Ejecute primero:"
        echo "bash instalar.sh instalar"

        return 1

    fi

}


comprobar_tailscale() {

    if ! command -v tailscale >/dev/null 2>&1; then

        error "Tailscale no está instalado."
        return 1

    fi

    if ! command -v sudo >/dev/null 2>&1; then

        error "No se encontró sudo."
        return 1

    fi

}


# Escapar caracteres especiales para reemplazar rutas mediante sed.
escapar_sed() {

    printf '%s' "$1" | sed 's/[\\&|]/\\&/g'

}


# ============================================================
# 7. INSTALAR UNIVOPUS
# ============================================================

instalar() {

    local archivo
    local ruta_sed
    local python_venv

    echo "=========================================="
    echo "          INSTALANDO UNIVOPUS"
    echo "=========================================="

    comprobar_systemd_usuario

    # Comprobar entorno virtual.
    python_venv="$RUTA_DEL_PROYECTO/.venv/bin/python"

    if [[ ! -x "$python_venv" ]]; then

        error "No se encontró el entorno virtual."

        echo
        echo "Debe existir:"
        echo "$python_venv"

        echo
        echo "Puede crearlo con:"
        echo "python3 -m venv .venv"
        echo "pip install -r requirements.txt"

        return 1

    fi

    # Comprobar archivos necesarios.
    for archivo in \
        "$LINUX_DIR/proyecto.service" \
        "$LINUX_DIR/interfaz.desktop" \
        "$LINUX_DIR/Univopus_iniciar.sh" \
        "$LINUX_DIR/Univopus_gui.sh"
    do

        if [[ ! -f "$archivo" ]]; then

            error "No se encontró: $archivo"
            return 1

        fi

    done

    echo "Entorno virtual encontrado."
    echo "Archivos de Linux encontrados."

    # Conceder permisos de ejecución.
    chmod +x \
        "$LINUX_DIR/Univopus_iniciar.sh" \
        "$LINUX_DIR/Univopus_gui.sh"

    # Crear directorios de instalación.
    mkdir -p \
        "$HOME/.config/systemd/user" \
        "$HOME/.local/share/applications"

    # Preparar ruta del proyecto para sed.
    ruta_sed="$(escapar_sed "$RUTA_DEL_PROYECTO")"

    # Instalar servicio systemd.
    sed "s|RUTA_PROYECTO|$ruta_sed|g" \
        "$LINUX_DIR/proyecto.service" \
        > "$ARCHIVO_DEL_SERVICIO"

    # Instalar lanzador gráfico.
    sed "s|RUTA_PROYECTO|$ruta_sed|g" \
        "$LINUX_DIR/interfaz.desktop" \
        > "$ARCHIVO_DEL_LANZADOR"

    # Permisos de configuración.
    chmod 644 \
        "$ARCHIVO_DEL_SERVICIO" \
        "$ARCHIVO_DEL_LANZADOR"

    # Actualizar systemd.
    systemctl --user daemon-reload

    # Habilitar inicio automático sin arrancar inmediatamente.
    systemctl --user enable "$NOMBRE_SERVICIO"

    echo
    echo "=========================================="
    echo "       INSTALACIÓN COMPLETADA"
    echo "=========================================="

    echo
    echo "Backend:"
    echo "$ARCHIVO_DEL_SERVICIO"

    echo
    echo "Lanzador gráfico:"
    echo "$ARCHIVO_DEL_LANZADOR"

    echo
    echo "Para iniciar Univopus:"
    echo "bash instalar.sh iniciar"

}


# ============================================================
# 8. INICIAR BACKEND
# ============================================================

iniciar_backend() {

    comprobar_systemd_usuario
    comprobar_servicio_instalado

    echo "Iniciando backend de Univopus..."

    systemctl --user start "$NOMBRE_SERVICIO"

    echo
    echo "Backend iniciado."

    systemctl --user --no-pager --full status "$NOMBRE_SERVICIO" || true

}


# ============================================================
# 9. TERMINAR BACKEND
# ============================================================

terminar_backend() {

    comprobar_systemd_usuario
    comprobar_servicio_instalado

    echo "Deteniendo backend de Univopus..."

    systemctl --user stop "$NOMBRE_SERVICIO"

    echo "Backend detenido."

}


# ============================================================
# 10. INICIAR TAILSCALE
# ============================================================

iniciar_tailscale() {

    comprobar_tailscale

    echo "Iniciando servicio de Tailscale..."

    sudo systemctl start tailscaled

    if ! sudo systemctl is-active --quiet tailscaled; then

        error "Tailscale no pudo iniciarse."

        sudo systemctl --no-pager status tailscaled || true

        return 1

    fi

    echo
    echo "Tailscale iniciado correctamente."

    echo
    echo "Para comprobar la conexión:"
    echo "tailscale status"

    echo
    echo "Si es la primera configuración:"
    echo "sudo tailscale up"

}


# ============================================================
# 11. TERMINAR TAILSCALE
# ============================================================

terminar_tailscale() {

    comprobar_tailscale

    echo "Deteniendo Tailscale..."

    sudo systemctl stop tailscaled

    echo "Tailscale detenido."

}


# ============================================================
# 12. DETENER BACKEND Y TAILSCALE
# ============================================================

matar_todo() {

    local error_backend=0
    local error_tailscale=0

    echo "=========================================="
    echo "       DETENIENDO UNIVOPUS"
    echo "=========================================="

    # Detener backend.
    echo
    echo "[1/2] Deteniendo backend..."

    if ! terminar_backend; then

        error_backend=1
        aviso "No se pudo detener el backend."

    fi

    # Detener Tailscale.
    echo
    echo "[2/2] Deteniendo Tailscale..."

    if ! terminar_tailscale; then

        error_tailscale=1
        aviso "No se pudo detener Tailscale."

    fi

    echo
    echo "=========================================="

    if [[ "$error_backend" -eq 0 && "$error_tailscale" -eq 0 ]]; then

        echo "Backend y Tailscale detenidos."

    else

        error "La operación terminó con algunos errores."
        return 1

    fi

}


# ============================================================
# 13. QUITAR INSTALACIÓN
# ============================================================

quitar() {

    comprobar_systemd_usuario

    echo "Eliminando instalación de Univopus..."

    # Detener y deshabilitar el backend.
    systemctl --user disable --now "$NOMBRE_SERVICIO" 2>/dev/null || true

    # Eliminar archivos instalados.
    rm -f \
        "$ARCHIVO_DEL_SERVICIO" \
        "$ARCHIVO_DEL_LANZADOR"

    # Actualizar systemd.
    systemctl --user daemon-reload

    echo
    echo "Instalación de Univopus eliminada."

    echo "El código fuente, el entorno virtual y los datos del proyecto"
    echo "no han sido modificados."

}


# ============================================================
# 14. AYUDA
# ============================================================

mostrar_ayuda() {

    cat <<'EOF'

==========================================
       ADMINISTRADOR DE UNIVOPUS
==========================================

COMANDOS DISPONIBLES:

  instalar
      Instala el servicio systemd y el lanzador desktop.

  iniciar
      Inicia el backend en segundo plano.

  terminar
      Detiene el backend.

  iniciar tailscale
      Inicia el servicio de Tailscale.

  terminar tailscale
      Detiene el servicio de Tailscale.

  matar
      Intenta detener el backend y Tailscale.

  quitar
      Elimina los archivos de instalación y deshabilita
      el inicio automático del backend.

  ayuda
      Muestra esta ayuda.


INSTALACIÓN DESDE CUALQUIER UBICACIÓN:

  bash instalar.sh instalar

  bash instalar.sh instalar --proyecto /ruta/al/proyecto


EJEMPLOS:

  bash instalar.sh instalar
  bash instalar.sh iniciar
  bash instalar.sh terminar
  bash instalar.sh iniciar tailscale
  bash instalar.sh terminar tailscale
  bash instalar.sh matar
  bash instalar.sh quitar


NOTA:

  El instalador busca automáticamente Univopus desde el
  directorio actual y desde su propia ubicación.

  Si no encuentra el proyecto, se puede indicar la ruta
  manualmente mediante --proyecto.

==========================================

EOF

}


# ============================================================
# 15. INTERPRETAR COMANDOS
# ============================================================

case "$ACCION" in

    instalar|--instalar)

        if [[ "$SUBACCION" != "" ]]; then
            error "Instalar no admite subcomandos adicionales."
            exit 2
        fi

        instalar
        ;;

    iniciar|--iniciar)

        if [[ "$SUBACCION" == "tailscale" ]]; then

            iniciar_tailscale

        elif [[ -z "$SUBACCION" ]]; then

            iniciar_backend

        else

            error "Subcomando desconocido: $SUBACCION"
            mostrar_ayuda
            exit 2

        fi

        ;;

    terminar|--terminar)

        if [[ "$SUBACCION" == "tailscale" ]]; then

            terminar_tailscale

        elif [[ -z "$SUBACCION" ]]; then

            terminar_backend

        else

            error "Subcomando desconocido: $SUBACCION"
            mostrar_ayuda
            exit 2

        fi

        ;;

    matar|--matar)

        [[ -z "$SUBACCION" ]] || {
            error "Matar no admite subcomandos."
            exit 2
        }

        matar_todo
        ;;

    quitar|--quitar)

        [[ -z "$SUBACCION" ]] || {
            error "Quitar no admite subcomandos."
            exit 2
        }

        quitar
        ;;

    ayuda|-h|--help)

        mostrar_ayuda
        ;;

    *)

        error "Acción desconocida: $ACCION"
        mostrar_ayuda
        exit 2
        ;;

esac