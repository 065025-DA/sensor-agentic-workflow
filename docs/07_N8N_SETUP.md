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

## 7.3 Import the workflow

1. In n8n: **Workflows → Create Workflow**, then the **⋯** menu (top right) → **Import from File**.
2. Choose `n8n/sensor_workflow.json`.
3. **Docker users only:** open the node "Run agentic pipeline (Python API)" and change the URL to `http://host.docker.internal:5000/run`. Docker cannot see `localhost` on your laptop.
4. Click **Save**.

## 7.4 Run it

- Click **Execute workflow**. The HTTP node can take a few minutes (KNIME runs twice and all five agents run).
- If `KNIME_MODE=manual` is set, the terminal running `api.py` asks you to execute each KNIME workflow and press Enter there.
- The output shows the decision JSON, and exactly one of the three end nodes turns green.
- A new folder appears in `runs/`.

To analyse a different file, open the HTTP node and change `"input_file": "3E.csv"` in the JSON body. For the demo, run it once with `0E.csv` (NORMAL branch) and once with `4E.csv` (CRITICAL branch).

## 7.5 Make the alert real (optional, adds "utility" marks)

Replace or follow the "CRITICAL alert message" node with a **Gmail**, **Slack** or **Microsoft Teams** node, and use `{{ $json.alert }}` as the message text. The workflow then e-mails the maintenance team when the shaft is unbalanced.

## 7.6 Schedule

The "Every hour" trigger runs automatically only when the workflow is **Active** (toggle at the top). Leave it inactive during development.

## 7.7 If the import fails

Build the same five nodes by hand: Manual Trigger, HTTP Request (POST, JSON body as above, timeout 900000 ms), IF (`{{ $json.action.level }}` equals `CRITICAL`), a second IF (equals `WATCH`), and three **Edit Fields (Set)** nodes.

## 7.8 Screenshots for the report

1. the whole workflow canvas
2. an execution of `4E.csv` showing the CRITICAL branch
3. an execution of `0E.csv` showing the NORMAL branch
