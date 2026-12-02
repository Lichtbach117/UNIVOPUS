#!/usr/bin/env bash
#
# Administrador de Univopus para Linux.
#
# USO:
#   bash Linux/instalar.sh instalar
#   bash Linux/instalar.sh iniciar
#   bash Linux/instalar.sh terminar
#   bash Linux/instalar.sh iniciar tailscale
#   bash Linux/instalar.sh terminar tailscale
#   bash Linux/instalar.sh matar
#   bash Linux/instalar.sh quitar
#

set -Eeuo pipefail

# ============================================================
# CONFIGURACIÓN
# ============================================================

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
RUTA_DEL_PROYECTO="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"

NOMBRE_SERVICIO="proyecto.service"

ARCHIVO_DEL_SERVICIO="$HOME/.config/systemd/user/$NOMBRE_SERVICIO"
ARCHIVO_DEL_LANZADOR="$HOME/.local/share/applications/interfaz.desktop"


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

error() {
    echo "ERROR: $*" >&2
}

comprobar_systemd_usuario() {
    if ! command -v systemctl >/dev/null 2>&1; then
        error "No se encontró systemctl."
        return 1
    fi

    if ! systemctl --user show-environment >/dev/null 2>&1; then
        error "No se pudo acceder a systemd del usuario."
        return 1
    fi
}

comprobar_servicio_instalado() {
    if [[ ! -f "$ARCHIVO_DEL_SERVICIO" ]]; then
        error "El servicio no está instalado."
        echo "Ejecute primero: bash Linux/instalar.sh instalar"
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

# Escapa caracteres especiales para reemplazar rutas con sed.
escapar_sed() {
    printf '%s' "$1" | sed 's/[\\&|]/\\&/g'
}


# ============================================================
# 1. INSTALAR
# ============================================================

instalar() {
    echo "=========================================="
    echo "       INSTALANDO UNIVOPUS"
    echo "=========================================="

    comprobar_systemd_usuario

    # Verificar entorno virtual.
    if [[ ! -x "$RUTA_DEL_PROYECTO/.venv/bin/python" ]]; then
        error "No se encontró el entorno virtual."

        echo "Debe existir:"
        echo "$RUTA_DEL_PROYECTO/.venv/bin/python"

        echo
        echo "Puede crearlo con:"
        echo "python3 -m venv .venv"
        echo "pip install -r requirements.txt"

        return 1
    fi

    # Comprobar archivos necesarios.
    local archivo

    for archivo in \
        "$SCRIPT_DIR/proyecto.service" \
        "$SCRIPT_DIR/interfaz.desktop" \
        "$SCRIPT_DIR/Univopus_iniciar.sh" \
        "$SCRIPT_DIR/Univopus_gui.sh"
    do
        if [[ ! -f "$archivo" ]]; then
            error "No se encontró: $archivo"
            return 1
        fi
    done

    # Dar permisos de ejecución a los scripts.
    chmod +x \
        "$SCRIPT_DIR/Univopus_iniciar.sh" \
        "$SCRIPT_DIR/Univopus_gui.sh"

    # Crear directorios de instalación.
    mkdir -p \
        "$HOME/.config/systemd/user" \
        "$HOME/.local/share/applications"

    # Reemplazar la ruta del proyecto en los archivos.
    local ruta_sed
    ruta_sed="$(escapar_sed "$RUTA_DEL_PROYECTO")"

    sed "s|RUTA_PROYECTO|$ruta_sed|g" \
        "$SCRIPT_DIR/proyecto.service" \
        > "$ARCHIVO_DEL_SERVICIO"

    sed "s|RUTA_PROYECTO|$ruta_sed|g" \
        "$SCRIPT_DIR/interfaz.desktop" \
        > "$ARCHIVO_DEL_LANZADOR"

    # Permisos de los archivos de configuración.
    chmod 644 "$ARCHIVO_DEL_SERVICIO" "$ARCHIVO_DEL_LANZADOR"

    # Registrar el servicio en systemd.
    systemctl --user daemon-reload

    # Habilitar inicio automático, sin arrancarlo todavía.
    systemctl --user enable "$NOMBRE_SERVICIO"

    echo
    echo "INSTALACIÓN COMPLETADA."
    echo
    echo "Servicio:"
    echo "$ARCHIVO_DEL_SERVICIO"

    echo
    echo "Lanzador:"
    echo "$ARCHIVO_DEL_LANZADOR"

    echo
    echo "Para iniciar Univopus:"
    echo "bash Linux/instalar.sh iniciar"
}


# ============================================================
# 2. INICIAR BACKEND
# ============================================================

iniciar_backend() {
    comprobar_systemd_usuario
    comprobar_servicio_instalado

    echo "Iniciando backend de Univopus..."

    systemctl --user start "$NOMBRE_SERVICIO"

    echo
    echo "Backend iniciado."

    systemctl --user --no-pager status "$NOMBRE_SERVICIO" || true
}


# ============================================================
# 3. TERMINAR BACKEND
# ============================================================

terminar_backend() {
    comprobar_systemd_usuario
    comprobar_servicio_instalado

    echo "Deteniendo backend de Univopus..."

    systemctl --user stop "$NOMBRE_SERVICIO"

    echo "Backend detenido."
}


# ============================================================
# 4. INICIAR TAILSCALE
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

    echo "Tailscale iniciado correctamente."
    echo
    echo "Para comprobar la conexión:"
    echo "tailscale status"

    echo
    echo "Si es la primera configuración:"
    echo "sudo tailscale up"
}


