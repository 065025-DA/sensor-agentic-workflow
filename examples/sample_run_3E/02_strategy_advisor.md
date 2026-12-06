# 02. Strategy Advisor

*Role:* Signal analysis strategist  
*Written:* 2026-12-06 20:36:45

## 1. Facts computed by Python

```json
{
  "evidence": {
    "Vibration_1": {
      "periodicity": 0.074,
      "speed_dependence": 0.996
    },
    "Vibration_2": {
      "periodicity": 0.038,
      "speed_dependence": 0.994
    },
    "Vibration_3": {
      "periodicity": 0.015,
      "speed_dependence": 0.995
    }
  },
  "chosen": {
    "Vibration_1": "fft",
    "Vibration_2": "fft",
    "Vibration_3": "fft"
  },
  "decided_by": {
    "Vibration_1": "rule fallback: overall vibration level depends strongly on speed",
    "Vibration_2": "rule fallback: overall vibration level depends strongly on speed",
    "Vibration_3": "rule fallback: overall vibration level depends strongly on speed"
  },
  "control_csv": {
    "method_1": "fft",
    "method_2": "fft",
    "method_3": "fft",
    "z_threshold": 3.0,
    "window_samples": 8192,
    "skip_samples": 40960,
    "sampling_rate": 4096
  }
}
```

## 2. Decision

- **Vibration_1 -> FFT** (decided by rule fallback: overall vibration level depends strongly on speed)
- **Vibration_2 -> FFT** (decided by rule fallback: overall vibration level depends strongly on speed)
- **Vibration_3 -> FFT** (decided by rule fallback: overall vibration level depends strongly on speed)

Written to `knime_io/control.csv` for KNIME: `{'method_1': 'fft', 'method_2': 'fft', 'method_3': 'fft', 'z_threshold': 3.0, 'window_samples': 8192, 'skip_samples': 40960, 'sampling_rate': 4096}`

## 3. Agent's explanation

*(offline mode: template explanation, no LLM)*

- Vibration_1: periodicity 0.074, speed dependence 0.996 -> **FFT** (rule fallback: overall vibration level depends strongly on speed).
- Vibration_2: periodicity 0.038, speed dependence 0.994 -> **FFT** (rule fallback: overall vibration level depends strongly on speed).
- Vibration_3: periodicity 0.015, speed dependence 0.995 -> **FFT** (rule fallback: overall vibration level depends strongly on speed).
- Why it matters: if the vibration level rises with speed, a z-score on loudness cannot tell 'faster' from 'faulty'; the FFT isolates the once-per-turn (1x) peak where unbalance appears.

**Conclusion:** methods chosen per thread as listed above.
