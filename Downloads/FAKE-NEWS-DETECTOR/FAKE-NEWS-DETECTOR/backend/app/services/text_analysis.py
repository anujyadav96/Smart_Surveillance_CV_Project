"""Sentiment + heuristic language indicators.

These are simple, transparent rules shown to the user as *indicators*.
They are NOT inputs to the ML model and do not decide the prediction.
"""
import re

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_vader = SentimentIntensityAnalyzer()

_PATTERNS = [
    ("Clickbait phrasing", r"\b(you won'?t believe|shocking|jaw[- ]dropping|what happens next|will blow your mind|goes viral)\b",
     "Attention-grabbing phrases often used to drive clicks."),
    ("Urgent sharing demands", r"\b(share (this )?(before|now)|share if you|spread the word|before it'?s (deleted|removed|banned))\b",
     "Pressure to share quickly, before the claim can be checked."),
    ("Conspiracy framing", r"\b(cover[- ]?up|covered up|deep state|they don'?t want you to know|hidden truth|wake up|hoax)\b",
     "Language that frames events as hidden or suppressed."),
    ("Absolute claims", r"\b(100% (proof|true|certain)|undeniable|irrefutable|proven fact|guaranteed|everyone knows)\b",
     "Sweeping certainty without qualification."),
    ("Vague sourcing", r"\b(sources say|insiders say|experts say|some people say|anonymous sources?|it is (said|believed) that)\b",
     "Claims attributed to unnamed people or groups."),
    ("Distrust of media", r"\b(mainstream media|msm|fake media|lamestream|media won'?t tell you)\b",
     "Blanket statements discrediting news outlets."),
]


def analyze_sentiment(text: str) -> dict:
    compound = _vader.polarity_scores(text[:5000])["compound"]
    label = "Positive" if compound >= 0.05 else "Negative" if compound <= -0.05 else "Neutral"
    return {"label": label, "score": round(compound, 3)}


def find_patterns(text: str) -> list[dict]:
    found = []
    for name, regex, desc in _PATTERNS:
        matches = re.findall(regex, text, flags=re.I)
        if matches:
            found.append({"pattern": name, "count": len(matches), "description": desc})
    words = re.findall(r"[A-Za-z]{3,}", text)
    caps = [w for w in words if w.isupper()]
    if len(words) >= 20 and len(caps) / len(words) > 0.15:
        found.append({"pattern": "Excessive capitalisation", "count": len(caps),
                      "description": "A large share of the words are written in ALL CAPS."})
    excl = text.count("!")
    if excl >= 3:
        found.append({"pattern": "Heavy exclamation use", "count": excl,
                      "description": "Repeated exclamation marks add emotional emphasis."})
    return found
