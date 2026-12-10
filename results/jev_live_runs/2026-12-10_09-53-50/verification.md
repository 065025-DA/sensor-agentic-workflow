# Live 3E run verification — 10 December 2026

Source: user-uploaded original ZIP Archit_3E_live_attempt_2026-12-10_09-53-50.zip. Original full archive is retained by Archit; this is a verified summary, not a replacement for raw artifacts.

- Strategy model: tev1:0.8b, all three source=jev, fallback_reason=null.
- FFT choice probabilities by sensor: 0.989451452107372, 0.9903751877124966, 0.9895990700721315.
- All five explanation sources: crewai.
- Health source: rule, fallback_reason=invalid_response.
- Operating state high_speed, heuristic score 1.0, severity high, action CRITICAL.
- CSV: 837 rows, 21 columns (19 KNIME columns plus state/start_s), flags 607/408/598, 672 any; zero threshold mismatches; RF counts 2:5, 3:831, 4:1.
- Raw rejected health response not saved. Prose contradictions in the strategist and decider logs are documented in validation.md.
- Original run files should be uploaded without alteration alongside this record.
