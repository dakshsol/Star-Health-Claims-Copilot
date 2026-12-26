from __future__ import annotations

from datetime import date
from typing import Any


POLICY_CONFIG = {
    "smart_policy_wording": {
        "room_limit_type": "percentage",
        "room_limit": 0.01,
        "icu_limit": 0.02,
        "cataract_cap": 40000,
        "copay": 0.10,
        "copay_age": 61,
    },
    "family_policy_wording": {
        "room_limit_type": "fixed",
        "room_limit": 6000,
        "icu_limit": 12000,
        "cataract_cap": 35000,
        "copay": 0,
        "copay_age": None,
    },
    "senior_policy_wording": {
        "room_limit_type": "fixed",
        "room_limit": 5000,
        "icu_limit": 10000,
        "cataract_cap": 30000,
        "copay": 0.20,
        "copay_age": None,
    },
}

NON_PAYABLE_KEYWORDS = (
    "attendant diet",
    "attendant charge",
    "gloves",
    "telephone",
    "cosmetic",
    "documentation",
    "admission kit",
    "toiletries",
    "attendan",
    "diet charges for",
)

ROOM_RATIO_KEYWORDS = (
    "nursing",
    "doctor visit",
    "doctor charge",
    "surgeon",
    "anaesthetist",
    "operation theatre",
    "ot charge",
)


# def calculate_age(dob: str, admission: str) -> int | None:
#     try:
#         birth = date.fromisoformat(dob)
#         admitted = date.fromisoformat(admission)
#         return admitted.year - birth.year - (
#             (admitted.month, admitted.day) < (birth.month, birth.day)
#         )
#     except (TypeError, ValueError):
#         return None

def calculate_age(dob: str | dict, admission: str | dict) -> int | None:
    try:
        if isinstance(dob, dict):
            dob = dob.get("normalized") or dob.get("raw")

        if isinstance(admission, dict):
            admission = admission.get("normalized") or admission.get("raw")

        birth = date.fromisoformat(dob)
        admitted = date.fromisoformat(admission)

        return admitted.year - birth.year - (
            (admitted.month, admitted.day) < (birth.month, birth.day)
        )
    except (TypeError, ValueError):
        return None

# def evaluate_claim(
#     records: list[dict[str, Any]],
# ) -> dict[str, Any]:
#     warnings = []
#     deductions = []
#     evidence = []

#     member = next(
#         (r["fields"] for r in records
#          if r.get("document_type") == "member_id_card"),
#         {},
#     )

#     invoice = next(
#         (r["fields"] for r in records
#          if r.get("document_type") == "invoice"),
#         {},
#     )

#     discharge = next(
#         (r["fields"] for r in records
#          if r.get("document_type") == "discharge_summary"),
#         {},
#     )


#     plan = member.get("plan")

#     PLAN_MAPPING = {
#     "starr smart health": "smart_policy_wording",
#     "starr family floater": "family_policy_wording",
#     "starr senior care": "senior_policy_wording",
# }

#     policy_key = PLAN_MAPPING.get((plan or "").strip().lower())

#     if not policy_key:
#         warnings.append("Policy plan missing or unrecognized.")

#     total = invoice.get("total_amount")
#     line_items = invoice.get("line_items") or []

#     if total is None or not line_items:
#         warnings.append("Invoice total or line items missing.")

#     if not member.get("sum_insured"):
#         warnings.append("Sum insured missing.")

#     if not discharge.get("admission_date") or not discharge.get("discharge_date"):
#         warnings.append("Hospitalization dates missing.")

#     if warnings:
#         return {
#             "decision": "query",
#             "payable_amount": None,
#             "billed_amount": total,
#             "deductions": deductions,
#             "warnings": warnings,
#             "policy": policy_key,
#             "evidence": evidence,
#         }

#     config = POLICY_CONFIG[policy_key]
#     payable = 0.0

#     room_amount = 0.0
#     room_days = 0

#     room_description = str(invoice.get("room_description") or "").lower()

#     import re

#     room_match = re.search(r"(\d[\d,]*)\s*/?\s*day.*?x\s*(\d+)", room_description)

#     if room_match:
#         room_rate = float(room_match.group(1).replace(",", ""))
#         room_days = int(room_match.group(2))
#         room_amount = room_rate * room_days

#     limit = (
#         config["room_limit"] * member["sum_insured"]
#         if config["room_limit_type"] == "percentage"
#         else config["room_limit"]
#     )

#     room_ratio = 1.0

