# 13. KNIME build guide (node by node)

KNIME is the **data-processing and model-development engine**. Three workflows are built once, in the KNIME window, and then run automatically by the agents (KNIME batch mode).

| Workflow | Job | Reads (from `knime_io/`) | Writes (to `knime_io/`) |
|---|---|---|---|
| `01_feature_engine` | windows, RMS, FFT features | `current_input.csv`, `current_baseline.csv` | `features_input.csv`, `features_baseline.csv` |
| `02_analysis_engine` | speed states (k-Means), z-scores per state, flags with the agent's chosen method, severity prediction | `control.csv`, both feature files, `severity_rf_model.zip` | `window_results.csv`, `states.csv` |
| `03_model_training` | Random Forest severity model | `features_level_0.csv` ... `features_level_4.csv` | `severity_rf_model.zip`, `model_accuracy.csv`, `confusion_matrix.csv` |

**Rule for every node below:** file paths always point into the project's `knime_io` folder. The guide uses `C:\sensor-agentic-workflow\knime_io\`. If your project is somewhere else, use your own path, and use the same folder in every node.

> Column names matter. Python reads the output files by name, so type every name exactly as written here (case-sensitive).

**Time needed:** about 1.5 hours for all three workflows, building them together on one laptop.

---

## 13.0 Setup (once)

1. Install **KNIME Analytics Platform 5.x** from https://www.knime.com/downloads.
2. Install the Python extension: in KNIME, **Menu (☰) → Install extensions**, search **"KNIME Python Integration"**, install, restart. It ships with its own Python (bundled environment) that already has NumPy and pandas.
3. In the KNIME Space Explorer (left), in **LOCAL**, create a folder **`sensor_project`**. All three workflows go inside it with exactly these names: `01_feature_engine`, `02_analysis_engine`, `03_model_training`.
4. Create the test inputs: in a terminal inside the project, run
   `python main.py make-sample` and copy `data/sample/3E.csv` to `knime_io/current_input.csv` and `data/sample/0E.csv` to `knime_io/current_baseline.csv`. These small files make building fast. The real data is used later.

How to add a node: type its name in the **Node Repository** search box (left) and drag it onto the canvas. Connect by dragging from an output port (right triangle) to an input port (left triangle). Configure by double-clicking (or selecting it and using the right-hand panel).

---

## 13.1 Workflow `01_feature_engine`

```
CSV Reader (baseline) ──> [Window Features] ──> CSV Writer (features_baseline.csv)
CSV Reader (input)    ──> [Window Features] ──> CSV Writer (features_input.csv)

Inside the component "Window Features":
  Column Filter -> Row Filter -> Math Formula ─┬─> GroupBy -> Column Renamer -> Row Filter ─┐
                                               └─> Python Script (FFT) ─────────────────────┴─> Joiner -> Column Filter
```

Build the inside chain first on the **input** reader, then turn it into a component and copy it.

### Node 1. CSV Reader: "Read input"
- File: `C:\sensor-agentic-workflow\knime_io\current_input.csv`
- Check that the preview shows the columns `V_in, Measured_RPM, Vibration_1, Vibration_2, Vibration_3`.

### Node 2. Column Filter
- Include: `Measured_RPM, Vibration_1, Vibration_2, Vibration_3`. Exclude `V_in` (not needed).

### Node 3. Row Filter: "Skip motor start-up"
- Criterion: **Row number**, operator **greater than**, value **40960**.
- Why: 10 s x 4096 samples/s = 40960 rows of start-up are dropped (same as `SKIP_SECONDS` in config.py).

### Node 4. Math Formula: "Window number"
- Expression: `floor($$ROWINDEX$$ / 8192)`
- **Append column**: `window_id`; tick **Convert to Int**.
- Why: `$$ROWINDEX$$` is the row's position (0, 1, 2, ...). Dividing by 8192 (2 s x 4096) and rounding down gives 0 for the first 8192 rows, 1 for the next 8192, and so on. Every row now knows which 2-second window it belongs to.

### Node 5. GroupBy: "Per-window speed and RMS" (connect from Node 4)
- Groups tab: group column **`window_id`**.
- Manual Aggregation tab, add:

| Column | Aggregation |
|---|---|
| Measured_RPM | Mean |
| Measured_RPM | Standard deviation |
| Measured_RPM | Count |
| Vibration_1 | Standard deviation |
| Vibration_2 | Standard deviation |
| Vibration_3 | Standard deviation |

