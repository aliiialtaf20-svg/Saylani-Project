"""Lightweight AI-style complaint analysis for the CivicEye AI prototype.

This transparent baseline uses keyword signals and priority rules. It is not a
physical gas/fire detector and must not replace emergency-service verification.
"""

CATEGORY_KEYWORDS = {
    "Gas Leakage": ["gas", "leak", "smell", "sui gas", "pipeline", "cylinder"],
    "Fire Emergency": ["fire", "flame", "smoke", "burning", "aag", " आग"],
    "Water Supply": ["water", "pani", "supply", "shortage", "no water", "pipe burst"],
    "Electricity": ["electricity", "electric", "light", "power", "wire", "spark", "bijli"],
    "Road Damage": ["road", "pothole", "street", "damage", "broken road", "khadda"],
}

URGENT_TERMS = ["fire", "flame", "smoke", "gas", "leak", "spark", "shock", "explosion", "aag"]


def analyze_complaint(description: str, selected_category: str = "Auto Detect") -> dict:
    """Classify complaint text and estimate priority using explainable rules."""
    text = (description or "").lower()
    scores = {
        category: sum(1 for word in words if word in text)
        for category, words in CATEGORY_KEYWORDS.items()
    }
    detected = max(scores, key=scores.get) if max(scores.values(), default=0) else "General Complaint"
    category = selected_category if selected_category != "Auto Detect" else detected

    urgent_hits = [term for term in URGENT_TERMS if term in text]
    if category in ("Gas Leakage", "Fire Emergency") or urgent_hits:
        priority = "High"
        reason = "Potential immediate safety risk detected in the report."
    elif category in ("Electricity", "Water Supply"):
        priority = "Medium"
        reason = "Service disruption or possible infrastructure issue reported."
    else:
        priority = "Low"
        reason = "No immediate danger keywords detected; review is still required."

    return {
        "category": category,
        "priority": priority,
        "reason": reason,
        "keyword_matches": urgent_hits,
        "confidence_note": "Prototype text-based estimate; human/admin verification required.",
    }
