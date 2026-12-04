#!/data/data/com.termux/files/usr/bin/bash
set -e

echo "================================"
echo "       TWRP CLI 5.0"
echo "       INSTALLER"
echo "================================"

pkg update -y
pkg install python android-tools termux-api -y

mkdir -p "$PREFIX/bin"

cp "$(dirname "$0")/twrp.py" "$PREFIX/bin/twrp.py"

cat > "$PREFIX/bin/twrp" <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
python "$PREFIX/bin/twrp.py" "$@"
EOF

chmod +x "$PREFIX/bin/twrp"

echo
echo "TWRP CLI 5.0 instalado!"
echo "Execute: twrp"
