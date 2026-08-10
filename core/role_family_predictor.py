# ── core/role_family_predictor.py ─────────────────────────────────────────
# Loads the trained RandomForest role-family classifier (core/role_family_
# pipeline.joblib, produced by train_final_ml_pipeline.py — see
# .rocketride-independent Codex ML pipeline) and exposes a single predict
# function for the API layer.
# ──────────────────────────────────────────────────────────────────────────

import os
import joblib
import numpy as np

_ARTIFACT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "role_family_pipeline.joblib")
_artifact = joblib.load(_ARTIFACT_PATH)
_classifier = _artifact["classifier"]
_skill_index = _artifact["skill_index"]


def predict_role_family(skills, top_k=3):
    vector = np.zeros((1, len(_skill_index)), dtype=np.float32)
    known, unknown = [], []
    for skill in skills:
        key = " ".join(skill.strip().lower().split())
        if key in _skill_index:
            vector[0, _skill_index[key]] = 1.0
            known.append(skill)
        else:
            unknown.append(skill)

    if not known:
        return {"predictions": [], "known_skills": [], "unknown_skills": unknown}

    probabilities = _classifier.predict_proba(vector)[0]
    ranked = np.argsort(-probabilities)[:top_k]
    return {
        "predictions": [
            {"role_family": _classifier.classes_[i], "probability": round(float(probabilities[i]), 4)}
            for i in ranked
        ],
        "known_skills": known,
        "unknown_skills": unknown,
    }
