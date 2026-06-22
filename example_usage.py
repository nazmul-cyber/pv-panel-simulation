"""
example_usage.py
এই ফাইলটা দেখে বুঝবে কিভাবে simulator.py থেকে OOP class import করে ব্যবহার করবেন।

এটা assignment-এর "Python code" + "OOP / class version" অংশের জন্য perfect.
"""

from simulator import PVSimulator, generate_sample_data
import pandas as pd

print("=" * 60)
print("PV SIMULATION - EXAMPLE USAGE (Headless / Script Mode)")
print("=" * 60)

# ------------------------------------------------------------
# Option 1: Sample data দিয়ে test করা (সবচেয়ে সহজ)
# ------------------------------------------------------------
print("\n[1] Using generated sample data...")

data = generate_sample_data(n_points=288, dt=300)   # 24 ঘণ্টা, 5 মিনিট step

sim = PVSimulator(data, dt=300)   # dt = time step in seconds

# সব calculation চালাও
results = sim.compute()

# Summary দেখাও
summary = sim.summary()
print("\nSimulation Summary:")
for key, value in summary.items():
    print(f"  {key}: {value}")

print("\nSample of results (first 5 rows):")
print(results[['hours', 'G_POA', 'Tc', 'Power_W', 'CumEnergy_kWh']].head())

# Required plots save করো (PNG)
sim.plot(save_path="my_power_and_energy_plots.png")
print("\nPlots saved as: my_power_and_energy_plots.png")


# ------------------------------------------------------------
# Option 2: নিজের CSV দিয়ে চালানো (Assignment-এর আসল data)
# ------------------------------------------------------------
print("\n" + "-" * 60)
print("[2] How to use YOUR official weather CSV file:")
print("-" * 60)

example_code = '''
# তোমার assignment-এর CSV ফাইলের path দাও
your_csv_path = "C:/Users/User/Downloads/your_weather_data.csv"

df = pd.read_csv(your_csv_path)

# Time step (সেকেন্ড) — assignment-এ যেটা দেওয়া আছে সেটা ব্যবহার করো
dt_seconds = 300   # উদাহরণস্বরূপ 5 মিনিট

sim = PVSimulator(df, dt=dt_seconds)

# চাইলে parameters override করতে পারো
# sim = PVSimulator(df, params={"P_rated": 300, "beta": 25}, dt=dt_seconds)

results = sim.compute()
print(sim.summary())

# Plots
sim.plot(save_path="assignment_plots.png")
'''
print(example_code)


# ------------------------------------------------------------
# Option 3: Results DataFrame থেকে কাজ করা
# ------------------------------------------------------------
print("\n[3] You can also access full results DataFrame:")
print(results.columns.tolist())

# উদাহরণ: মোট energy বের করা
print(f"\nTotal Energy = {results['CumEnergy_kWh'].iloc[-1]:.4f} kWh")
print(f"Peak Power   = {results['Power_W'].max():.1f} W")

print("\n" + "=" * 60)
print("Done! এই example_usage.py চালিয়ে দেখো।")
print("GUI চালাতে চাইলে:  .\\.venv\\Scripts\\python.exe app.py")
print("=" * 60)
