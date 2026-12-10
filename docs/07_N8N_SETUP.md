# 07. n8n automation

n8n automates the workflow: it starts a run (by button or every hour), receives the decision and routes it. One n8n execution runs the agents **and** both KNIME workflows: the Python API starts KNIME in batch mode.

```
[Run now] ─┐
           ├─> [Run agentic pipeline: POST /run] ─> [Is it CRITICAL?] ─yes─> [CRITICAL alert message]
[Every hour]┘                                            │ no
                                                         └─> [Is it WATCH?] ─yes─> [WATCH notice]
                                                                  │ no
                                                                  └─> [NORMAL log]
```

## 7.1 Start the Python API (terminal 1)

```bash
# virtual environment active, inside the project folder
python api.py
```

Check: open http://localhost:5000/health in a browser, which should show `{"status": "ok"}`.

## 7.2 Start n8n (terminal 2)

**Option A, simplest (Node.js installed):**

```bash
npx n8n
```

**Option B, Docker:**

```bash
docker run -it --rm -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
```

Open http://localhost:5678 and create the local owner account (stays on your laptop).

## 7.3 Build the workflow (Sana)

Create a new workflow and add these nodes in order:

| # | Node | Settings |
|---|---|---|
| 1 | **Manual Trigger** | none |
| 2 | **Schedule Trigger** | every 1 hour |
| 3 | **HTTP Request** | Method POST; URL `http://localhost:5000/run` (Docker: `http://host.docker.internal:5000/run`); Send Body: JSON `{"input_file": "3E.csv", "reuse_features": true}`; Options → Timeout `900000` |
| 4 | **If** "Is it CRITICAL?" | `{{ $json.action.level }}` is equal to `CRITICAL` |
| 5 | **Gmail** (true branch of 4) | Send message; credential: sign in with Google; To: team email; Subject `URGENT: shaft unbalance`; Message `{{ $json.file }}: P(unbalanced) {{ $json.p_unbalanced }}, severity {{ $json.severity }}. Logs: runs/{{ $json.run_folder }}` |
| 6 | **If** "Is it WATCH?" (false branch of 4) | `{{ $json.action.level }}` is equal to `WATCH` |
| 7 | **Edit Fields (Set)** "WATCH notice" (true branch of 6) | field `notice` = `WATCH: {{ $json.file }} P = {{ $json.p_unbalanced }}` |
| 8 | **Edit Fields (Set)** "NORMAL log" (false branch of 6) | field `log` = `NORMAL: {{ $json.file }}, state {{ $json.operating_state }}` |

Connect both triggers (1 and 2) to the HTTP Request. Save, then export: workflow menu (⋯) → **Download**, and save the file as `n8n/sensor_workflow.json` in the repo.

## 7.4 Run it

- Click **Execute workflow**. The HTTP node can take a few minutes (KNIME runs twice and all five agents run).
- If `KNIME_MODE=manual` is set, the terminal running `api.py` asks you to execute each KNIME workflow (Reset all, then Execute all); it continues by itself when KNIME has written its output files (time limit: `KNIME_TIMEOUT_SECONDS`, 30 min). Give the n8n HTTP Request a long Timeout (e.g. 600000 ms).
- The output shows the decision JSON, and exactly one of the three end nodes turns green.
- A new folder appears in `runs/`.

To analyse a different file, change `"input_file"` in the HTTP node's JSON body. For the demo, run it once with `0E.csv` (NORMAL branch) and once with `4E.csv` (CRITICAL branch). With `"reuse_features": true` the run uses the shared feature files, so it works on an 8 GB laptop without the raw data.

## 7.5 Gmail credential

The first time, the Gmail node asks for a credential: choose **Sign in with Google** and allow n8n to send mail. Use a personal or team Gmail, not the college account if it blocks third-party apps. Test once with `4E.csv` and screenshot the email received.

## 7.6 Schedule

The "Every hour" trigger runs automatically only when the workflow is **Active** (toggle at the top). Leave it inactive during development.

## 7.8 Screenshots for the report

1. the whole workflow canvas
2. an execution of `4E.csv` showing the CRITICAL branch
3. an execution of `0E.csv` showing the NORMAL branch
4. the alert e-mail received
