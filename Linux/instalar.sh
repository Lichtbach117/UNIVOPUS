#!/usr/bin/env bash
# Instala el backend como servicio de usuario (segundo plano) y el lanzador de la ventana.
# Uso, desde cualquier carpeta:   bash Linux/instalar.sh
# Para quitarlo:                  bash Linux/instalar.sh --quitar
set -e
RUTA_DEL_PROYECTO="$(cd "$(dirname "$0")/.." && pwd)"
ARCHIVO_DEL_SERVICIO="$HOME/.config/systemd/user/proyecto.service"
ARCHIVO_DEL_LANZADOR="$HOME/.local/share/applications/univopus.desktop"

if [ "$1" = "--quitar" ]; then
  systemctl --user disable --now proyecto.service 2>/dev/null || true
  rm -f "$ARCHIVO_DEL_SERVICIO" "$ARCHIVO_DEL_LANZADOR"
  systemctl --user daemon-reload
  echo "Servicio y lanzador eliminados."
  exit 0
fi

if [ ! -x "$RUTA_DEL_PROYECTO/.venv/bin/python" ]; then
  echo "No encuentro $RUTA_DEL_PROYECTO/.venv. Cree el entorno virtual e instale requirements.txt primero." >&2
  exit 1
fi

#crea las carpetas para los demonios
chmod +x "$RUTA_DEL_PROYECTO/Linux/Univopus_iniciar.sh" "$RUTA_DEL_PROYECTO/Linux/Univopus_gui.sh"
mkdir -p "$HOME/.config/systemd/user" "$HOME/.local/share/applications"
sed "s|RUTA_PROYECTO|$RUTA_DEL_PROYECTO|g" "$RUTA_DEL_PROYECTO/Linux/proyecto.service" > "$ARCHIVO_DEL_SERVICIO"
sed "s|RUTA_PROYECTO|$RUTA_DEL_PROYECTO|g" "$RUTA_DEL_PROYECTO/Linux/interfaz.desktop" > "$ARCHIVO_DEL_LANZADOR"

systemctl --user daemon-reload
systemctl --user enable --now proyecto.service

echo "Listo."
echo "  Backend en segundo plano: systemctl --user status proyecto.service"
echo "  Ventana: menú de aplicaciones (Univopus) o  $RUTA_DEL_PROYECTO/Linux/Univopus_gui.sh"
