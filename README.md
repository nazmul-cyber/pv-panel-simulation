# PV Panel Output Simulation

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](CHANGELOG.md)
[![Platform](https://img.shields.io/badge/platform-Windows-0078d4?style=flat-square)](https://github.com/nazmul-cyber/pv-panel-simulation/releases)
[![Python](https://img.shields.io/badge/python-3.11+-3776ab?style=flat-square)](requirements.txt)
[![GUI](https://img.shields.io/badge/GUI-PyQt6-41cd52?style=flat-square)](app.py)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)

**KUET · Department of Energy Science and Engineering**  
Simulation of Photovoltaic Panel Output Using Weather Data

Professional desktop application with **Windows `.exe` installer** — no Python required to run.

---

## Download (Windows EXE)

| Package | Size | Description |
|---------|------|-------------|
| [**PV_Panel_Simulation_Setup.exe**](https://github.com/nazmul-cyber/pv-panel-simulation/releases/download/v1.0.0/PV_Panel_Simulation_Setup.exe) | ~56 MB | Full installer — Start Menu shortcut, uninstaller |
| [Releases page](https://github.com/nazmul-cyber/pv-panel-simulation/releases) | — | All versions |

### Install & Run

1. Download `PV_Panel_Simulation_Setup.exe`
2. Double-click → install (Windows 10/11)
3. Launch from **Start Menu → PV Panel Simulation**
4. If Defender warns: **More info → Run anyway** (PyInstaller apps are common)

---

## Features

- Plane-of-array irradiance model (beam + diffuse + reflected)
- Thermal model with forward Euler integration
- Power output with temperature derating
- Embedded **Power vs Time** and **Cumulative Energy** plots
- Load custom CSV weather data or use built-in sample
- Export results

## Requirements Fulfilled (Assignment)

| Requirement | File |
|-------------|------|
| Python code | `simulator.py`, `app.py` |
| Plots | Matplotlib in GUI |
| OOP / class version | `PVSimulator` class |
| PyQt GUI | `app.py` (PyQt6) |
| Windows EXE | `build_exe.py` + Inno Setup |

---

## Project Structure

```
pv-panel-simulation/
├── app.py                          # PyQt6 GUI (main entry)
├── simulator.py                    # OOP PV model
├── build_exe.py                    # PyInstaller build script
├── PV_Panel_Simulation_Installer.iss # Inno Setup installer
├── Compile_Installer.bat           # One-click installer compile
├── sample_data.csv                 # 24h sample weather data
├── icon.ico                        # App icon
├── requirements.txt
├── CHANGELOG.md
└── LICENSE
```

Build artifacts (`dist/`, `build/`, `Output/`) are generated locally — not stored in git.

---

## Run from Source (Developers)

```powershell
cd $env:USERPROFILE\pv-panel-simulation
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\pip install pyinstaller
.\.venv\Scripts\python.exe app.py
```

## Rebuild the EXE

```powershell
.\.venv\Scripts\python.exe build_exe.py
```

Then compile installer (requires [Inno Setup](https://jrsoftware.org/isinfo.php)):

```bat
Compile_Installer.bat
```

Output: `Output\PV_Panel_Simulation_Setup.exe`

---

## Author

**MD Nazmul Hasan** — [GitHub](https://github.com/nazmul-cyber) · [Portfolio](https://portfolio-eight-red-48.vercel.app)

## License

MIT — see [LICENSE](LICENSE).