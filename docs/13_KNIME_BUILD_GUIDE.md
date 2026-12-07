# 13. KNIME build guide (node by node)

KNIME is the **data-processing and model-development engine**. Three workflows are built once, in the KNIME window, and then run automatically by the agents (KNIME batch mode).

| Workflow | Job | Reads (from `knime_io/`) | Writes (to `knime_io/`) |
|---|---|---|---|
| `01_feature_engine` | windows, RMS, FFT features | `current_input.csv`, `current_baseline.csv` | `features_input.csv`, `features_baseline.csv` |
| `02_analysis_engine` | speed states (k-Means), z-scores per state, flags with the agent's chosen method, severity prediction | `control.csv`, both feature files, `severity_rf_model.zip` | `window_results.csv`, `states.csv` |
| `03_model_training` | Random Forest severity model | `features_level_0.csv` ... `features_level_4.csv` | `severity_rf_model.zip`, `model_accuracy.csv`, `confusion_matrix.csv` |

**Rule for every node below:** file paths always point into the project's `knime_io` folder. The guide uses `C:\sensor-agentic-workflow\knime_io\`. If your project is somewhere else, use your own path, and use the same folder in every node.

> Column names matter. Python reads the output files by name, so type every name exactly as written here (case-sensitive).

**Time needed:** about 15 minutes for 01, 20 minutes for 03, about 1 hour for 02.

---

## 13.0 Setup (once)

1. Install **KNIME Analytics Platform 5.x** from https://www.knime.com/downloads.
2. Install the Python extension: in KNIME, **Menu (☰) → Install extensions**, search **"KNIME Python Integration"**, install, restart. It ships with its own Python (bundled environment) that already has NumPy and pandas.
3. In the KNIME Space Explorer (left), in **LOCAL**, create a folder **`sensor_project`**. All three workflows go inside it with exactly these names: `01_feature_engine`, `02_analysis_engine`, `03_model_training`.
4. Create the test inputs: in a terminal inside the project, run
   `python main.py make-sample` and copy `data/sample/3E.csv` to `knime_io/current_input.csv` and `data/sample/0E.csv` to `knime_io/current_baseline.csv`. These small files make building fast. The real data is used later.

How to add a node: type its name in the **Node Repository** search box (left) and drag it onto the canvas. Connect by dragging from an output port (right triangle) to an input port (left triangle). Configure by double-clicking (or selecting it and using the right-hand panel).

---

## 13.1 Workflow `01_feature_engine` (3 nodes per file)

```
CSV Reader (current_input.csv)    -> Python Script (window_features.py) -> CSV Writer (features_input.csv)
CSV Reader (current_baseline.csv) -> Python Script (window_features.py) -> CSV Writer (features_baseline.csv)
```

| # | Node | Settings |
|---|---|---|
| 1 | CSV Reader | `...\knime_io\current_input.csv` |
| 2 | Python Script | delete the template code, paste all of `knime/scripts/window_features.py`; environment **Bundled** |
| 3 | CSV Writer | `...\knime_io\features_input.csv`, **If file exists: overwrite** |
| 4-6 | copy nodes 1-3 (select, Ctrl+C, Ctrl+V) | reader: `current_baseline.csv`; writer: `features_baseline.csv` |

What the Python Script node does (each step is commented in the script):
1. drops the first 40,960 readings (10 s of motor start-up),
2. cuts the signal into 2-second windows (8,192 readings),
3. per window: mean and spread of the speed, and the RMS (overall vibration level) of each sensor,
4. per window and sensor: the **FFT**, giving the height of the 1x and 2x peaks and the periodicity.

Why one Python node: KNIME's standard nodes have no FFT; doing windowing, RMS and FFT in one commented
script keeps the workflow short and lets every line be explained (`docs/04_FFT_EXPLAINED.md`).
The script was checked against the reference implementation: identical results.

**Check:** Execute all; three green nodes per row; `features_input.csv` and `features_baseline.csv` appear in `knime_io`.
Label each node (double-click the text under it), e.g. "Read raw sensor file", "Windows + RMS + FFT", "Save features".

Optional for the report: a **Line Plot** after the Python Script node, x = `window_id`, y = `Vibration_1_amp_1x` and `rpm_mean`.

---

## 13.2 Workflow `03_model_training` (8 nodes)

`python main.py train-model` first runs workflow 01 on each of 0E..4E and then writes one table,
`knime_io/features_all_levels.csv`, with two extra columns: `level` (true unbalance level 0-4, from the file name)
and `block` (30-second block number mod 3).

```
CSV Reader -> Number to String -> Row Splitter --(test)--> Random Forest Predictor -> Scorer -> CSV Writer x2
                                              \--(train)-> Random Forest Learner --^ \-> Model Writer
```

| # | Node | Settings |
|---|---|---|
| 1 | CSV Reader | `...\knime_io\features_all_levels.csv` |
| 2 | Number to String | column `level` only (the Random Forest needs the target as a category) |
| 3 | Row Splitter | column `block` **equals** `2` -> first output = **test**, second output = **train** |
| 4 | Random Forest Learner | input = train. Target: `level`. Features (include only): `rpm_mean`, `Vibration_k_rms`, `Vibration_k_amp_1x`, `Vibration_k_amp_2x` for k = 1, 2, 3. 100 models. Tick **static random seed** |
| 5 | Random Forest Predictor | model from 4, data = test; keep the column name `Prediction (level)` |
| 6 | Scorer | first column `level`, second `Prediction (level)` |
| 7 | CSV Writer | Scorer **top** output -> `...\knime_io\confusion_matrix.csv`, tick **Write row ID**, overwrite |
| 8 | CSV Writer | Scorer **bottom** output -> `...\knime_io\model_accuracy.csv`, overwrite |
| 9 | Model Writer | model from 4 -> `...\knime_io\severity_rf_model.zip`, overwrite |

Why every third 30-second block is the test set: neighbouring 2-second windows are near-copies, and the
speed changes over a recording, so this split tests on unseen data across all speeds.

**Check:** Execute all; open the Scorer's view (right-click -> view) and note the accuracy.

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

For building, create a test control file: run `python main.py run --input data/sample/3E.csv --knime-mode manual --offline` and, when it asks for `02_analysis_engine`, build this workflow (control.csv is already written at that point), execute it, then press Enter.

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
4. If batch mode gives trouble, use `--knime-mode manual`: Python tells you which workflow to execute and waits for Enter. Same results, one click per step.

Batch logs are saved as `knime_io/<workflow>_batch.log`.

## 13.5 Export the workflows to GitHub

For each workflow: right-click in the Space Explorer → **Export** → save as `knime/workflows/01_feature_engine.knwf` (and so on) inside the repo, then commit. Examiners can import the `.knwf` files into their own KNIME.