#     if room_days and room_amount:
#         allowed_room = limit * room_days
#         if room_amount > allowed_room:
#             room_ratio = allowed_room / room_amount

#     for item in line_items:
#         description = str(item.get("description") or "").lower()
#         amount = float(item.get("amount") or 0)

#         if any(keyword in description for keyword in NON_PAYABLE_KEYWORDS):
#             deductions.append({
#                 "item": description,
#                 "amount": amount,
#                 "reason": "Non-payable expense",
#             })
#             continue

#         if room_ratio < 1 and any(
#             keyword in description for keyword in ROOM_RATIO_KEYWORDS
#         ):
#             allowed = amount * room_ratio
#             deductions.append({
#                 "item": description,
#                 "amount": round(amount - allowed, 2),
#                 "reason": "Proportionate room-rent deduction",
#             })
#             payable += allowed
#         else:
#             payable += amount

#     age = calculate_age(
#         (member.get("date_of_birth") or {}).get("normalized"),
#         discharge.get("admission_date"),
#     )

#     if policy_key == "smart_policy_wording" and age is None:
#         warnings.append("Age unavailable; Smart Health copay cannot be determined.")

#     copay_rate = config["copay"]

#     if config["copay_age"] and age is not None and age < config["copay_age"]:
#         copay_rate = 0

#     copay_amount = payable * copay_rate

#     if copay_amount:
#         deductions.append({
#             "item": "Copay",
#             "amount": round(copay_amount, 2),
#             "reason": f"{copay_rate:.0%} policy copay",
#         })

#     payable -= copay_amount

#     if warnings:
#         decision = "query"
#     elif deductions:
#         decision = "partial"
#     else:
#         decision = "approve"

#     return {
#         "decision": decision,
#         "payable_amount": round(max(0, payable), 2),
#         "billed_amount": total,
#         "deductions": deductions,
#         "warnings": warnings,
#         "policy": policy_key,
#         "evidence": evidence,
#     }

# def evaluate_claim(
#     records: list[dict[str, Any]],
# ) -> dict[str, Any]:
#     import re

#     warnings = []
#     deductions = []
#     evidence = []

#     member = next(
#         (r["fields"] for r in records
#          if r.get("document_type") == "member_id_card"),
#         {},
#     )
#     invoice = next(
#         (r["fields"] for r in records
#          if r.get("document_type") == "invoice"),
#         {},
#     )
#     discharge = next(
#         (r["fields"] for r in records
#          if r.get("document_type") == "discharge_summary"),
#         {},
#     )

#     plan = member.get("plan")
#     plan_mapping = {
#         "starr smart health": "smart_policy_wording",
#         "starr family floater": "family_policy_wording",
#         "starr senior care": "senior_policy_wording",
#     }
#     policy_key = plan_mapping.get((plan or "").strip().lower())

#     # Retrieve policy passages for auditable decision evidence.
#     if policy_key:
#         try:
#             from app.services.policy_rag import search_policy

#             evidence = search_policy(
#                 "hospitalisation coverage room rent limits proportionate "
#                 "deductions non-payable expenses cataract sub-limit "
#                 "copayment and waiting periods",
#                 top_k=5,
#                 policy_filter=policy_key,
#             )
#         except Exception:
#             # Evidence retrieval must never change claim calculations.
#             evidence = []

#     if not policy_key:
#         warnings.append("Policy plan missing or unrecognized.")

#     total = invoice.get("total_amount")
#     line_items = invoice.get("line_items") or []
#     sum_insured = member.get("sum_insured")

#     if total is None or not line_items:
#         warnings.append("Invoice total or line items missing.")
#     if not sum_insured:
#         warnings.append("Sum insured missing.")

#     admission = discharge.get("admission_date")
#     discharge_date = discharge.get("discharge_date")

#     def get_date(value):
#         if isinstance(value, dict):
#             value = value.get("normalized") or value.get("raw")
#         try:
#             return date.fromisoformat(str(value)[:10])
#         except (TypeError, ValueError):
#             return None

#     admission_date = get_date(admission)
#     final_discharge_date = get_date(discharge_date)

#     if not admission_date or not final_discharge_date:
#         warnings.append("Hospitalization dates missing.")
#     elif final_discharge_date < admission_date:
#         warnings.append(
#             "Discharge date is before admission date; manual review required."
#         )

#     if not policy_key or total is None or not line_items or not sum_insured:
#         return {
#             "decision": "query",
#             "payable_amount": None,
#             "billed_amount": total,
#             "deductions": deductions,
#             "warnings": warnings,
#             "policy": policy_key,
#             "evidence": evidence,
#         }

