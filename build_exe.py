"""
build_exe.py
This script builds a standalone Windows .exe for the PV Panel Simulation GUI.

Usage (from project folder with venv activated or using full python path):
    .\.venv\Scripts\python.exe build_exe.py

Output:
    dist/PV_Panel_Simulation/
        PV_Panel_Simulation.exe
        (and all required files and folders)

After building, you can:
- Zip the entire "PV_Panel_Simulation" folder and share it.
- Or use Inno Setup to turn it into a real installer (.exe installer).
"""

import PyInstaller.__main__
import os
import sys
from pathlib import Path

# Make sure we are in the project root
project_root = Path(__file__).parent.resolve()
os.chdir(project_root)

print("=" * 60)
print("Building PV Panel Simulation as standalone Windows executable...")
print("=" * 60)

# Build arguments - tuned for PyQt6 + matplotlib + pandas
args = [
    'app.py',                              # Main script
    '--name=PV_Panel_Simulation',          # Name of the exe
    '--onedir',                            # One-folder mode (more reliable than --onefile)
    '--windowed',                          # No console window (GUI only)
    '--noconfirm',                         # Overwrite dist without asking
    '--clean',                             # Clean previous build
    '--strip',                             # Strip debug symbols (smaller size on some systems)

    # Bundle the sample data file
    f'--add-data=sample_data.csv{os.pathsep}.',

    # PyQt6 hidden imports (very important)
    '--hidden-import=PyQt6',
    '--hidden-import=PyQt6.QtCore',
    '--hidden-import=PyQt6.QtGui',
    '--hidden-import=PyQt6.QtWidgets',
    '--hidden-import=PyQt6.sip',
    '--hidden-import=PyQt6.QtSvg',         # sometimes needed

    # Matplotlib backend for Qt
    '--hidden-import=matplotlib.backends.backend_qtagg',
    '--hidden-import=matplotlib.backends.backend_qt5agg',

    # Collect everything matplotlib needs (plots will work in the exe)
    '--collect-all=matplotlib',

    # Common for pandas/numpy (usually auto-detected, but safe to include)
    '--hidden-import=pandas',
    '--hidden-import=numpy',

    # Icon for the exe (solar panel theme)
    '--icon=icon.ico',
]

print("Running PyInstaller with these options:")
for a in args:
    print("   ", a)

PyInstaller.__main__.run(args)

print("\n" + "=" * 60)
print("Build finished!")
print("Your executable is here:")
print(f"  {project_root / 'dist' / 'PV_Panel_Simulation' / 'PV_Panel_Simulation.exe'}")
print("\nTo share:")
print("  1. Go to the 'dist' folder")
print("  2. Zip the entire 'PV_Panel_Simulation' folder")
print("  3. Anyone with Windows can run it without installing Python")
print("=" * 60)
