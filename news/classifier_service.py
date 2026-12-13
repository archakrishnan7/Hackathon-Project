from pathlib import Path

import joblib
from django.conf import settings


DISCLAIMER = (
    "This prediction is generated from synthetic training data "
    "and is not confirmation of factual truth."
)


def get_model_path():
    return Path(settings.BASE_DIR) / "models" / "truthly_news_classifier.joblib"


def predict_text(text):
    cleaned = (text or "").strip()
    if not cleaned:
        return {
            "status": "no_text",
            "outcome": "",
            "detail": "Text classifier cannot assess this media by itself — review needed.",
        }

    model_path = get_model_path()
    if not model_path.exists():
        return {
            "status": "not_trained",
            "outcome": "",
            "detail": "classifier not trained yet",
        }

    try:
        pipeline = joblib.load(model_path)
        prediction = str(pipeline.predict([cleaned])[0]).strip().upper()
    except Exception:
        return {
            "status": "model_error",
            "outcome": "",
            "detail": "classifier not trained yet",
        }

    if prediction not in {"REAL", "FAKE"}:
        return {
            "status": "model_error",
            "outcome": "",
            "detail": "classifier not trained yet",
        }

    return {
        "status": "demo_real" if prediction == "REAL" else "demo_fake",
        "outcome": f"Demo model prediction: {prediction}",
        "detail": DISCLAIMER,
    }