#     config = POLICY_CONFIG[policy_key]

#     # Validate invoice arithmetic. Small OCR rounding differences are tolerated.
#     item_total = sum(float(item.get("amount") or 0) for item in line_items)
#     difference = abs(float(total) - item_total)
#     tolerance = max(1.0, float(total) * 0.01)

#     if difference > tolerance:
#         warnings.append(
#             f"Invoice mismatch: billed total â‚¹{float(total):.2f}, "
#             f"line-item total â‚¹{item_total:.2f}."
#         )

#     # Calculate room-rent eligibility.
#     room_description = str(
#         invoice.get("room_description") or ""
#     ).lower()

#     room_match = re.search(
#         r"(\d[\d,]*)\s*/?\s*day.*?x\s*(\d+)",
#         room_description,
#     )

#     room_ratio = 1.0

#     if room_match:
#         room_rate = float(room_match.group(1).replace(",", ""))
#         room_days = int(room_match.group(2))

#         if room_days > 0 and room_rate > 0:
#             is_icu = "icu" in room_description
#             limit_key = "icu_limit" if is_icu else "room_limit"
#             daily_limit = config[limit_key]

#             if config["room_limit_type"] == "percentage":
#                 daily_limit *= float(sum_insured)

#             allowed_room = daily_limit * room_days
#             actual_room = room_rate * room_days

#             if actual_room > allowed_room:
#                 room_ratio = allowed_room / actual_room
#     # if room_match:
#     #     room_rate = float(room_match.group(1).replace(",", ""))
#     #     room_days = int(room_match.group(2))

#     #     if room_days > 0 and room_rate > 0:
#     #         is_icu = "icu" in room_description

#     #         limit_key = "icu_limit" if is_icu else "room_limit"
#     #         daily_limit = config[limit_key]

#     #         if config["room_limit_type"] == "percentage":
#     #             daily_limit *= float(sum_insured)

#     #             allowed_room = daily_limit * room_days
#     #             actual_room = room_rate * room_days

#     #         if actual_room > allowed_room:
#     #             room_ratio = allowed_room / actual_room
#     payable = 0.0

#     for item in line_items:
#         description = str(item.get("description") or "").lower()
#         amount = float(item.get("amount") or 0)

#         if any(
#             keyword in description
#             for keyword in NON_PAYABLE_KEYWORDS
#         ):
#             deductions.append({
#                 "item": description,
#                 "amount": round(amount, 2),
#                 "reason": "Non-payable expense",
#             })
#             continue

#         # Apply the room ratio to room rent itself.
#         if "room" in description and room_ratio < 1:
#             allowed = amount * room_ratio
#             deductions.append({
#                 "item": description,
#                 "amount": round(amount - allowed, 2),
#                 "reason": "Room-rent limit",
#             })
#             payable += allowed
#             continue

#         # Proportionate deduction applies only to specified related charges.
#         if room_ratio < 1 and any(
#             keyword in description
#             for keyword in ROOM_RATIO_KEYWORDS
#         ):
#             allowed = amount * room_ratio
#             deductions.append({
#                 "item": description,
#                 "amount": round(amount - allowed, 2),
#                 "reason": "Proportionate room-rent deduction",
#             })
#             payable += allowed
#         else:
#             payable += amount

#     # Apply cataract sub-limit after admissible expense deductions.
#     diagnosis = str(discharge.get("diagnosis") or "").lower()
#     procedure = str(discharge.get("procedure") or "").lower()

#     if "cataract" in diagnosis or "cataract" in procedure:
#         cataract_cap = config["cataract_cap"]

#         if payable > cataract_cap:
#             deductions.append({
#                 "item": "Cataract sub-limit",
#                 "amount": round(payable - cataract_cap, 2),
#                 "reason": f"Cataract policy cap â‚¹{cataract_cap:,.0f}",
#             })
#             payable = float(cataract_cap)

#     # Apply copay after room deductions and sub-limits.
#     age = calculate_age(
#         member.get("date_of_birth"),
#         admission,
#     )

#     if policy_key == "smart_policy_wording" and age is None:
#         warnings.append(
#             "Age unavailable; Smart Health copay cannot be determined."
#         )

#     copay_rate = config["copay"]

#     if config["copay_age"] and age is not None:
#         if age < config["copay_age"]:
#             copay_rate = 0

#     copay_amount = payable * copay_rate

#     if copay_amount:
#         deductions.append({
#             "item": "Copay",
#             "amount": round(copay_amount, 2),
#             "reason": f"{copay_rate:.0%} policy copay",
#         })

