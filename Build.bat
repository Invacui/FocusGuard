@echo off
REM Double-click this file from Explorer to build FocusGuard (Windows).
call "%~dp0scripts\build_windows.bat"
if errorlevel 1 (
  pause
  exit /b 1
)
echo.
pause
exit /b 0
