#!/bin/sh
# Instala el configurador del GameSir Cyclone 2 para el usuario actual.
#   ./install.sh            instala (pide sudo solo para la regla udev)
#   ./install.sh --remove   desinstala
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
BIN="$HOME/.local/bin/cyclone2-config"
DESKTOP="$HOME/.local/share/applications/cyclone2-config.desktop"
RULE=/etc/udev/rules.d/70-gamesir-cyclone2.rules

if [ "$1" = "--remove" ]; then
    rm -f "$BIN" "$DESKTOP"
    [ -f "$RULE" ] && sudo rm -f "$RULE" && sudo udevadm control --reload
    echo "Desinstalado. Tus respaldos siguen en ~/.local/share/cyclone2-config/"
    exit 0
fi

python3 -c "import PySide6" 2>/dev/null || {
    echo "Falta PySide6. En Fedora/Nobara: sudo dnf install python3-pyside6"
    echo "En Debian/Ubuntu: sudo apt install python3-pyside6.qtwidgets  (o: pip install --user PySide6)"
    exit 1
}
python3 -c "import evdev" 2>/dev/null || \
    echo "Aviso: sin python3-evdev no habrá vista en vivo ni grabación de macros (opcional)."

if [ ! -f "$RULE" ]; then
    echo "Instalando la regla udev (necesita sudo) para acceder al mando sin root…"
    sudo cp "$DIR/70-gamesir-cyclone2.rules" "$RULE"
    sudo udevadm control --reload
    sudo udevadm trigger --subsystem-match=hidraw
    echo "Desconecta y vuelve a conectar el mando o su receptor."
fi

mkdir -p "$(dirname "$BIN")" "$(dirname "$DESKTOP")"
cat > "$BIN" <<EOF
#!/bin/sh
exec python3 "$DIR/c2gui.py" "\$@"
EOF
chmod +x "$BIN" "$DIR/c2.py"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Configurador Cyclone 2
GenericName=Configuración del mando
Comment=Botones, macros, sticks, gatillos y luces del GameSir Cyclone 2
Exec=$BIN
Icon=input-gaming
Terminal=false
Categories=Settings;HardwareSettings;
Keywords=gamesir;cyclone;mando;gamepad;controller;macro;
StartupWMClass=cyclone2-config
EOF
command -v update-desktop-database >/dev/null && update-desktop-database "$(dirname "$DESKTOP")" 2>/dev/null || true
echo "Listo. Abre «Configurador Cyclone 2» desde el menú o ejecuta: cyclone2-config"
