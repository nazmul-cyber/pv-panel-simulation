"""
PV Panel Output Simulator (OOP + Numerical Model)
Matches the assignment formulas exactly:

- Plane-of-Array (POA) irradiance decomposition
- Cell temperature via 1st-order ODE solved with forward Euler
- PV power temperature-corrected
- Energy integration (discrete)

This file satisfies:
- The "Python code" requirement (usable as script or library)
- The "OOP / class version of the code" requirement

Usage (headless):
    from simulator import PVSimulator, generate_sample_data
    df = generate_sample_data()
    sim = PVSimulator(df, dt=300)
    sim.compute()
    print(sim.summary())
    sim.plot(save_path="plots.png")
"""

import math
import pandas as pd
import numpy as np
from typing import Dict, Optional
import matplotlib.pyplot as plt
from matplotlib.figure import Figure


# Default system parameters from the assignment
DEFAULT_PARAMS = {
    "beta": 25.0,          # Tilt angle (degrees)
    "rho": 0.2,            # Ground reflectance
    "P_rated": 300.0,      # Rated power (W)
    "gamma": -0.004,       # Temperature coefficient (1/°C)
    "C": 10000.0,          # Thermal capacitance (J/K)
    "h": 15.0,             # Heat loss coefficient (W/m²K)
    "alpha": 0.9,          # Absorptivity
}


def generate_sample_data(n_points: int = 288, dt: float = 300.0) -> pd.DataFrame:
    """
    Generate a realistic 24-hour sample weather dataset (5-minute steps by default).
    Columns: timestep, GHI, DHI, Ta  (Δt is provided separately)
    This allows the app to run completely standalone for demonstration / testing.
    """
    np.random.seed(42)
    steps = np.arange(n_points)
    hours = steps * dt / 3600.0

    # Simple synthetic daily profiles
    # GHI: zero at night, peaks around solar noon (~12h)
    solar_noon = 12.0
    ghi = np.clip(
        950 * np.exp(-0.5 * ((hours - solar_noon) / 3.5) ** 2) *
        (1 + 0.15 * np.sin(2 * np.pi * hours / 24)),
        0, 1200
    )
    # Add some variability
    ghi += np.random.normal(0, 25, n_points)
    ghi = np.clip(ghi, 0, 1200)

    # DHI roughly 25-40% of GHI during day (simplified)
    dhi = np.clip(ghi * (0.28 + 0.12 * np.random.randn(n_points)), 0, 500)

    # Ambient temperature: cooler at night, warmer midday
    ta = 22 + 9 * np.sin(2 * np.pi * (hours - 6) / 24) + np.random.normal(0, 0.6, n_points)

    df = pd.DataFrame({
        "timestep": steps,
        "GHI": np.round(ghi, 1),
        "DHI": np.round(dhi, 1),
        "Ta": np.round(ta, 2),
    })
    return df


