@echo off
setlocal EnableExtensions
cd /d "%~dp0.." || exit /b 1

echo [FocusGuard] Project root: %CD%
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python is not on PATH. Install Python 3.11+ and try again.
  goto :fail
)

echo [FocusGuard] Ensuring dependencies ^(requirements.txt^)...
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo ERROR: pip install failed.
  goto :fail
)
echo.

if exist "logo.png" (
  echo [FocusGuard] Building UI ^(with logo.png^)...
  python -m PyInstaller --name FocusGuardUI --noconfirm --windowed --clean --paths src --add-data "src/focusguard/db/schema.sql;focusguard/db" --add-data "logo.png;focusguard" src/focusguard/ui/main.py
) else (
  echo [FocusGuard] Building UI ^(no logo.png — window icon may be default^)...
  python -m PyInstaller --name FocusGuardUI --noconfirm --windowed --clean --paths src --add-data "src/focusguard/db/schema.sql;focusguard/db" src/focusguard/ui/main.py
)
if errorlevel 1 goto :fail

if exist "logo.png" (
  echo [FocusGuard] Building CLI ^(with logo.png^)...
  python -m PyInstaller --name FocusGuardCLI --noconfirm --console --clean --paths src --add-data "src/focusguard/db/schema.sql;focusguard/db" --add-data "logo.png;focusguard" src/focusguard/cli.py
) else (
  echo [FocusGuard] Building CLI ^(no logo.png^)...
  python -m PyInstaller --name FocusGuardCLI --noconfirm --console --clean --paths src --add-data "src/focusguard/db/schema.sql;focusguard/db" src/focusguard/cli.py
)
if errorlevel 1 goto :fail

echo.
echo Build complete. Outputs:
echo   %CD%\dist\FocusGuardUI\FocusGuardUI.exe
echo   %CD%\dist\FocusGuardCLI\FocusGuardCLI.exe
echo.
goto :eof

:fail
echo.
echo Build FAILED. Read the messages above.
pause
exit /b 1
