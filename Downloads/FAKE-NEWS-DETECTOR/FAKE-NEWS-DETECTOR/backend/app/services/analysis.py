"""Orchestrates one full analysis: ML prediction + explanation + indicators + fact-check."""
from urllib.parse import urlparse

from app.database.mongo import get_db, serialize, utcnow
from app.services import factcheck_service, ml_service, text_analysis

LIMITATIONS = (
    "This is a statistical classification of writing patterns learned from a labelled dataset. "
    "It cannot verify facts, and it can be wrong, especially for news types, topics or time periods "
    "that differ from its training data. Always confirm important claims with trusted sources."
)


def build_explanation(result: dict) -> str:
    words = [k["word"] for k in result["keywords"] if k["direction"] == result["raw_label"].lower()][:5]
    base = (f"The {result['model_name']} model scored this text {result['probabilities']['real']}% Real / "
            f"{result['probabilities']['fake']}% Fake. ")
    if result["prediction"] == "Inconclusive":
        base += "The scores are too close to call, so the result is marked inconclusive. "
    if words:
        base += f"The words that pushed the score most toward '{result['raw_label']}' were: {', '.join(words)}. "
    base += "These weights come directly from the trained model's coefficients."
    return base


def source_verification(source_url: str | None, https: bool | None) -> dict:
    if not source_url:
        return {"status": "Source unknown", "domain": None, "https": None,
                "detail": "No source link was provided, so the publisher could not be checked."}
    return {"status": "Source not independently rated", "domain": urlparse(source_url).hostname, "https": https,
            "detail": "This app has no publisher-credibility database. The domain and HTTPS status are facts "
                      "about the link only and say nothing about reliability."}


def run_analysis(user_id: str, text: str, headline: str | None = None, source_url: str | None = None,
                 source_type: str = "text", https: bool | None = None) -> dict:
    predictor = ml_service.get_predictor()  # raises ModelNotTrainedError if no model
    full_text = f"{headline}. {text}" if headline else text
    result = predictor.predict(full_text)
    fc_query = (headline or text)[:200]
    fact = factcheck_service.search_claims(fc_query)
    doc = {
        "user_id": user_id,
        "headline": headline,
        "input_text": text,
        "source_url": source_url,
        "source_type": source_type,
        "prediction": result["prediction"],
        "raw_label": result["raw_label"],
        "confidence": result["confidence"],
        "probabilities": result["probabilities"],
        "model_name": result["model_name"],
        "model_version": result["model_version"],
        "keywords": result["keywords"],
        "sentiment": text_analysis.analyze_sentiment(full_text),
        "suspicious_patterns": text_analysis.find_patterns(full_text),
        "explanation": build_explanation(result),
        "limitations": LIMITATIONS,
        "source_verification": source_verification(source_url, https),
        "fact_check": fact,
        "created_at": utcnow(),
    }
    inserted = get_db().news_analysis.insert_one(doc)
    doc["_id"] = inserted.inserted_id
    return serialize(doc)
