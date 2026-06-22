@echo off
echo ================================================
echo PV Panel Simulation - Inno Setup Compiler
echo ================================================
echo.
echo This will compile the installer using Inno Setup.
echo Make sure you have Inno Setup installed.
echo.

set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
    echo ERROR: Inno Setup not found!
    echo Please install Inno Setup from https://jrsoftware.org/isinfo.php
    pause
    exit /b
)

cd /d "%~dp0"

echo Compiling...
"%ISCC%" "PV_Panel_Simulation_Installer.iss"

echo.
if exist "Output\PV_Panel_Simulation_Setup.exe" (
    echo SUCCESS!
    echo Installer created at: Output\PV_Panel_Simulation_Setup.exe
    echo.
    echo Also copied to Desktop for easy access.
    copy /Y "Output\PV_Panel_Simulation_Setup.exe" "%USERPROFILE%\Desktop\PV_Panel_Simulation_Setup.exe" >nul
) else (
    echo Compilation may have failed. Check the Output folder.
)

pause
