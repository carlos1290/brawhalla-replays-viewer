#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="${HOME}/.local/bin"
APP_DIR_DEST="${HOME}/.local/share/bh-replay-studio"

mkdir -p "${BIN_DIR}" "${APP_DIR_DEST}" "${HOME}/.local/share/applications"

# Wrapper
cat > "${BIN_DIR}/bhstudio" <<EOF
#!/usr/bin/env bash
cd "${APP_DIR}"
exec uv run python -m bhstudio.ui.app "\$@"
EOF
chmod +x "${BIN_DIR}/bhstudio"

# Desktop entry
sed "s#Exec=bhstudio#Exec=${BIN_DIR}/bhstudio#" "${APP_DIR}/packaging/bhstudio.desktop" > "${HOME}/.local/share/applications/bhstudio.desktop"

# Update desktop database
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${HOME}/.local/share/applications"
fi

echo "Instalado. Busca 'BH Replay Studio' en el menú de aplicaciones."
EOF