#     payable -= copay_amount

#     # Non-payable items alone do not change the decision to partial.
#     material_deductions = [
#         item for item in deductions
#         if item["reason"] != "Non-payable expense"
#     ]

#     if warnings:
#         decision = "query"
#     elif material_deductions:
#         decision = "partial"
#     else:
#         decision = "approve"

#     return {
#         "decision": decision,
#         "payable_amount": round(max(0, payable), 2),
#         "billed_amount": total,
#         "deductions": deductions,
#         "warnings": warnings,
#         "policy": policy_key,
#         "evidence": evidence,
#     }


def evaluate_claim(
    records: list[dict[str, Any]],
    network: bool | None = None,
) -> dict[str, Any]:
    import re
    from datetime import date

    warnings = []
    deductions = []
    evidence = []

    member = next(
        (r["fields"] for r in records
         if r.get("document_type") == "member_id_card"),
        {},
    )
    invoice = next(
        (r["fields"] for r in records
         if r.get("document_type") == "invoice"),
        {},
    )
    discharge = next(
        (r["fields"] for r in records
         if r.get("document_type") == "discharge_summary"),
        {},
    )

    plan = member.get("plan")
    plan_mapping = {
        "starr smart health": "smart_policy_wording",
        "starr family floater": "family_policy_wording",
        "starr senior care": "senior_policy_wording",
    }
    policy_key = plan_mapping.get((plan or "").strip().lower())

    if policy_key:
        try:
            from app.services.policy_rag import search_policy
            evidence = search_policy(
                "hospitalisation coverage room rent limits proportionate "
                "deductions non-payable expenses cataract sub-limit "
                "copayment and waiting periods",
                top_k=5,
                policy_filter=policy_key,
            )
        except Exception:
            evidence = []

    if not policy_key:
        warnings.append("Policy plan missing or unrecognized.")

    total = invoice.get("total_amount")
    line_items = invoice.get("line_items") or []
    sum_insured = member.get("sum_insured")

    if total is None or not line_items:
        warnings.append("Invoice total or line items missing.")
    if not sum_insured:
        warnings.append("Sum insured missing.")

    admission = discharge.get("admission_date")
    discharge_value = discharge.get("discharge_date")

    def get_date(value):
        if isinstance(value, dict):
            value = value.get("normalized") or value.get("raw")
        try:
            return date.fromisoformat(str(value)[:10])
        except (TypeError, ValueError):
            return None

    admission_date = get_date(admission)
    final_discharge_date = get_date(discharge_value)

    effective_date = date(2027, 1, 1)
    m7_applicable = (
        admission_date is not None
        and admission_date >= effective_date
    )

    raw_text = str(discharge.get("raw_text") or "").lower()
    explicit_daycare = bool(
        re.search(r"\bday[\s-]*care\b", raw_text)
    )
    same_day = (
        admission_date is not None
        and final_discharge_date is not None
        and admission_date == final_discharge_date
    )

    # Before 1 Jan 2027, preserve the previous inpatient treatment.
    is_daycare = m7_applicable and (explicit_daycare or same_day)
    claim_type = "daycare" if is_daycare else "inpatient"

    if not admission_date or not final_discharge_date:
        warnings.append("Hospitalization dates missing.")
    elif final_discharge_date < admission_date:
        warnings.append(
            "Discharge date is before admission date; manual review required."
        )

    if m7_applicable and network is None:
        warnings.append(
            "Hospital network status unknown; officer confirmation required."
        )

    if not policy_key or total is None or not line_items or not sum_insured:
        return {
            "decision": "query",
            "payable_amount": None,
            "billed_amount": total,
            "deductions": deductions,
            "warnings": warnings,
            "policy": policy_key,
            "evidence": evidence,
            "claim_type": claim_type,
            "decision_reason": "Insufficient information for claim assessment.",
        }

    config = POLICY_CONFIG[policy_key]

    item_total = sum(float(item.get("amount") or 0) for item in line_items)
    difference = abs(float(total) - item_total)
    tolerance = max(1.0, float(total) * 0.01)

    if difference > tolerance:
        warnings.append(
            f"Invoice mismatch: billed INR {float(total):.2f}, "
            f"line-item total INR {item_total:.2f}."
        )

    room_ratio = 1.0

    # Day-care claims from the effective date are exempt from both
    # room-rent capping and proportionate room-rent deductions.
    if not is_daycare:
        room_description = str(
            invoice.get("room_description") or ""
        ).lower()

        room_match = re.search(
            r"(\d[\d,]*)\s*/?\s*day.*?x\s*(\d+)",
            room_description,
        )

        if room_match:
            room_rate = float(room_match.group(1).replace(",", ""))
            room_days = int(room_match.group(2))

            if room_days > 0 and room_rate > 0:
                is_icu = "icu" in room_description
                limit_key = "icu_limit" if is_icu else "room_limit"
                daily_limit = config[limit_key]

                if config["room_limit_type"] == "percentage":
                    daily_limit *= float(sum_insured)

                allowed_room = daily_limit * room_days
                actual_room = room_rate * room_days

                if actual_room > allowed_room:
                    room_ratio = allowed_room / actual_room

    payable = 0.0

    for item in line_items:
        description = str(item.get("description") or "").lower()
        amount = float(item.get("amount") or 0)

        if any(
            keyword in description
            for keyword in NON_PAYABLE_KEYWORDS
        ):
            deductions.append({
                "item": description,
                "amount": round(amount, 2),
                "reason": "Non-payable expense",
            })
            continue

        if "room" in description and room_ratio < 1:
            allowed = amount * room_ratio
            deductions.append({
                "item": description,
                "amount": round(amount - allowed, 2),
                "reason": "Room-rent limit",
            })
            payable += allowed
            continue

        if room_ratio < 1 and any(
            keyword in description
            for keyword in ROOM_RATIO_KEYWORDS
        ):
            allowed = amount * room_ratio
            deductions.append({
                "item": description,
                "amount": round(amount - allowed, 2),
                "reason": "Proportionate room-rent deduction",
            })
            payable += allowed
        else:
            payable += amount

    diagnosis = str(discharge.get("diagnosis") or "").lower()
    procedure = str(discharge.get("procedure") or "").lower()

    if "cataract" in diagnosis or "cataract" in procedure:
        cataract_cap = config["cataract_cap"]

        if payable > cataract_cap:
            deductions.append({
                "item": "Cataract sub-limit",
                "amount": round(payable - cataract_cap, 2),
                "reason": f"Cataract policy cap INR {cataract_cap:,.0f}",
            })
            payable = float(cataract_cap)

    age = calculate_age(
        member.get("date_of_birth"),
        admission,
    )

    if policy_key == "smart_policy_wording" and age is None:
        warnings.append(
            "Age unavailable; Smart Health copay cannot be determined."
        )

    age_copay_rate = config["copay"]

    if config["copay_age"] and age is not None:
        if age < config["copay_age"]:
            age_copay_rate = 0

    network_copay_rate = 0.0

    if m7_applicable and network is False:
        network_copay_rate = 0.15

    # Combined copay cannot exceed 30%.
    copay_rate = min(
        age_copay_rate + network_copay_rate,
        0.30,
    )

    copay_amount = payable * copay_rate

    if copay_amount:
        deductions.append({
            "item": "Copay",
            "amount": round(copay_amount, 2),
            "reason": (
                f"{copay_rate:.0%} combined policy and network copay"
            ),
        })

    payable -= copay_amount

    material_deductions = [
        item for item in deductions
        if item["reason"] != "Non-payable expense"
    ]

    if warnings:
        decision = "query"
    elif material_deductions:
        decision = "partial"
    else:
        decision = "approve"

    reasons = [
        f"Claim type: {claim_type}.",
    ]

    if is_daycare:
        reasons.append(
            "Day-care exemption applied: room-rent and proportionate "
            "deductions skipped."
        )

    if network_copay_rate:
        reasons.append("Additional 15% non-network copay applied.")

    if copay_rate >= 0.30 and age_copay_rate + network_copay_rate > 0.30:
        reasons.append("Combined copay capped at 30%.")

    if warnings:
        reasons.append("Manual review required because warnings were detected.")
    elif deductions:
        reasons.append("Payable amount reduced by applicable policy deductions.")
    else:
        reasons.append("No material deductions applied.")

    # if warnings:
    #     reasons.append("Manual review required because warnings were detected.")
    # elif material_deductions:
    #     reasons.append("Payable amount reduced by applicable policy deductions.")
    # else:
    #     reasons.append("No material deductions applied.")

    return {
        "decision": decision,
        "payable_amount": round(max(0, payable), 2),
        "billed_amount": total,
        "deductions": deductions,
        "warnings": warnings,
        "policy": policy_key,
        "evidence": evidence,
        "claim_type": claim_type,
        "decision_reason": " ".join(reasons),
    }