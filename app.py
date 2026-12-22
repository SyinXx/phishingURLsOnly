import json
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

from feature_extractor import extract_url_features

app = Flask(__name__)
MODEL_PATH = Path("models/phishing_model.joblib")
COLS_PATH = Path("models/feature_schema.json")

bundle = joblib.load(MODEL_PATH)

if isinstance(bundle, dict):
    pipeline = (
        bundle.get("pipeline")
        or bundle.get("model")
        or bundle.get("estimator")
        or bundle.get("clf")
    )
    scaler = bundle.get("scaler")
    if pipeline is None:
        raise ValueError(f"No estimator found in joblib dict. Keys: {list(bundle.keys())}")
else:
    pipeline = bundle
    scaler = None

schema_raw = json.loads(COLS_PATH.read_text(encoding="utf-8"))
if isinstance(schema_raw, list):
    feature_cols = schema_raw
elif isinstance(schema_raw, dict):
    feature_cols = (
        schema_raw.get("features")
        or schema_raw.get("columns")
        or (bundle.get("features") if isinstance(bundle, dict) else None)
        or list(schema_raw.keys())
    )
else:
    raise ValueError("Unsupported feature_schema.json format")


def risk_tier(prob: float) -> str:
    if prob >= 0.75:
        return "high"
    if prob >= 0.40:
        return "medium"
    return "low"


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/scan")
def scan_url():
    payload = request.get_json(silent=True) or {}
    url = (payload.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        return jsonify({"error": "Provide a valid http:// or https:// URL"}), 400

    row = extract_url_features(url, feature_cols)
    X = pd.DataFrame([row]).reindex(columns=feature_cols)
    if scaler is not None:
        X = scaler.transform(X)

    if hasattr(pipeline, "predict_proba"):
        phish_prob = float(pipeline.predict_proba(X)[0][1])
    else:
        pred = float(pipeline.predict(X)[0])
        phish_prob = min(max(pred, 0.0), 1.0)

    score = round(phish_prob * 100, 1)

    return jsonify({
        "url": url,
        "is_danger": phish_prob >= 0.5,
        "phishing_score": score,
        "risk_level": risk_tier(phish_prob),
        "category": "phishing_suspected" if phish_prob >= 0.5 else "legitimate_or_unknown",
        "malware_family": None,
        "note": "URL/feature ML score only; malware family requires sandbox/TI integration.",
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=3000, debug=True)