- Column naming: **Aggregation method (column name)** (default).
- Why standard deviation = RMS: the RMS of a signal after removing its average is mathematically equal to its standard deviation. So the native GroupBy node computes the "overall vibration level" of each window.

### Node 6. Column Renamer
| Old name | New name |
|---|---|
| Mean(Measured_RPM) | `rpm_mean` |
| Standard deviation(Measured_RPM) | `rpm_std` |
| Count(Measured_RPM) | `n_samples` |
| Standard deviation(Vibration_1) | `Vibration_1_rms` |
| Standard deviation(Vibration_2) | `Vibration_2_rms` |
| Standard deviation(Vibration_3) | `Vibration_3_rms` |

### Node 7. Row Filter: "Complete windows only"
- Column `n_samples`, operator **equals**, value **8192**. (Drops the short last window.)

### Node 8. Python Script: "FFT features" (connect from **Node 4**, not from 7)
- Open the node, delete the template code, paste the whole of **`knime/scripts/fft_features.py`**.
- Python environment: **Bundled** (default).
- Run it once inside the editor (▶). The output should have columns `window_id, Vibration_1_amp_1x, Vibration_1_amp_2x, Vibration_1_periodicity, ...`.
- Why Python here: KNIME's core nodes have no FFT. The FFT runs **inside KNIME** in this node, using NumPy. Explained line by line in `docs/04_FFT_EXPLAINED.md`.

### Node 9. Joiner
- Top input: Node 7 (speed + RMS). Bottom input: Node 8 (FFT features).
- Join columns: `window_id` = `window_id`. Include in output: **matching rows** only (inner join).
- Duplicate `window_id`: tick "**Merge join columns**".

### Node 10. Column Filter
- Exclude `n_samples`. Keep everything else.
- Final columns: `window_id, rpm_mean, rpm_std, Vibration_k_rms, Vibration_k_amp_1x, Vibration_k_amp_2x, Vibration_k_periodicity` (k = 1, 2, 3).

### Make it a component
Select Nodes 2 to 10, right-click → **Create component** → name it **`Window Features`**. Then:
- connect it to a **CSV Writer**: file `...\knime_io\features_input.csv`, **If file exists: overwrite**.
- copy and paste the component, add **CSV Reader** for `...\knime_io\current_baseline.csv`, connect it, and add a **CSV Writer** for `...\knime_io\features_baseline.csv` (overwrite).

### Optional view for the report
Add a **Line Plot** after the input component: x = `window_id`, y = `Vibration_1_amp_1x` and `rpm_mean`. Screenshot it: it shows the 1x peak following the speed.

**Check:** Execute all (⏩). All nodes turn green and the two feature CSVs appear in `knime_io`. Save.

---

## 13.2 Workflow `03_model_training` (build this second, it creates the model that 02 uses)

First create its inputs: in a terminal run `python main.py train-model --folder data/sample --knime-mode manual`. It copies each sample file in turn and asks you to execute `01_feature_engine` five times (Python continues by itself each time the feature files appear), producing `features_level_0.csv` ... `features_level_4.csv`. It then asks you to run `03_model_training`: build it now and execute it; Python waits up to 30 minutes (`KNIME_TIMEOUT_SECONDS`) for its output files.

```
5 x CSV Reader -> 5 x Constant Value Column -> Concatenate -> Math Formula (block) -> Row Splitter
     Row Splitter (train) -> Random Forest Learner ─┬─> Model Writer
     Row Splitter (test)  ─────────────────────────>┴─> Random Forest Predictor -> Scorer -> 2 x CSV Writer
```

