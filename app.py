"""
PV Panel Output Simulation - PyQt6 GUI
Fulfills the assignment requirements:
- Python code (core in simulator.py)
- Plots (embedded matplotlib)
- OOP / class version (PVSimulator)
- GUI using PyQt (this file)

Run with:
    .\.venv\Scripts\python.exe app.py
"""

import sys
import os
from typing import Optional

import pandas as pd
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QDoubleSpinBox, QGroupBox, QFileDialog, QTableWidget,
    QTableWidgetItem, QHeaderView, QStatusBar, QSplitter, QFormLayout,
    QMessageBox, QMenuBar, QMenu, QTabWidget
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QFont

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from simulator import PVSimulator, generate_sample_data, DEFAULT_PARAMS


class MplCanvas(FigureCanvas):
    """Matplotlib canvas embedded in PyQt."""
    def __init__(self, width=5, height=3.5, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        super().__init__(self.fig)
        self.ax1 = None
        self.ax2 = None

    def plot_results(self, results: pd.DataFrame):
        """Draw the two required plots: Power and Cumulative Energy."""
        self.fig.clear()

        t = results["hours"].values
        power = results["Power_W"].values
        cum_e = results["CumEnergy_kWh"].values

        # Top: Power
        self.ax1 = self.fig.add_subplot(2, 1, 1)
        self.ax1.plot(t, power, color="#1565c0", linewidth=1.8, label="Power")
        self.ax1.fill_between(t, power, alpha=0.2, color="#1565c0")
        self.ax1.set_ylabel("Power (W)")
        self.ax1.set_title("PV Power Output vs Time")
        self.ax1.grid(True, alpha=0.25, linestyle="--")
        self.ax1.set_xlim(t[0], t[-1])
        self.ax1.legend(loc="upper right", fontsize=8)

        # Bottom: Cumulative Energy
        self.ax2 = self.fig.add_subplot(2, 1, 2)
        self.ax2.plot(t, cum_e, color="#2e7d32", linewidth=1.9, label="Cumulative Energy")
        self.ax2.fill_between(t, cum_e, alpha=0.2, color="#2e7d32")
        self.ax2.set_xlabel("Time (hours)")
        self.ax2.set_ylabel("Cumulative Energy (kWh)")
        self.ax2.set_title("Cumulative Energy Production vs Time")
        self.ax2.grid(True, alpha=0.25, linestyle="--")
        self.ax2.set_xlim(t[0], t[-1])
        self.ax2.legend(loc="upper left", fontsize=8)

        self.fig.tight_layout()
        self.draw()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PV Panel Output Simulation • Weather Data Driven")
        self.resize(1180, 820)

        self.simulator: Optional[PVSimulator] = None
        self.current_data: Optional[pd.DataFrame] = None
        self.current_file: str = "sample_data.csv"

        self.param_spins = {}  # name -> QDoubleSpinBox

        self._setup_ui()
        self._create_menu()
        self._load_initial_sample()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 10, 12, 8)
        main_layout.setSpacing(8)

        # === Header ===
        header = QLabel("Simulation of Photovoltaic Panel Output Using Weather Data")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("color: #1a237e; margin-bottom: 2px;")
        main_layout.addWidget(header)

        sub = QLabel("Department of Energy Science and Engineering  •  Time-dependent POA + Thermal + Power Model (Euler)")
        sub.setStyleSheet("color: #555; font-size: 11px;")
        main_layout.addWidget(sub)

        # === Top controls + parameters ===
        top_row = QHBoxLayout()

        # Data controls
        data_box = QGroupBox("Data")
        data_box.setMaximumWidth(320)
        data_layout = QVBoxLayout(data_box)
        self.btn_load = QPushButton("Load CSV…")
        self.btn_load.clicked.connect(self.load_csv)
        self.btn_sample = QPushButton("Generate / Load Sample Data")
        self.btn_sample.clicked.connect(self.load_sample)
        data_layout.addWidget(self.btn_load)
        data_layout.addWidget(self.btn_sample)

        self.lbl_data_info = QLabel("No data loaded")
        self.lbl_data_info.setStyleSheet("font-size: 10px; color: #444;")
        data_layout.addWidget(self.lbl_data_info)

        top_row.addWidget(data_box)

        # Parameters (editable)
        param_box = QGroupBox("System Parameters (editable)")
        param_form = QFormLayout(param_box)
        param_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        param_defs = [
            ("beta", "Tilt angle β (°)", 25.0, 0.0, 90.0, 0.5),
            ("rho", "Ground reflectance ρ", 0.2, 0.0, 1.0, 0.01),
            ("P_rated", "Rated power P_rated (W)", 300.0, 10.0, 10000.0, 10.0),
            ("gamma", "Temp. coeff. γ (/°C)", -0.004, -0.02, 0.0, 0.0001),
            ("C", "Thermal capacitance C (J/K)", 10000.0, 100.0, 100000.0, 100.0),
            ("h", "Heat loss coeff. h (W/m²K)", 15.0, 1.0, 100.0, 0.5),
            ("alpha", "Absorptivity α", 0.9, 0.1, 1.0, 0.01),
        ]

        for key, label, default, minv, maxv, step in param_defs:
            spin = QDoubleSpinBox()
            spin.setRange(minv, maxv)
            spin.setValue(default)
            spin.setSingleStep(step)
            spin.setDecimals(4 if step < 0.1 else 2)
            spin.setFixedWidth(110)
            self.param_spins[key] = spin
            param_form.addRow(label, spin)

        top_row.addWidget(param_box, 1)

        # Time step + Run
        run_box = QGroupBox("Simulation Control")
        run_layout = QVBoxLayout(run_box)
        run_layout.setSpacing(6)

        dt_layout = QHBoxLayout()
        dt_layout.addWidget(QLabel("Time step Δt (s):"))
        self.spin_dt = QDoubleSpinBox()
        self.spin_dt.setRange(1, 3600)
        self.spin_dt.setValue(300)
        self.spin_dt.setSingleStep(60)
        self.spin_dt.setFixedWidth(80)
        dt_layout.addWidget(self.spin_dt)
        dt_layout.addStretch()
        run_layout.addLayout(dt_layout)

        self.btn_run = QPushButton("▶ Run Simulation")
        self.btn_run.setMinimumHeight(38)
        self.btn_run.setStyleSheet(
            "QPushButton { background-color: #1565c0; color: white; font-weight: 600; font-size: 14px; border-radius: 6px; }"
            "QPushButton:hover { background-color: #0d47a1; }"
        )
        self.btn_run.clicked.connect(self.run_simulation)
        run_layout.addWidget(self.btn_run)

        self.btn_export = QPushButton("Export Results CSV")
        self.btn_export.clicked.connect(self.export_results)
        self.btn_export.setEnabled(False)
        run_layout.addWidget(self.btn_export)

        top_row.addWidget(run_box)

        main_layout.addLayout(top_row)

        # === Main content area: Table + Plots ===
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Results table
        table_container = QWidget()
        t_layout = QVBoxLayout(table_container)
        t_layout.setContentsMargins(0, 0, 0, 0)
        t_label = QLabel("Results (per time step)")
        t_label.setStyleSheet("font-weight: 600; color: #333;")
        t_layout.addWidget(t_label)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Hours", "G_POA (W/m²)", "Tc (°C)", "Power (W)", "Cum. Energy (kWh)", "Ta (°C)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        t_layout.addWidget(self.table, 1)

        splitter.addWidget(table_container)

        # Right: Plots
        plot_container = QWidget()
        p_layout = QVBoxLayout(plot_container)
        p_layout.setContentsMargins(0, 0, 0, 0)
        p_label = QLabel("Expected Plots (as per assignment)")
        p_label.setStyleSheet("font-weight: 600; color: #333;")
        p_layout.addWidget(p_label)

        self.plot_canvas = MplCanvas(width=7.5, height=5.5)
        p_layout.addWidget(self.plot_canvas, 1)

        splitter.addWidget(plot_container)
        splitter.setSizes([420, 620])

        main_layout.addWidget(splitter, 1)

        # === Metrics bar ===
        metrics = QHBoxLayout()
        self.lbl_energy = self._big_metric("Total Energy", "— kWh")
        self.lbl_peak = self._big_metric("Peak Power", "— W")
        self.lbl_temp = self._big_metric("Max Cell Temp", "— °C")
        self.lbl_steps = self._big_metric("Time Steps", "—")

        for w in (self.lbl_energy, self.lbl_peak, self.lbl_temp, self.lbl_steps):
            metrics.addWidget(w)

        main_layout.addLayout(metrics)

        # Status bar
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready. Load data or use sample, adjust parameters, then click Run Simulation.")

    def _big_metric(self, title: str, value: str) -> QWidget:
        box = QGroupBox(title)
        box.setStyleSheet("QGroupBox { font-size: 10px; color: #555; }")
        l = QVBoxLayout(box)
        val = QLabel(value)
        val.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        val.setStyleSheet("color: #1a237e;")
        val.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(val)
        box.value_label = val   # type: ignore[attr-defined]
        return box

    def _update_metric(self, box, text: str):
        box.value_label.setText(text)

    def _create_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")
        act_load = QAction("Load CSV…", self)
        act_load.triggered.connect(self.load_csv)
        file_menu.addAction(act_load)

        act_sample = QAction("Load Sample Data", self)
        act_sample.triggered.connect(self.load_sample)
        file_menu.addAction(act_sample)

        file_menu.addSeparator()
        act_export = QAction("Export Results…", self)
        act_export.triggered.connect(self.export_results)
        file_menu.addAction(act_export)

        help_menu = menubar.addMenu("&Help")
        about = QAction("About this assignment app", self)
        about.triggered.connect(self.show_about)
        help_menu.addAction(about)

    def _load_initial_sample(self):
        # Try to load the generated sample_data.csv
        sample_path = os.path.join(os.path.dirname(__file__), "sample_data.csv")
        if os.path.exists(sample_path):
            try:
                self.current_data = pd.read_csv(sample_path)
                self.current_file = "sample_data.csv"
                self.lbl_data_info.setText(f"Loaded: {self.current_file}  ({len(self.current_data)} rows)")
                self.statusBar().showMessage("Sample data loaded. Click 'Run Simulation' or adjust parameters first.")
                return
            except Exception as e:
                print("Could not load sample_data.csv:", e)

        # Fallback: generate in memory
        self.load_sample(silent=True)

    def load_sample(self, silent: bool = False):
        try:
            self.current_data = generate_sample_data(n_points=288, dt=300)
            self.current_file = "generated sample (288 steps @ 300s)"
            self.lbl_data_info.setText(f"Sample: 288 rows, Δt=300s")
            if not silent:
                self.statusBar().showMessage("Sample data generated. Ready to run simulation.")
            # Auto-run once for nice first view
            QTimer.singleShot(150, self.run_simulation)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate sample: {e}")

    def load_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Load Weather Data CSV", "", "CSV Files (*.csv);;All Files (*)"
        )
        if not path:
            return
        try:
            df = pd.read_csv(path)
            self.current_data = df
            self.current_file = os.path.basename(path)
            self.lbl_data_info.setText(f"Loaded: {self.current_file}  ({len(df)} rows)")
            self.statusBar().showMessage(f"CSV loaded. Set Δt and parameters, then Run Simulation.")
        except Exception as e:
            QMessageBox.critical(self, "Load Error", str(e))

    def _collect_params(self) -> dict:
        p = {}
        for k, spin in self.param_spins.items():
            p[k] = spin.value()
        return p

    def run_simulation(self):
        if self.current_data is None or len(self.current_data) == 0:
            QMessageBox.warning(self, "No Data", "Please load a CSV or generate sample data first.")
            return

        try:
            params = self._collect_params()
            dt = self.spin_dt.value()

            self.statusBar().showMessage("Running simulation (POA → Thermal Euler → Power → Energy)...")
            QApplication.processEvents()

            self.simulator = PVSimulator(
                self.current_data,
                params=params,
                dt=dt
            )
            results = self.simulator.compute()
            summary = self.simulator.summary()

            # Update UI
            self._update_table(results)
            self.plot_canvas.plot_results(results)

            # Metrics
            self._update_metric(self.lbl_energy, f"{summary['total_energy_kwh']:.4f} kWh")
            self._update_metric(self.lbl_peak, f"{summary['peak_power_w']:.1f} W")
            self._update_metric(self.lbl_temp, f"{summary['max_cell_temp_C']:.2f} °C")
            self._update_metric(self.lbl_steps, str(summary['n_steps']))

            self.btn_export.setEnabled(True)
            self.statusBar().showMessage(
                f"Simulation complete. Total energy: {summary['total_energy_kwh']:.4f} kWh  |  "
                f"Peak: {summary['peak_power_w']:.1f} W   (model per assignment equations)"
            )

        except Exception as e:
            QMessageBox.critical(self, "Simulation Error", str(e))
            self.statusBar().showMessage("Simulation failed.")

    def _update_table(self, results: pd.DataFrame):
        # Show a reasonable number of rows (first 40 + last 5 if many)
        display = results[["hours", "G_POA", "Tc", "Power_W", "CumEnergy_kWh", "Ta"]].copy()
        display = display.round(3)

        n = len(display)
        if n > 50:
            head = display.head(40)
            tail = display.tail(8)
            display = pd.concat([head, tail], ignore_index=True)

        self.table.setRowCount(len(display))
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Hours", "G_POA (W/m²)", "Tc (°C)", "Power (W)", "Cum. Energy (kWh)", "Ta (°C)"])

        for row_idx, row in enumerate(display.itertuples(index=False)):
            for col_idx, val in enumerate(row):
                item = QTableWidgetItem(f"{val:.3f}" if isinstance(val, float) else str(val))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_idx, col_idx, item)

        self.table.resizeColumnsToContents()

    def export_results(self):
        if self.simulator is None or self.simulator.results is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Results CSV", "pv_results.csv", "CSV Files (*.csv)")
        if path:
            self.simulator.results.to_csv(path, index=False)
            self.statusBar().showMessage(f"Exported to {path}")

    def show_about(self):
        text = (
            "PV Panel Output Simulation GUI\n\n"
            "Implements the exact models from the assignment:\n"
            "• Plane-of-array irradiance (G_beam + G_diffuse + G_reflected)\n"
            "• DNI from (GHI − DHI) / 0.8\n"
            "• Cell temperature ODE solved with forward Euler\n"
            "• Temperature-corrected power P(t)\n"
            "• Discrete energy integration\n\n"
            "Built with:\n"
            "  - Pure Python + pandas/numpy (data & calc)\n"
            "  - OOP class PVSimulator (simulator.py)\n"
            "  - PyQt6 GUI + embedded matplotlib plots\n\n"
            "All formulas and parameters match the provided spec (β=25°, etc.).\n"
            "Use your official weather CSV or the generated sample."
        )
        QMessageBox.information(self, "About", text)

    def closeEvent(self, event):
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()