
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ClassificationResult:
    document_type: str
    score: int
    matched_keywords: list[str]
    review_required: bool


DOCUMENT_RULES = {
    "invoice": {
        "final bill": 4,
        "hospital bill": 4,
        "invoice": 4,
        "bill no": 2,
        "bill number": 2,
        "particulars": 2,
        "amount (rs)": 2,
        "total amount": 2,
        "room rent": 2,
        "nursing charges": 2,
        "pharmacy": 1,
        "grand total": 2,
    },

    "discharge_summary": {
        "discharge summary": 5,
        "date of admission": 2,
        "date of discharge": 2,
        "admission date": 2,
        "discharge date": 2,
        "final diagnosis": 3,
        "clinical findings": 2,
        "treatment given": 2,
        "condition at discharge": 3,
        "discharge advice": 3,
        "follow up": 1,
    },


    "prescription": {
        "prescription": 4,
        "rx": 3,
        "dosage": 2,
        "take one tablet": 3,
        "after food": 1,
        "before food": 1,
        "once daily": 2,
        "twice daily": 2,
        "mbbs": 2,
        "tab ": 2,
        "cap ": 2,
        "mg ": 1,
        "eye drops": 2,
        "sos": 2,
        "times daily": 2,
        "after meals": 1,
        "before meals": 1,
        " x ": 1,
    },



    "lab_report": {
        "precision diagnostics lab": 5,
        "laboratory report": 5,
        "lab report": 5,
        "reference range": 3,
        "specimen": 2,
        "haemoglobin": 3,
        "hemoglobin": 3,
        "total wbc": 3,
        "platelets": 3,
        "creatinine": 3,
        "blood test": 2,
        "test result": 2,
        "pathology": 2,
        "glucose": 1,
        "collected:": 2,
    },

    "member_id_card": {
        "starr health insurance": 5,
        "health insurance card": 5,
        "member id": 4,
        "membership id": 4,
        "insured person": 3,
        "policy holder": 3,
        "policy number": 2,
        "sum insured": 3,
        "valid till": 2,
        "plan:": 2,
        "dob:": 2,
        "member:": 3,
    },

    "medical_report": {
        "medical report": 4,
        "radiology report": 4,
        "ultrasound": 2,
        "x-ray": 2,
        "mri": 2,
        "ct scan": 2,
        "impression": 1,
        "investigation findings": 2,
    },
}


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def classify_document(text: str) -> ClassificationResult:
    normalized = normalize_text(text)

    if not normalized:
        return ClassificationResult(
            document_type="unknown",
            score=0,
            matched_keywords=[],
            review_required=True,
        )

    scores = {}
    matches_by_category = {}

    for category, rules in DOCUMENT_RULES.items():
        score = 0
        matches = []

        for keyword, weight in rules.items():
            if keyword in normalized:
                score += weight
                matches.append(keyword)

        scores[category] = score
        matches_by_category[category] = matches

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    best_category, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score < 3:
        return ClassificationResult(
            document_type="unknown",
            score=best_score,
            matched_keywords=matches_by_category[best_category],
            review_required=True,
        )

    if best_score == second_score:
        return ClassificationResult(
            document_type="ambiguous",
            score=best_score,
            matched_keywords=matches_by_category[best_category],
            review_required=True,
        )

    return ClassificationResult(
        document_type=best_category,
        score=best_score,
        matched_keywords=matches_by_category[best_category],
        review_required=False,
    )
