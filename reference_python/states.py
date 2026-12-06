"""
states.py
=========
Purpose : Discover the machine's normal OPERATING STATES (low / medium / high
          speed) from the healthy baseline file, using scikit-learn KMeans.

Why this matters (the professor's point):
    "an engine at rest may emit one kind of sensor data and this engine under
    load may emit another kind ... and none of the two may be anomalous."
    A healthy shaft at 1900 RPM vibrates much more than at 1100 RPM. If we
    compared every window with ONE global average, every fast window would
    look like an anomaly. So we first find the states, then judge each window
    only against healthy windows from the SAME state.

KMeans in one line: it places k centre points on the RPM axis so that every
window is as close as possible to its centre; each centre is one state.
"""

import numpy as np
from sklearn.cluster import KMeans

import config

def state_names(k):
    """Readable names: low/medium/high for 3 states, speed_1..speed_k otherwise."""
    if k == 3:
        return ["low_speed", "medium_speed", "high_speed"]
    return [f"speed_{i + 1}" for i in range(k)]


class SpeedStateModel:
    """Learns speed states from baseline windows and labels any window."""

    def fit(self, baseline_table):
        rpm = baseline_table[["rpm_mean"]].to_numpy()             # KMeans needs a 2-D array
        self.kmeans = KMeans(n_clusters=config.N_SPEED_STATES, n_init=10, random_state=42)
        self.kmeans.fit(rpm)
        # KMeans numbers clusters randomly (0,1,2). Sort centres so that
        # the slowest cluster is called low_speed, the fastest high_speed.
        order = np.argsort(self.kmeans.cluster_centers_.ravel())
        names = state_names(config.N_SPEED_STATES)
        self.cluster_to_name = {int(c): names[rank] for rank, c in enumerate(order)}
        self.centres_rpm = {
            names[rank]: round(float(self.kmeans.cluster_centers_[c][0]), 1)
            for rank, c in enumerate(order)
        }
        return self

    def label(self, table):
        """Return a copy of the window table with a new 'state' column."""
        clusters = self.kmeans.predict(table[["rpm_mean"]].to_numpy())
        out = table.copy()
        out["state"] = [self.cluster_to_name[int(c)] for c in clusters]
        return out