| # | Node | Settings |
|---|---|---|
| 1-5 | CSV Reader x5 | `...\knime_io\features_level_0.csv` ... `features_level_4.csv` |
| 6-10 | Constant Value Column x5 | new column `level`, type **String**, value `0`, `1`, `2`, `3`, `4` (one per reader) |
| 11 | Concatenate | click **+** to add ports until it has 5 inputs; connect all five |
| 12 | Math Formula | expression `floor($window_id$ / 15) - 3 * floor($window_id$ / 45)`, append column `block`, Convert to Int. This numbers 30-second blocks 0, 1, 2, 0, 1, 2 ... |
| 13 | Row Splitter | column `block` **equals** `2` → first output = **test** (every third block), second output = **train** |
| 14 | Random Forest Learner | input = train. Target: `level`. Features (include only): `rpm_mean, Vibration_1_rms, Vibration_2_rms, Vibration_3_rms, Vibration_1_amp_1x, Vibration_2_amp_1x, Vibration_3_amp_1x, Vibration_1_amp_2x, Vibration_2_amp_2x, Vibration_3_amp_2x`. Number of models 100. Tick **static random seed**. |
| 15 | Random Forest Predictor | model from 14, data = test. Keep default prediction column name `Prediction (level)`. |
| 16 | Scorer | first column `level`, second column `Prediction (level)` |
| 17 | CSV Writer | Scorer **top** output (confusion matrix) → `...\knime_io\confusion_matrix.csv`, tick **Write row ID**, overwrite |
| 18 | CSV Writer | Scorer **bottom** output (accuracy statistics) → `...\knime_io\model_accuracy.csv`, overwrite |
| 19 | Model Writer | model from 14 → `...\knime_io\severity_rf_model.zip`, overwrite |

Why a block split: neighbouring 2-second windows are near-copies, so a random split would overstate accuracy. Every third 30-second block is held out for testing, covering all speeds.

**Check:** Execute all. Open the Scorer view (right-click → view) and note the accuracy for the report. Save. As soon as the model and the two CSVs are written, Python writes `knime_io/severity_model_report.md`.

---

## 13.3 Workflow `02_analysis_engine`

```
CSV Reader (control) -> Table Row to Variable ················ (variables) ··········> 3 x Rule Engine
CSV Reader (features_baseline) -> k-Means ─┬─> GroupBy (stats per Cluster) ─────────┐
                                          ├─> GroupBy (centre per Cluster) -> Column Renamer -> CSV Writer (states.csv)
                                          └─> PMML model ─> Cluster Assigner <- CSV Reader (features_input)
Cluster Assigner -> Joiner (with stats) -> 6 x Math Formula (z) -> 3 x Rule Engine (flag)
                 -> Random Forest Predictor (<- Model Reader) -> Column Filter -> CSV Writer (window_results.csv)
```

### Nodes 1-2. Control
- **CSV Reader** `...\knime_io\control.csv`. It holds one row: `method_1, method_2, method_3, z_threshold, window_samples, skip_samples, sampling_rate`. Python writes it: **this is how the Strategy Advisor agent steers KNIME.**
- **Table Row to Variable**: include all columns. Its red variable port output carries `method_1` ... and `z_threshold` as flow variables.

For building, create a test control file: run `python main.py run --input data/sample/3E.csv --knime-mode manual --offline` and, when it asks for `02_analysis_engine`, build this workflow (control.csv is already written at that point), execute it; Python continues when `window_results.csv` and `states.csv` appear.

### Node 3. CSV Reader: `...\knime_io\features_baseline.csv`

### Node 4. k-Means: "Speed states"
- Number of clusters: **3**. Columns: include **only `rpm_mean`**. Tick **Use static random seed**.
- Output: the baseline windows with a new column `Cluster` (`cluster_0`, `cluster_1`, `cluster_2`), plus a PMML cluster model (bottom port).
- Why: finds the healthy machine's normal speed states (low / medium / high). Python later names them by speed.

### Node 5. GroupBy: "Healthy statistics per state" (from k-Means labelled output)
- Group: `Cluster`. Manual aggregation, **Mean** and **Standard deviation** of each of:
  `Vibration_1_rms, Vibration_2_rms, Vibration_3_rms, Vibration_1_amp_1x, Vibration_2_amp_1x, Vibration_3_amp_1x` (12 rows).
- Keep default naming, for example `Mean(Vibration_1_rms)` and `Standard deviation(Vibration_1_rms)`.

### Nodes 6-8. States table for Python
- **GroupBy** (from k-Means labelled output): group `Cluster`, aggregation **Mean** of `rpm_mean`.
- **Column Renamer**: `Mean(rpm_mean)` → `rpm_centre`.
- **CSV Writer**: `...\knime_io\states.csv`, overwrite.

### Node 9. CSV Reader: `...\knime_io\features_input.csv`

### Node 10. Cluster Assigner
- Inputs: PMML model from k-Means (bottom port) + Node 9 data. Adds `Cluster` to every input window: each window gets the speed state of the nearest centre.

