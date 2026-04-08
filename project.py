import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import hashlib, secrets, os, time
from scipy.stats import entropy
import tkinter as tk
from tkinter import simpledialog

# -------------------------------
# USER INPUT VIA POPUP (instead of input())
# -------------------------------
root = tk.Tk()
root.withdraw()

user_id = simpledialog.askstring("Input", "Enter user ID (e.g., user1):")
session = simpledialog.askstring("Input", "Enter session number (e.g., 1):")

root.destroy()

# -------------------------------
# CREATE FOLDER
# -------------------------------
results_dir = f"results/{user_id}_session{session}"
os.makedirs(results_dir, exist_ok=True)
print(f"Results will be saved in: {results_dir}")

# -------------------------------
# KEY CAPTURE
# -------------------------------
key_times = []

def on_key_press(event):
    key_times.append(('press', event.keysym, time.time()))

def on_key_release(event):
    key_times.append(('release', event.keysym, time.time()))

# Tkinter typing window
root = tk.Tk()
root.title("Type Here (ESC to stop)")
root.geometry("500x200")

label = tk.Label(root, text="Type your phrase here:\nPress ESC to stop", font=("Arial", 12))
label.pack(pady=20)

entry = tk.Entry(root, width=50, font=("Arial", 14))
entry.pack(pady=10)
entry.focus()

entry.bind("<KeyPress>", on_key_press)
entry.bind("<KeyRelease>", on_key_release)

def stop(event):
    root.destroy()

entry.bind("<Escape>", stop)

root.mainloop()

# -------------------------------
# PROCESS DATA
# -------------------------------
data = []
for i in range(len(key_times)-1):
    event_type, key, t = key_times[i]

    dwell_time = None
    if event_type == 'press':
        for j in range(i+1, len(key_times)):
            if key_times[j][0] == 'release' and key_times[j][1] == key:
                dwell_time = key_times[j][2] - t
                break

    flight_time = None
    if event_type == 'release':
        for j in range(i+1, len(key_times)):
            if key_times[j][0] == 'press':
                flight_time = key_times[j][2] - t
                break

    data.append([key, dwell_time, flight_time])

df = pd.DataFrame(data, columns=['key', 'dwell', 'flight'])

csv_path = f"{results_dir}/{user_id}_session{session}_keystrokes.csv"
df.to_csv(csv_path, index=False)
print(f"Keystroke data saved to: {csv_path}")

# -------------------------------
# TIMING ANALYSIS
# -------------------------------
clean = df.dropna(subset=['dwell', 'flight'], how='all')
timing_values = list(clean['dwell'].dropna()) + list(clean['flight'].dropna())
timing_ms = [int(t*1000) for t in timing_values]

bins = np.linspace(min(timing_ms), max(timing_ms), 16)
quantized = np.digitize(timing_ms, bins)

timing_bytes = np.array(timing_ms).astype(int).tobytes()
behavior_key = hashlib.sha256(timing_bytes).hexdigest()

unique, counts = np.unique(quantized, return_counts=True)
entropy_value = entropy(counts, base=2)

print("Behavior-Based Key:", behavior_key)
print(f"Shannon Entropy: {entropy_value:.4f} bits")

# -------------------------------
# SYSTEM + HYBRID
# -------------------------------
sys_key = secrets.token_bytes(len(quantized))
unique_sys, counts_sys = np.unique(list(sys_key), return_counts=True)
entropy_sys = entropy(counts_sys, base=2)

behavior_bytes = bytes(np.array(quantized, dtype=np.uint8))
sys_key = secrets.token_bytes(len(behavior_bytes))
combined = bytes(a ^ b for a, b in zip(behavior_bytes, sys_key))
hybrid_key = hashlib.sha256(combined).hexdigest()

unique_comb, counts_comb = np.unique(list(combined), return_counts=True)
entropy_comb = entropy(counts_comb, base=2)

# -------------------------------
# SAVE SUMMARY
# -------------------------------
summary = pd.DataFrame({
    "Behavior_Key": [behavior_key],
    "Hybrid_Key": [hybrid_key],
    "Behavior_Entropy": [entropy_value],
    "PRNG_Entropy": [entropy_sys],
    "Hybrid_Entropy": [entropy_comb],
})

summary_path = f"{results_dir}/{user_id}_session{session}_summary.csv"
summary.to_csv(summary_path, index=False)

print(f"Summary saved to: {summary_path}")

# -------------------------------
# PLOTS
# -------------------------------
plt.figure()
sns.histplot(timing_values, bins=30, kde=True)
plt.title("Keystroke Timing Distribution")
plt.savefig(f"{results_dir}/keystroke_distribution.png")

plt.figure()
plt.bar(['Behavior', 'PRNG', 'Hybrid'],
        [entropy_value, entropy_sys, entropy_comb])
plt.title('Entropy Comparison')
plt.savefig(f"{results_dir}/entropy_comparison.png")

plt.show()