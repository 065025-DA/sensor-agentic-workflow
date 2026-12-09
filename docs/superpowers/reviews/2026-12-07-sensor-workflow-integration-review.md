# Sensor workflow integration review

Reviewed on `archit-analysis-agents` against `400c169a98a489aebef7f83c213f1e7b26560eab`. The approved scope covered the four Python integration modules, new regression tests, the specification, the plan, and this review.

## Independent review and disposition

A fresh reviewer inspected the working diff, tests, approved plan and archived workflow settings. The reviewer confirmed exact dataset naming, the constant-RPM behavior, rejection of boolean Jev probabilities, rejection of nonzero KNIME exits, and preservation of the 0.6999 WATCH decision in JSON. Static archive inspection confirmed the analysis column names expected by the validators. The initial verdict was **with fixes**.

| Finding | Disposition |
| --- | --- |
| Artifact hashing used an API introduced in Python 3.11, while the project supports 3.10. | Reproduced by removing the newer API during an integration test. Replaced it with streaming SHA-256 using the existing standard library. |
| Boolean columns could be interpreted as numeric RPM or severity. | Reproduced with a boolean RPM baseline and with boolean model predictions. Reject boolean measurements at both boundaries. |
| Training could recreate metrics while retaining a previous model. A failed batch stage could leave files for subsequent consumers. | Reproduced for ZIP and joblib training artifacts and for batch exits and timeouts. Require the appropriate stage model, preflight real training inputs, and remove files from failed stages while preserving the batch log. |
| Reused features could be relabeled with conflicting runtime timing settings. | Reproduced with 10-second configured windows and the bundled shared inputs. Reuse requires the documented extraction settings of 4096 Hz, 2-second windows and a 10-second startup skip. The rejection occurs before shared artifacts are copied. |
| Legacy action history rounds 0.6999 to 0.70 and some existing prose refers to the fallback score as a probability. | Deferred under the protected-file scope. `decision.json` keeps the exact numeric score and its source. The pipeline's own decision text and summary identify the heuristic. The history CSV, ticket and existing agent templates still use their legacy formatting. |

## Test evidence

| Check | Observed result |
| --- | --- |
| Original Python suite before implementation | 16 passed |
| Initial targeted RED runs | Dataset/strategy 19 failed, Jev 17 failed, KNIME lifecycle 6 failed, pipeline integration 17 failed. The pipeline centre fixture initially raised a pandas setup error. After fixing its dtype, it failed because a run accepted an infinite centre. |
| Review fix RED runs | Python 3.10 API absence, boolean evidence and predictions, stale training models, incompatible reuse timing, and files surviving failed batch stages each failed before the associated fix. |
| Complete Python suite after the fixes | 83 passed, including all 16 original tests. The resumed verification also returned 83 passed (3.86 s). |
| Offline CLI smoke | Raw and reused-feature calls through the existing CLI each published a valid decision with stubbed analysis outputs, the SIMULATED engine label, and an explicit disabled Jev source. |
| Patch and archive check | `git diff --check` passed. The shipped KNIME archive still hashes to `0c4b7753107ef982122829945d8cbc84a7cac2e1d2084093d39ef55d803c952a`. |

Full-suite command in this checkout

```sh
PYTHONPATH=/tmp/sensor-review-deps MPLCONFIGDIR=/tmp/sensor-mpl PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider
```

The temporary dependency directory supplied Matplotlib, which was absent from the workspace Python environment. No dependency file changed. The Jev tests stub HTTP, and the KNIME lifecycle and pipeline tests supply subprocess results or controlled stage files.

## Outstanding scope

- The process lock covers inference runs through `pipeline.run`, including CLI or API inference. The protected training and share entry points do not acquire the lock across their transactions. Keep them separate from inference when they use the same I/O directory. The runner verifies that real training input tables exist, while the protected CLI still controls whether those tables were regenerated from the current raw data.
- API request validation and dedicated busy-response mapping are pending any later approved API changes. These changes preserve the existing successful response fields and add provenance fields.
- Windows locking, the college-host KNIME batch and recorded control-switch repeat, live Jev and crewAI, and n8n execution remain unverified. Minimum state occupancy, out-of-range RPM policy, and severity evaluation on independent recordings remain follow-ups.
