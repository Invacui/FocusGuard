#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

# Build standalone FocusGuard UI executable for Linux/macOS.
LOGO_ARGS=()
if [[ -f logo.png ]]; then
  LOGO_ARGS=(--add-data "logo.png:focusguard")
else
  echo "[FocusGuard] logo.png not found; building without bundled logo."
fi

python -m PyInstaller \
  --name FocusGuardUI \
  --noconfirm \
  --windowed \
  --clean \
  --paths src \
  --add-data "src/focusguard/db/schema.sql:focusguard/db" \
  "${LOGO_ARGS[@]}" \
  src/focusguard/ui/main.py

# Build standalone FocusGuard CLI executable for Linux/macOS.
python -m PyInstaller \
  --name FocusGuardCLI \
  --noconfirm \
  --console \
  --clean \
  --paths src \
  --add-data "src/focusguard/db/schema.sql:focusguard/db" \
  "${LOGO_ARGS[@]}" \
  src/focusguard/cli.py

echo "Build complete. See dist/FocusGuardUI and dist/FocusGuardCLI"