# ============================================================
# 5. TERMINAR TAILSCALE
# ============================================================

terminar_tailscale() {
    comprobar_tailscale

    echo "Deteniendo Tailscale..."

    sudo systemctl stop tailscaled

    echo "Tailscale detenido."
}


# ============================================================
# 6. MATAR TODOS LOS PROCESOS
# ============================================================

matar_todo() {
    local error_backend=0
    local error_tailscale=0

    echo "=========================================="
    echo "       DETENIENDO UNIVOPUS"
    echo "=========================================="

    echo
    echo "[1/2] Deteniendo backend..."

    if ! terminar_backend; then
        error_backend=1
        echo "No se pudo detener el backend."
    fi

    echo
    echo "[2/2] Deteniendo Tailscale..."

    if ! terminar_tailscale; then
        error_tailscale=1
        echo "No se pudo detener Tailscale."
    fi

    echo
    echo "=========================================="

    if [[ "$error_backend" -eq 0 && "$error_tailscale" -eq 0 ]]; then
        echo "Todos los servicios fueron detenidos."
    else
        error "La operación terminó con algunos errores."
        return 1
    fi
}


# ============================================================
# EXTRA: QUITAR INSTALACIÓN
# ============================================================

quitar() {
    comprobar_systemd_usuario

    echo "Eliminando instalación de Univopus..."

    # Detener y deshabilitar el servicio.
    systemctl --user disable --now "$NOMBRE_SERVICIO" 2>/dev/null || true

    # Eliminar archivos instalados.
    rm -f \
        "$ARCHIVO_DEL_SERVICIO" \
        "$ARCHIVO_DEL_LANZADOR"

    # Actualizar systemd.
    systemctl --user daemon-reload

    echo "Instalación eliminada."
}


# ============================================================
# AYUDA
# ============================================================

mostrar_ayuda() {
    cat <<'EOF'

==========================================
       ADMINISTRADOR DE UNIVOPUS
==========================================

USO:

  instalar
      Instala el servicio systemd y el lanzador desktop.

  iniciar
      Inicia el backend en segundo plano.

  terminar
      Detiene el backend en segundo plano.

  iniciar tailscale
      Inicia el servicio de Tailscale.

  terminar tailscale
      Detiene el servicio de Tailscale.

  matar
      Detiene el backend y Tailscale.

  quitar
      Elimina los archivos de instalación y deshabilita
      el inicio automático del backend.

==========================================

EJEMPLOS: puede cambiar si la ubicación del archivo es difente, pero las funciones son las mismas

  bash Linux/instalar.sh instalar
  bash Linux/instalar.sh iniciar
  bash Linux/instalar.sh terminar
  bash Linux/instalar.sh iniciar tailscale
  bash Linux/instalar.sh terminar tailscale
  bash Linux/instalar.sh matar
  bash Linux/instalar.sh quitar

==========================================

EOF
}


# ============================================================
# INTERPRETACIÓN DE COMANDOS
# ============================================================

ACCION="${1:-ayuda}"
SUBACCION="${2:-}"

case "$ACCION" in

    instalar|--instalar)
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
        matar_todo
        ;;

    quitar|--quitar)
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