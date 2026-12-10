# 02. Strategy Advisor

*Role:* Signal analysis strategist  
*Written:* 2026-12-09 22:24:50

## 1. Facts computed by Python

```json
{
  "evidence": {
    "Vibration_1": {
      "periodicity": 0.0160034853238709,
      "speed_dependence": 0.983324190656793,
      "correlation_defined": true,
      "pair_count": 836
    },
    "Vibration_2": {
      "periodicity": 0.001648766361145036,
      "speed_dependence": 0.9684804573205946,
      "correlation_defined": true,
      "pair_count": 836
    },
    "Vibration_3": {
      "periodicity": 0.10945877874572452,
      "speed_dependence": 0.9243348815957422,
      "correlation_defined": true,
      "pair_count": 836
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
  "strategy_sources": {
    "Vibration_1": {
      "source": "rule",
      "model": null,
      "fallback_reason": "probe_http_error"
    },
    "Vibration_2": {
      "source": "rule",
      "model": null,
      "fallback_reason": "probe_http_error"
    },
    "Vibration_3": {
      "source": "rule",
      "model": null,
      "fallback_reason": "probe_http_error"
    }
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

**Sensor Thread Analysis**

* **Vibration_1**: A z-score is enough because the evidence shows that the overall vibration level depends strongly on speed. The periodicity and speed dependence values are high (0.0160034853238709 and 0.983324190656793, respectively), indicating a strong relationship between speed and vibration.
* **Vibration_2**: A z-score is enough because the evidence shows that the overall vibration level depends strongly on speed. The periodicity and speed dependence values are high (0.001648766361145036 and 0.9684804573205946, respectively), indicating a strong relationship between speed and vibration.
* **Vibration_3**: A z-score is enough because the evidence shows that the overall vibration level depends strongly on speed. The periodicity and speed dependence values are high (0.10945877874572452 and 0.9243348815957422, respectively), indicating a strong relationship between speed and vibration.

**Conclusion**: For all three sensor threads, a z-score is sufficient to determine that an FFT analysis is needed due to the strong relationship between speed and vibration levels.
