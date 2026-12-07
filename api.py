"""
api.py
======
A tiny web server so that n8n (the automation tool) can start the workflow.

n8n cannot call Python functions directly, but it can send a web request.
So this file opens two addresses on your laptop:

    GET  http://localhost:5000/health   -> {"status": "ok"}           (is the server up?)
    POST http://localhost:5000/run      -> runs the whole pipeline and returns the decision JSON

POST body (all optional):
    {"input_file": "3E.csv", "baseline_file": "0E.csv", "offline": false, "reuse_features": true}

The pipeline itself starts KNIME in batch mode (config.KNIME_MODE), so a
single click in n8n runs agents + KNIME end to end.

Start it with:   python api.py
"""

from flask import Flask, jsonify, request

import config
from src.pipeline import run

app = Flask(__name__)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/run")
def run_workflow():
    body = request.get_json(silent=True) or {}
    input_path = config.DATA_DIR / body.get("input_file", "3E.csv")
    baseline_path = config.DATA_DIR / body.get("baseline_file", config.BASELINE_FILE)
    offline = bool(body.get("offline", False))
    try:
        result = run(input_path, baseline_path,
                     use_llm=False if offline else None,
                     use_jev=False if offline else None,
                     reuse_features=bool(body.get("reuse_features", False)))
        return jsonify(result)
    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 404
    except RuntimeError as error:                 # KNIME did not finish
        return jsonify({"error": str(error)}), 500


if __name__ == "__main__":
    # host 0.0.0.0 lets n8n running inside Docker reach it via host.docker.internal
    app.run(host="0.0.0.0", port=5000, debug=False)