### Node 11. Joiner
- Top: Cluster Assigner output. Bottom: Node 5 statistics. Join on `Cluster` = `Cluster`, matching rows only, merge join columns.
- Now every input window sits next to the healthy mean/std **of its own speed state**.

### Nodes 12-17. Math Formula x6: z-scores
Each: **Append column** with the name given.

| New column | Expression |
|---|---|
| `z_rms_1` | `($Vibration_1_rms$ - $Mean(Vibration_1_rms)$) / $Standard deviation(Vibration_1_rms)$` |
| `z_rms_2` | same with `2` |
| `z_rms_3` | same with `3` |
| `z_fft_1` | `($Vibration_1_amp_1x$ - $Mean(Vibration_1_amp_1x)$) / $Standard deviation(Vibration_1_amp_1x)$` |
| `z_fft_2` | same with `2` |
| `z_fft_3` | same with `3` |

Tip: insert column names by double-clicking them in the node's column list instead of typing.

`z_rms` is the **z-score method** (overall loudness). `z_fft` is the **FFT method** (the 1x peak). Both are compared with healthy windows of the same speed state.

### Nodes 18-20. Rule Engine x3: flags using the agent's decision
Connect the **variable port** (red circle) of Table Row to Variable to each Rule Engine (drag the red output onto the top-left corner of the node). Then, for thread 1, append column `flag_1` with:

```
$${Smethod_1}$$ = "fft" AND $z_fft_1$ > $${Dz_threshold}$$ => 1
$${Smethod_1}$$ = "zscore" AND $z_rms_1$ > $${Dz_threshold}$$ => 1
TRUE => 0
```

Repeat for `flag_2` (with `method_2`, `z_fft_2`, `z_rms_2`) and `flag_3`.

Why this matters: **these three nodes are where the agent's strategy decision takes effect.** If the Strategy Advisor wrote `fft` for a thread, KNIME flags windows by the FFT z-score; if it wrote `zscore`, by the RMS z-score.

(If a variable name shows a different type letter in the variable list, use that letter: S = string, D = double, I = integer.)

### Nodes 21-22. Severity prediction
- **Model Reader**: `...\knime_io\severity_rf_model.zip` (made by workflow 03).
- **Random Forest Predictor**: model from the Model Reader, data from the last Rule Engine. Adds `Prediction (level)`.

### Node 23. Column Filter
Include exactly: `window_id, rpm_mean, Cluster, Vibration_1_rms, Vibration_2_rms, Vibration_3_rms, Vibration_1_amp_1x, Vibration_2_amp_1x, Vibration_3_amp_1x, z_rms_1, z_rms_2, z_rms_3, z_fft_1, z_fft_2, z_fft_3, flag_1, flag_2, flag_3, Prediction (level)`.

### Node 24. CSV Writer: `...\knime_io\window_results.csv`, overwrite.

**Check:** Execute all, all green, `window_results.csv` and `states.csv` written. Save.

### Optional (adds marks): proof that states matter
Add a **GroupBy with no group column** on the baseline (Mean and Standard deviation of the three `_rms` columns), a **Column Renamer** to `g_mean_1, g_std_1, ...`, a **Cross Joiner** with the main table, and three **Math Formula** nodes `z_global_k = ($Vibration_k_rms$ - $g_mean_k$) / $g_std_k$`. Keep `z_global_1..3` in the Column Filter. The Signal Analyst then reports how many windows look "abnormal" when speed states are ignored.

---

## 13.4 Run everything from Python

After the three workflows exist and are saved:

1. In `.env` set:
   ```
   KNIME_EXECUTABLE=C:\Program Files\KNIME\knime.exe
   KNIME_WORKFLOWS_DIR=C:\Users\<you>\knime-workspace\sensor_project
   ```
   (Find the workspace path: in KNIME, the LOCAL space; default is `knime-workspace` in your user folder.)
2. `python main.py check`: the program and all three workflows show **found**.
3. Batch mode test: `python main.py run --input data/sample/3E.csv --offline`. KNIME runs in the background, with no window.
4. If batch mode gives trouble, use `--knime-mode manual`: Python tells you which workflow to execute and waits for its output files. Same results, one click per step.

Batch logs are saved as `knime_io/<workflow>_batch.log`.

## 13.5 Export the workflows to GitHub

For each workflow: right-click in the Space Explorer → **Export** → save as `knime/workflows/01_feature_engine.knwf` (and so on) inside the repo, then commit. Examiners can import the `.knwf` files into their own KNIME.
