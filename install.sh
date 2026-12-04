#!/data/data/com.termux/files/usr/bin/bash
set -e

PROJECT="$(cd "$(dirname "$0")" && pwd)"
PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"

BLUE='\033[96m'
GREEN='\033[92m'
YELLOW='\033[93m'
RESET='\033[0m'

echo -e "${BLUE}"
echo "======================================"
echo "          TWRP CLI INSTALLER"
echo "              VERSION 6.0.1"
echo "======================================"
echo -e "${RESET}"

mkdir -p "$PROJECT"/{modules,data,logs}
cd "$PROJECT"

echo -e "${YELLOW}[1/5] Installing dependencies...${RESET}"
pkg install python android-tools termux-api file unzip -y

echo -e "${YELLOW}[2/5] Preparing modules...${RESET}"
touch modules/__init__.py

if [ ! -f twrp.py ]; then
    echo "ERROR: twrp.py not found."
    exit 1
fi

echo -e "${YELLOW}[3/5] Checking Python files...${RESET}"
python -m py_compile twrp.py

if [ -f modules/usb.py ]; then
    python -m py_compile modules/usb.py
fi

echo -e "${YELLOW}[4/5] Installing launcher...${RESET}"
mkdir -p "$PREFIX/bin"

cat > "$PREFIX/bin/twrp" <<LAUNCHER
#!/data/data/com.termux/files/usr/bin/bash
cd "$PROJECT"
exec python "$PROJECT/twrp.py" "\$@"
LAUNCHER

chmod +x "$PREFIX/bin/twrp" twrp.py

echo -e "${YELLOW}[5/5] Checking installation...${RESET}"

command -v twrp

echo -e "${GREEN}Installation completed!${RESET}"
echo "Project: $PROJECT"
echo "Version: 6.0.1"
echo "Start with: twrp"