class PVSimulator:
    """
    Object-oriented implementation of the full PV simulation chain.
    """

    def __init__(self, data: pd.DataFrame, params: Optional[Dict] = None, dt: Optional[float] = None):
        """
        data: DataFrame with at least columns GHI, DHI, Ta (case-insensitive match attempted)
        dt: time step in seconds (constant for the series). If None, tries to infer or defaults to 300.
        params: dict overriding any of DEFAULT_PARAMS
        """
        self.raw_data = data.copy()
        self.params = DEFAULT_PARAMS.copy()
        if params:
            self.params.update(params)

        self.dt = dt if dt is not None else 300.0

        # Normalized input dataframe
        self.df = self._normalize_columns(self.raw_data)

        # Results will be populated by compute()
        self.results: Optional[pd.DataFrame] = None
        self.total_energy_kwh: float = 0.0
        self.peak_power_w: float = 0.0
        self.max_tc: float = 0.0

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Try to find the needed columns with common names."""
        cols = {c.lower().strip(): c for c in df.columns}

        ghi_col = None
        for candidate in ["ghi", "g_h_i", "global", "gpoa_input", "irradiance"]:
            if candidate in cols:
                ghi_col = cols[candidate]
                break
        if ghi_col is None:
            # fallback: first numeric column that looks high
            numeric = df.select_dtypes(include=[np.number]).columns
            ghi_col = numeric[0] if len(numeric) else df.columns[0]

        dhi_col = None
        for candidate in ["dhi", "diffuse", "d_h_i"]:
            if candidate in cols:
                dhi_col = cols[candidate]
                break
        if dhi_col is None:
            numeric = df.select_dtypes(include=[np.number]).columns.tolist()
            dhi_col = numeric[1] if len(numeric) > 1 else ghi_col

        ta_col = None
        for candidate in ["ta", "t_a", "ambient", "temp", "temperature"]:
            if candidate in cols:
                ta_col = cols[candidate]
                break
        if ta_col is None:
            numeric = df.select_dtypes(include=[np.number]).columns.tolist()
            ta_col = numeric[2] if len(numeric) > 2 else df.columns[-1]

        out = pd.DataFrame()
        out["GHI"] = pd.to_numeric(df[ghi_col], errors="coerce")
        out["DHI"] = pd.to_numeric(df[dhi_col], errors="coerce")
        out["Ta"] = pd.to_numeric(df[ta_col], errors="coerce")
        out = out.dropna().reset_index(drop=True)
        return out

    def compute(self) -> pd.DataFrame:
        """Run the complete simulation chain. Returns the results DataFrame."""
        df = self.df.copy()
        n = len(df)
        if n == 0:
            raise ValueError("No valid data rows after normalization.")

        GHI = df["GHI"].values
        DHI = df["DHI"].values
        Ta = df["Ta"].values
        dt = self.dt

        beta = self.params["beta"]
        rho = self.params["rho"]
        P_rated = self.params["P_rated"]
        gamma = self.params["gamma"]
        C = self.params["C"]
        h = self.params["h"]
        alpha = self.params["alpha"]

        cos_beta = math.cos(math.radians(beta))
        cos_theta_z = 0.8   # fixed per assignment

        # === Task 2: POA components ===
        DNI = (GHI - DHI) / cos_theta_z
        G_beam = DNI * cos_beta
        G_diffuse = DHI * (1.0 + cos_beta) / 2.0
        G_reflected = GHI * rho * (1.0 - cos_beta) / 2.0
        G_POA = G_beam + G_diffuse + G_reflected

        # === Task 3: Thermal model (Euler) ===
        Tc = np.zeros(n)
        Tc[0] = Ta[0]
        for i in range(1, n):
            # Use values at step i-1 (or current) per the discrete formula
            dTc_dt = (h * (Ta[i-1] - Tc[i-1]) + alpha * G_POA[i-1]) / C
            Tc[i] = Tc[i-1] + dt * dTc_dt

        # === Task 4: Power output (non-negative) ===
        P = P_rated * (G_POA / 1000.0) * (1.0 + gamma * (Tc - 25.0))
        P = np.maximum(P, 0.0)

        # === Task 5: Energy (cumulative) ===
        # Discrete integral: E += P_i * Δt   (Joules)
        energy_j = np.cumsum(P * dt)
        energy_kwh = energy_j / 3600.0 / 1000.0   # kWh

        # Build results
        results = pd.DataFrame({
            "timestep": np.arange(n),
            "hours": np.arange(n) * dt / 3600.0,
            "GHI": GHI,
            "DHI": DHI,
            "Ta": Ta,
            "DNI": DNI,
            "G_beam": G_beam,
            "G_diffuse": G_diffuse,
            "G_reflected": G_reflected,
            "G_POA": G_POA,
            "Tc": Tc,
            "Power_W": P,
            "CumEnergy_kWh": energy_kwh,
        })

        self.results = results
        self.total_energy_kwh = float(energy_kwh[-1])
        self.peak_power_w = float(np.max(P))
        self.max_tc = float(np.max(Tc))
        return results

    def summary(self) -> Dict:
        if self.results is None:
            self.compute()
        return {
            "total_energy_kwh": round(self.total_energy_kwh, 4),
            "peak_power_w": round(self.peak_power_w, 1),
            "max_cell_temp_C": round(self.max_tc, 2),
            "n_steps": len(self.results),
            "dt_seconds": self.dt,
            "params": self.params,
        }

    def plot(self, save_path: Optional[str] = None, show: bool = False) -> Figure:
        """Create the two required plots: Power vs Time and Cumulative Energy vs Time."""
        if self.results is None:
            self.compute()

        fig = Figure(figsize=(10, 7))
        ax1 = fig.add_subplot(2, 1, 1)
        ax2 = fig.add_subplot(2, 1, 2)

        t = self.results["hours"].values
        power = self.results["Power_W"].values
        cum_e = self.results["CumEnergy_kWh"].values

        # Power vs Time
        ax1.plot(t, power, color="#1f77b4", linewidth=1.6)
        ax1.fill_between(t, power, alpha=0.25, color="#1f77b4")
        ax1.set_ylabel("Power (W)")
        ax1.set_title("PV Power Output vs Time")
        ax1.grid(True, alpha=0.3)
        ax1.set_xlim(t[0], t[-1])

        # Cumulative Energy vs Time
        ax2.plot(t, cum_e, color="#2ca02c", linewidth=1.8)
        ax2.fill_between(t, cum_e, alpha=0.25, color="#2ca02c")
        ax2.set_xlabel("Time (hours)")
        ax2.set_ylabel("Cumulative Energy (kWh)")
        ax2.set_title("Cumulative Energy Production vs Time")
        ax2.grid(True, alpha=0.3)
        ax2.set_xlim(t[0], t[-1])

        fig.tight_layout()

        if save_path:
            fig.savefig(save_path, dpi=150, bbox_inches="tight")
        if show:
            plt.show(fig)  # only works in interactive
        return fig

    def get_results_df(self) -> pd.DataFrame:
        if self.results is None:
            self.compute()
        return self.results.copy()


# Quick command-line demo helper
if __name__ == "__main__":
    print("Generating sample data and running simulation (headless demo)...")
    data = generate_sample_data(n_points=288, dt=300)
    sim = PVSimulator(data, dt=300)
    results = sim.compute()
    print("Summary:", sim.summary())
    print("\nFirst 5 rows of results:")
    print(results.head().to_string())
    print("\nLast 3 rows:")
    print(results.tail(3).to_string())
    sim.plot(save_path="simulation_plots.png")
    print("\nPlots saved to simulation_plots.png (if matplotlib backend allows).")
    print("Done. Use the GUI (app.py) for interactive version with PyQt.")