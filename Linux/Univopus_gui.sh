#!/usr/bin/env bash
# No me acuerdo como se llama lo de arriva pero es para que funcione con bash
# Abre la ventana de escritorio. Si el backend (proyecto.service) está instalado pero apagado,
# lo enciende antes (esto lo quite por comodidad, pero se puede activar). No hay que editar rutas.
RUTA_DEL_PROYECTO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RUTA_DEL_PROYECTO" || exit 1

#if command -v systemctl >/dev/null 2>&1 && systemctl --user cat proyecto.service >/dev/null 2>&1; then
#  systemctl --user is-active --quiet proyecto.service || { systemctl --user start proyecto.service; sleep 2; }
#fi

[ -f .venv/bin/activate ] && source .venv/bin/activate
exec python main_gui.py
