@echo off
setlocal

REM Build standalone FocusGuard UI executable for Windows.
python -m PyInstaller --name FocusGuardUI --noconfirm --windowed --clean --paths src --add-data "src/focusguard/db/schema.sql;focusguard/db" --add-data "logo.png;focusguard" src/focusguard/ui/main.py

REM Build standalone FocusGuard CLI executable for Windows.
python -m PyInstaller --name FocusGuardCLI --noconfirm --console --clean --paths src --add-data "src/focusguard/db/schema.sql;focusguard/db" --add-data "logo.png;focusguard" src/focusguard/cli.py

echo Build complete. See dist\FocusGuardUI and dist\FocusGuardCLI
