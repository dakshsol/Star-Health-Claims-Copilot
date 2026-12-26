from datetime import datetime
import re


def normalized_value(value):
    if isinstance(value, dict):
        return value.get("normalized") or value.get("raw")
    return value


def detect_fraud_flags(records, claim_id, existing_records=None):
    flags = []
    existing_records = existing_records or []

    # Collect document fields
    invoice = next(
        (
            r.get("fields", {})
            for r in records
            if r.get("document_type") == "invoice"
        ),
        {},
    )

    member_card = next(
        (
            r.get("fields", {})
            for r in records
            if r.get("document_type") == "member_id_card"
        ),
        {},
    )

    all_fields = {}
    for record in records:
        all_fields.update(record.get("fields", {}))

    # 1. Duplicate bill
    policy = str(invoice.get("policy_number") or "").strip().upper()
    bill = str(invoice.get("bill_number") or "").strip().upper()

    if policy and bill:
        for old in existing_records:
            source = str(old.get("source_file", ""))

            if re.search(
                rf"(^|[\\/]){re.escape(claim_id)}([\\/]|$)",
                source,
                re.IGNORECASE,
            ):
                continue

            old_fields = old.get("fields", {})

            if (
                old.get("document_type") == "invoice"
                and str(old_fields.get("policy_number") or "").strip().upper()
                == policy
                and str(old_fields.get("bill_number") or "").strip().upper()
                == bill
            ):
                flags.append("duplicate_bill")
                break

    # 2. Impossible dates
    admission = normalized_value(all_fields.get("admission_date"))
    discharge = normalized_value(all_fields.get("discharge_date"))

    try:
        if admission and discharge:
            start = datetime.fromisoformat(str(admission)[:10])
            end = datetime.fromisoformat(str(discharge)[:10])

            if end < start:
                flags.append("impossible_dates")
    except (ValueError, TypeError):
        flags.append("impossible_dates")

    # 3. Invoice total mismatch
    line_items = invoice.get("line_items", [])
    invoice_total = invoice.get("total_amount")

    try:
        if invoice_total is not None and line_items:
            item_total = sum(
                float(item.get("amount", 0) or 0)
                for item in line_items
            )

            if abs(float(invoice_total) - item_total) > max(
                10.0, float(invoice_total) * 0.01
            ):
                flags.append("total_mismatch")
    except (ValueError, TypeError):
        flags.append("total_mismatch")

    # 4. Patient/member name and age mismatch
    member_name = str(
        member_card.get("member_name") or ""
    ).strip().casefold()

    patient_names = [
        str(r.get("fields", {}).get("patient_name") or "").strip().casefold()
        for r in records
        if r.get("document_type") in {"invoice", "discharge_summary"}
    ]

    names_mismatch = bool(
        member_name
        and any(name and name != member_name for name in patient_names)
    )

    invalid_age = False
    dob = normalized_value(member_card.get("date_of_birth"))

    try:
        if dob and admission:
            birth_date = datetime.fromisoformat(str(dob)[:10])
            admission_date = datetime.fromisoformat(str(admission)[:10])

            age = (
                admission_date.year
                - birth_date.year
                - (
                    (admission_date.month, admission_date.day)
                    < (birth_date.month, birth_date.day)
                )
            )

            invalid_age = age < 0 or age > 120
    except (ValueError, TypeError):
        invalid_age = True

    if names_mismatch or invalid_age:
        flags.append("name_age_mismatch")

    return sorted(set(flags))