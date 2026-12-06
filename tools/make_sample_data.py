"""
tools/make_sample_data.py
=========================
Creates SMALL SYNTHETIC files (0E.csv ... 4E.csv) with the same columns as the
real dataset, so the whole pipeline can be tested in a minute without
downloading the 2 GB dataset.

!! These files are for testing the code only. All results in the report must
   come from the real Kaggle/Fraunhofer data in data/raw/. !!

How the fake signal is built (a simple physical model):
    vibration = (unbalance force at 1x) + (a smaller 2x component)
                + (broadband machine noise that grows with speed)
    unbalance force grows with (unbalance mass * radius) and with speed squared,
    which is why level 0 has almost no 1x peak and level 4 a large one.
"""

import numpy as np
import pandas as pd

import config

# mass * radius in g*mm for levels 0..4 (from the dataset documentation)
UNBALANCE_FACTOR = {0: 0.0, 1: 45.9, 2: 60.7, 3: 75.5, 4: 152.1}


def make_file(level, seconds, rng):
    fs = config.SAMPLING_RATE_HZ
    n = int(seconds * fs)
    t = np.arange(n) / fs
    # Speed rises in steps from ~1060 to ~1900 RPM (like the evaluation files).
    steps = np.linspace(1060, 1900, 8)
    rpm = steps[np.minimum((t / seconds * len(steps)).astype(int), len(steps) - 1)]
    rpm = rpm + rng.normal(0, 3, n)                          # small speed jitter
    phase = 2 * np.pi * np.cumsum(rpm / 60.0) / fs           # angle of the shaft over time
    speed = (rpm / 1500.0) ** 2                              # force grows with speed squared

    df = pd.DataFrame({"V_in": rpm / 300.0, "Measured_RPM": rpm})
    for k, gain in enumerate([1.0, 0.7, 0.4], start=1):      # three sensors, different distances
        base_1x = 0.010 * speed                              # small 1x even when healthy
        unb_1x = 0.00025 * UNBALANCE_FACTOR[level] * speed
        noise = rng.normal(0, 0.030 * (0.6 + 0.4 * speed), n)
        signal = gain * ((base_1x + unb_1x) * np.sin(phase + k) + 0.006 * speed * np.sin(2 * phase)) + noise
        df[f"Vibration_{k}"] = signal
    return df


def make_all(folder, seconds=240):
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    for level in range(5):
        path = folder / f"{level}E.csv"
        make_file(level, seconds + config.SKIP_SECONDS, rng).to_csv(path, index=False, float_format="%.6f")
        print(f"wrote {path}")


if __name__ == "__main__":
    make_all(config.SAMPLE_DIR)
