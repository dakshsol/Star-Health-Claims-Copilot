
from __future__ import annotations

import re
from datetime import datetime
from typing import Any


def normalize_text(text: str) -> str:
    """Normalize OCR text without changing the original source."""
    text = text.replace("\x0c", "\n")
    return re.sub(r"[ \t]+", " ", text).strip()


def find_value(text: str, patterns: list[str]) -> str | None:
    """Return the first matching captured value."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            return match.group(1).strip(" :|.-")
    return None


def normalize_date(value: str | None) -> str | None:
    """Convert recognized dates to ISO format."""
    if not value:
        return None

    value = value.strip()

    formats = [
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%d-%b-%Y",
        "%d %b %Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue

    return None


def extract_date(text: str, labels: list[str]) -> dict[str, Any]:
    label_pattern = "|".join(re.escape(label) for label in labels)

    raw = find_value(
        text,
        [
            rf"(?:{label_pattern})\s*(?:[:|]\s*)*[.~]*\s*"
            rf"(\d{{4}}[-/]\d{{2}}[-/]\d{{2}}|\d{{2}}[-/]\d{{2}}[-/]\d{{4}})",
        ],
    )

    return {
        "raw": raw,
        "normalized": normalize_date(raw),
    }


def extract_common_fields(text: str) -> dict[str, Any]:
    return {
        "patient_name": find_value(
            text,
            [
                r"(?:patient|name)\s*[:|]\s*([A-Za-z][A-Za-z .'-]+)"
            ],
        ),
        "policy_number": find_value(
            text,
            [
                r"(?:policy\s*(?:no|number))\s*[:|]?\s*([A-Z0-9/-]+)"
            ],
        ),
    }


# def extract_invoice(text: str) -> dict[str, Any]:
#     bill_number = find_value(
#         text,
#         [r"(?:bill\s*no|invoice\s*no)\s*[:|]?\s*([A-Z0-9/-]+)"],
#     )

#     bill_date = extract_date(text, ["bill date"])

#     admission_date = extract_date(
#         text, ["admitted", "admission date", "date of admission"]
#     )

#     discharge_date = extract_date(
#         text, ["discharged", "discharge date", "date of discharge"]
#     )

#     total_raw = find_value(
#         text,
#         [
#             r"(?:grand\s*total|total\s*amount|total)\s*[:|]?\s*"
#             r"(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d{1,2})?)"
#         ],
#     )

#     line_items = []

#     for line in text.splitlines():
#         line = line.strip()

#         if not line or re.search(r"\b(total|bill date)\b", line, re.I):
#             continue

#         amount_match = re.search(
#             r"([\d,]+\.\d{2})\s*$",
#             line,
#         )

#         if not amount_match:
#             continue

#         amount = float(amount_match.group(1).replace(",", ""))
#         description = line[:amount_match.start()].strip(" ._|~:-")

#         if description:
#             line_items.append({
#                 "description": description,
#                 "amount": amount,
#                 "raw": line,
#             })

#     return {
#         "patient_name": extract_common_fields(text)["patient_name"],
#         "policy_number": extract_common_fields(text)["policy_number"],
#         "bill_number": bill_number,
#         "bill_date": bill_date,
#         "admission_date": admission_date,
#         "discharge_date": discharge_date,
#         "room_description": find_value(
#             text, [r"room\s*:\s*(.+)"]
#         ),
#         "line_items": line_items,
#         "total_amount": (
#             float(total_raw.replace(",", "")) if total_raw else None
#         ),
#     }


def extract_invoice(text: str) -> dict[str, Any]:
    def normalize_amount(raw: str) -> float | None:
        """Convert OCR amounts such as '68, 100.00' to numeric values."""
        if not raw:
            return None

        cleaned = re.sub(r"[\s,]", "", raw)

        try:
            return float(cleaned)
        except (ValueError, TypeError):
            return None

    # Match bill/invoice number.
    bill_number = find_value(
        text,
        [
            r"(?:bill\s*no|invoice\s*no)\s*[:|]?\s*([A-Z0-9/-]+)"
        ],
    )

    # Extract important dates.
    bill_date = extract_date(text, ["bill date"])

    admission_date = extract_date(
        text, ["admitted", "admission date", "date of admission"]
    )

    discharge_date = extract_date(
        text, ["discharged", "discharge date", "date of discharge"]
    )

    # # Support OCR variations in total labels and number formatting.
    # amount_pattern = (
    #     r"(\d{1,3}(?:\s*,\s*\d{2,3})+(?:\.\d{1,3})?"
    #     r"|\d+(?:\.\d{1,3})?)"
    # )

    # total_raw = None

    # for line in text.splitlines():
    #     if not re.search(
    #         r"\b(?:grand\s*total|total\s*amount|total)\b",
    #         line,
    #         re.IGNORECASE,
    #     ):
    #         continue

    #     match = re.search(
    #         r"\b(?:grand\s*total|total\s*amount|total)\b"
    #         r"\s*[:|;.,_~\-]*\s*"
    #         r"(?:(?:rs\.?|inr|₹)\s*)?"
    #         + amount_pattern,
    #         line,
    #         re.IGNORECASE,
    #     )

    #     if match:
    #         total_raw = match.group(1)
    #         break

    # Extract invoice total while tolerating common OCR formatting errors.
    total_raw = None

    total_label_pattern = re.compile(
        r"\b(?:grand\s*total|total\s*amount|total|tota)\b",
        re.IGNORECASE,
    )

    amount_pattern = re.compile(
        r"(?<![A-Za-z0-9])"
        r"((?:\d[\d\s,]*\d|\d)"
        r"\s*\.\s*\d{2,3})"
        r"(?!\d)"
    )

    for line in text.splitlines():
        label_match = total_label_pattern.search(line)

        if not label_match:
            continue

        candidate_text = line[label_match.end():]
        amount_match = amount_pattern.search(candidate_text)

        if amount_match:
            total_raw = amount_match.group(1)
            break

    # # Extract invoice line items.
    # line_items = []

    # # for line in text.splitlines():
    # #     line = line.strip()

    # #     if not line:
    # #         continue

    # for line in text.splitlines():
    #     line = line.strip()

    #     if not line:
    #         continue

    # # Skip document identifiers and metadata.
    #     if re.match(
    #         r"^(?:bill\s*(?:no|number)|invoice\s*(?:no|number)|"
    #         r"policy\s*(?:no|number)|patient\s*:|name\s*:|"
    #         r"admitted\s*:|discharged\s*:|bill\s*date\s*:)",
    #         line,
    #         re.IGNORECASE,
    #     ):
    #         continue

    # # Skip lines containing dates, so date components aren't amounts.
    #     if re.search(
    #         r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b",
    #         line,
    #     ):
    #         continue

    #     # Do not treat invoice total lines as individual items.
    #     if re.search(
    #         r"\b(?:grand\s*total|total\s*amount|total)\b",
    #         line,
    #         re.IGNORECASE,
    #     ):
    #         continue

    #     if re.search(r"\bbill\s*date\b", line, re.IGNORECASE):
    #         continue


    #     # amount_match = re.search(
    #     #     r"("
    #     #     r"\d{1,3}(?:\s*,\s*\d{2,3})+(?:\.\d{1,3})?"
    #     #     r"|\d+(?:\.\d{1,3})?"
    #     #     r")\s*$",
    #     #     line,
    #     # )

    #     # if not amount_match:
    #     #     continue

    #     # amount = normalize_amount(amount_match.group(1))

    #     # if amount is None:
    #     #     continue


    #     amount_match = re.search(
    #         r"("
    #         r"\d{1,3}(?:\s*,\s*\d{2,3})+|\d+"
    #         r")\s*\.\s*(\d{2,3})\s*$",
    #         line,
    #     )

    #     if not amount_match:
    #         continue

    #     amount_raw = (
    #         amount_match.group(1) + "." + amount_match.group(2)
    #     )

    #     amount = normalize_amount(amount_raw)

    #     if amount is None:
    #         continue

    #     description = line[:amount_match.start()].strip(
    #         " ._|~:-;,"
    #     )

    #     if description:
    #         line_items.append(
    #             {
    #                 "description": description,
    #                 "amount": amount,
    #                 "raw": line,
    #             }
    #         )

    # common_fields = extract_common_fields(text)

    #     # Fallback: handle OCR reading order where TOTAL and its amount
    # # are extracted in separate columns/sections.
    # if total_raw is None and line_items:
    #     lines = text.splitlines()

    #     total_label_index = next(
    #         (
    #             index
    #             for index, line in enumerate(lines)
    #             if re.fullmatch(
    #                 r"[\s~\-|.:]*(?:grand\s*total|total\s*amount|total|tota)[\s~\-|.:]*",
    #                 line.strip(),
    #                 re.IGNORECASE,
    #             )
    #         ),
    #         None,
    #     )

    #     if total_label_index is not None:
    #         text_after_total = "\n".join(lines[total_label_index + 1:])

    #         fallback_amounts = amount_pattern.findall(text_after_total)

    #         if fallback_amounts:
    #             candidate_total = normalize_amount(fallback_amounts[-1])
    #             item_sum = round(
    #                 sum(item["amount"] for item in line_items), 2
    #             )

    #             if (
    #                 candidate_total is not None
    #                 and abs(candidate_total - item_sum) <= 0.01
    #             ):
    #                 total_raw = fallback_amounts[-1]


    # Extract invoice line items.
    line_items = []
    lines = text.splitlines()

    amount_line_pattern = re.compile(
        r"^\s*((?:\d[\d\s,]*\d|\d)\s*\.\s*\d{2,3})\s*$"
    )

    # First pass: extract descriptions and amounts on the same line.
    for line in lines:
        line = line.strip()

        if not line:
            continue

        # if re.search(
        #     r"\b(?:grand\s*total|total\s*amount|total)\b",
        #     line,
        #     re.IGNORECASE,
        # ):
        #     continue

        # if re.search(
        #     r"^\s*(?:grand\s*)?tota(?:l)?\b|"
        #     r"\btotal\s*amount\b",
        #     line,
        #     re.IGNORECASE,
        # ):
        #     continue

        # Exclude invoice total rows, including noisy OCR variations.
        cleaned_label = re.sub(
            r"[^a-z]",
            "",
            line.lower().split("|")[0],
        )

        if re.search(
            r"(?:grand)?tota(?:l)?",
            cleaned_label,
        ):
            continue

        if re.search(
            r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b",
            line,
        ):
            continue

        # amount_match = re.search(
        #     r"((?:\d[\d\s,]*\d|\d)\s*\.\s*\d{2,3})\s*$",
        #     line,
        # )

        # if not amount_match:
        #     continue

        # amount = normalize_amount(amount_match.group(1))
        # description = line[:amount_match.start()].strip(" ._|~:-;,")



        # amount_match = re.search(
        #     r"((?:\d{1,3}(?:,\s*\d{2,3})+|\d+)"
        #     r"\s*\.\s*\d{2,3})(?=\s*[^0-9]*$)",
        #     line,
        # )

        amount_match = re.search(
            r"((?:\d{1,3}(?:,\s*\d{2,3})+|\d+)"
            r"\s*\.\s*\d{2,3})(?=\s*[^0-9]*$)",
            line,
        )
        if not amount_match:
            continue

        amount_raw = amount_match.group(1)

        # Handle an isolated OCR digit immediately before a valid
        # Indian-formatted amount, e.g. "3 32,000.00".
        stray_digit_match = re.search(
            r"(?<=\s)\d\s+(?=\d{1,3}(?:,\d{2,3})+\s*\.\s*\d{2,3}$)",
            amount_raw,
        )

        if stray_digit_match:
            amount_raw = amount_raw[stray_digit_match.end():]

        amount = normalize_amount(amount_raw)
        description = line[:amount_match.start()].strip(" ._|~:-;,")

        if amount is not None and description:
            line_items.append({
                "description": description,
                "amount": amount,
                "raw": line,
            })

    # # Second pass: handle OCR that separates descriptions and amounts
    # # into different columns.
    # if not line_items:
    #     description_lines = []
    #     amount_lines = []

    #     for line in lines:
    #         cleaned = line.strip()

    #         if not cleaned:
    #             continue

    #         if re.fullmatch(
    #             r"[\s~\-|.:]*(?:amount\s*\(?\s*rs\s*\)?|particulars)[\s~\-|.:]*",
    #             cleaned,
    #             re.IGNORECASE,
    #         ):
    #             continue

    #         if re.fullmatch(
    #             r"[\s~\-|.:]*(?:grand\s*total|total\s*amount|total|tota)[\s~\-|.:]*",
    #             cleaned,
    #             re.IGNORECASE,
    #         ):
    #             continue

    #         if amount_line_pattern.fullmatch(cleaned):
    #             amount_match = amount_line_pattern.fullmatch(cleaned)
    #             amount = normalize_amount(amount_match.group(1))

    #             if amount is not None:
    #                 amount_lines.append((cleaned, amount))
    #             continue

    #         if re.search(
    #             r"\b(?:bill\s*(?:no|number|date)|policy\s*(?:no|number)|"
    #             r"patient|admitted|discharged|gstin|authorised|authorized|"
    #             r"signatory|final\s*bill|invoice)\b",
    #             cleaned,
    #             re.IGNORECASE,
    #         ):
    #             continue

    #         if re.search(r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b", cleaned):
    #             continue

    #         if re.search(r"\b(?:room|particulars|amount|age|sex)\b", cleaned, re.IGNORECASE):
    #             continue

    #         if re.search(r"[A-Za-z]{2,}", cleaned):
    #             description_lines.append(cleaned)

    #     # Pair only when both columns have exactly the same number of entries.
    #     if (
    #         description_lines
    #         and len(description_lines) == len(amount_lines)
    #     ):
    #         for description, (raw_amount, amount) in zip(
    #             description_lines, amount_lines
    #         ):
    #             line_items.append({
    #                 "description": description.strip(" ._|~:-;,"),
    #                 "amount": amount,
    #                 "raw": f"{description} | {raw_amount}",
    #             })


    # Second pass: handle descriptions and amounts extracted
    # in separate invoice columns.
    if not line_items:
        lines = text.splitlines()

        particulars_index = next(
            (
                i for i, line in enumerate(lines)
                if re.search(r"\bparticulars\b", line, re.IGNORECASE)
            ),
            None,
        )

        total_label_index = next(
            (
                i for i, line in enumerate(lines)
                if re.fullmatch(
                    r"[\s~\-|.:]*(?:grand\s*total|total\s*amount|total|tota)[\s~\-|.:]*",
                    line.strip(),
                    re.IGNORECASE,
                )
            ),
            None,
        )

        amount_header_index = next(
            (
                i for i, line in enumerate(lines)
                if re.search(
                    r"\bamount\s*\(?\s*rs\s*\)?",
                    line,
                    re.IGNORECASE,
                )
            ),
            None,
        )

        if (
            particulars_index is not None
            and total_label_index is not None
            and amount_header_index is not None
            and particulars_index < total_label_index
        ):
            description_lines = [
                line.strip().strip(" ._|~:-;,")
                for line in lines[
                    particulars_index + 1:total_label_index
                ]
                if line.strip()
                and re.search(r"[A-Za-z]{2,}", line)
            ]

            amount_lines = []

            for line in lines[amount_header_index + 1:]:
                match = amount_line_pattern.fullmatch(line.strip())

                if match:
                    amount = normalize_amount(match.group(1))

                    if amount is not None:
                        amount_lines.append(amount)

            # Expect one amount per description, plus one invoice total.
            if (
                description_lines
                and len(amount_lines) == len(description_lines) + 1
            ):
                item_amounts = amount_lines[:-1]
                candidate_total = amount_lines[-1]

                item_sum = round(sum(item_amounts), 2)

                if abs(item_sum - candidate_total) <= 0.01:
                    for description, amount in zip(
                        description_lines, item_amounts
                    ):
                        line_items.append({
                            "description": description,
                            "amount": amount,
                            "raw": f"{description} | {amount}",
                        })

                    if total_raw is None:
                        total_raw = str(candidate_total)

        # Recover a malformed Indian-style total only when:
    # 1. The raw total contains a suspicious comma grouping.
    # 2. The independently extracted line-item sum is exactly
    #    ten times the normalized OCR total.
    # 3. The OCR total is not already consistent with the line items.
    if total_raw and line_items:
        normalized_total = normalize_amount(total_raw)

        item_sum = round(
            sum(item["amount"] for item in line_items), 2
        )

        malformed_grouping = bool(
            re.search(r"\d\s*,\s*\d{2}\s*\.\s*\d{2,3}$", total_raw)
        )

        if (
            normalized_total is not None
            and malformed_grouping
            and abs(item_sum - normalized_total * 10) <= 0.01
        ):
            total_raw = str(item_sum)
    common_fields = extract_common_fields(text)

    # Fallback: recover a separated invoice total only when it matches
    # the independently extracted line-item sum.
    if total_raw is None and line_items:
        total_label_index = next(
            (
                index
                for index, line in enumerate(lines)
                if re.fullmatch(
                    r"[\s~\-|.:]*(?:grand\s*total|total\s*amount|total|tota)[\s~\-|.:]*",
                    line.strip(),
                    re.IGNORECASE,
                )
            ),
            None,
        )

        if total_label_index is not None:
            text_after_total = "\n".join(
                lines[total_label_index + 1:]
            )
            fallback_amounts = amount_pattern.findall(text_after_total)

            if fallback_amounts:
                candidate_raw = fallback_amounts[-1]
                candidate_total = normalize_amount(candidate_raw)
                item_sum = round(
                    sum(item["amount"] for item in line_items), 2
                )

                if (
                    candidate_total is not None
                    and abs(candidate_total - item_sum) <= 0.01
                ):
                    total_raw = candidate_raw

    return {
        "patient_name": common_fields["patient_name"],
        "policy_number": common_fields["policy_number"],
        "bill_number": bill_number,
        "bill_date": bill_date,
        "admission_date": admission_date,
        "discharge_date": discharge_date,
        "room_description": find_value(
            text, [r"room\s*:\s*(.+)"]
        ),
        "line_items": line_items,
        "total_amount": normalize_amount(total_raw),
    }


    # return {
    #     "patient_name": common_fields["patient_name"],
    #     "policy_number": common_fields["policy_number"],
    #     "bill_number": bill_number,
    #     "bill_date": bill_date,
    #     "admission_date": admission_date,
    #     "discharge_date": discharge_date,
    #     "room_description": find_value(
    #         text, [r"room\s*:\s*(.+)"]
    #     ),
    #     "line_items": line_items,
    #     "total_amount": normalize_amount(total_raw),
    # }



def extract_discharge_summary(text: str) -> dict[str, Any]:
    return {

        "patient_name": find_value(
        text,
        [
        r"(?:name|patient)\s*[:|]\s*[|.]*\s*"
        r"([A-Za-z][A-Za-z .'-]+)"
        ],
        ),

        "ip_number": find_value(
            text, [r"(?:ip\s*no|ip\s*number)\s*[:|]?\s*([A-Z0-9/-]+)"]
        ),
        "admission_date": extract_date(
            text, ["date of admission", "admission date"]
        ),
        "discharge_date": extract_date(
            text, ["date of discharge", "discharge date"]
        ),
        "diagnosis": find_value(
            text, [r"diagnosis\s*[:|]\s*(.+)"]
        ),
        "procedure": find_value(
            text, [r"procedure\s*[:|]\s*(.+)"]
        ),
        "treating_doctor": find_value(
            text, [r"treating doctor\s*[:|]\s*(.+)"]
        ),
        "discharge_condition": find_value(
        text, [r"discharged in\s+([^.\n]+)"]
        ),
        "follow_up": find_value(
        text, [r"(?:review|follow[\s-]*up)\s+(.+)"]
        ),
    }


def extract_prescription(text: str) -> dict[str, Any]:
    doctor = find_value(
    text,
    [r"(Dr\.?\s*[A-Za-z .'-]+?\s+MBBS(?:,\s*(?:MS|MD))?)"],
    )

    medicines = []

    for line in text.splitlines():
        line = line.strip()

        match = re.match(
            r"^(?:rx\s*)?(tab(?:let)?|cap(?:sule)?|syp|syrup|inj|injection|"
            r"eye drops?)\s+(.+)$",
            line,
            re.IGNORECASE,
        )

        if not match:
            continue

        form = match.group(1)
        details = match.group(2).strip()

        strength = re.search(
        r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml)?\b",
        details,
        re.IGNORECASE,
        )


        duration = re.search(
            r"\bx\s*([A-Za-z0-9?]+)",
            details,
            re.IGNORECASE,
        )

        dosage = re.search(
            r"\b\d+(?:-\d+){1,2}\b|\bSOS\b",
            details,
            re.IGNORECASE,
        )

        medicines.append({
            "form": form,
            "details": details,
            "strength": strength.group(0).strip() if strength else None,
            "dosage": dosage.group(0) if dosage else None,
            "duration": duration.group(1) if duration else None,
            "raw": line,
        })

    return {
        "doctor": doctor,
        "prescription_date": extract_date(text, ["date"]),
        "medicines": medicines,
    }


def extract_member_card(text: str) -> dict[str, Any]:
    dob = extract_date(text, ["dob", "date of birth"])

    sum_insured_raw = find_value(
        text,
        [
            r"(?:sum insured)\s*[:|]?\s*(?:rs\.?|inr|₹)?\s*([\d,]+)"
        ],
    )

    return {
        "member_name": find_value(
            text, [r"member\s*[:|]\s*([A-Za-z][A-Za-z .'-]+)"]
        ),
        "policy_number": extract_common_fields(text)["policy_number"],
        #"plan": find_value(text, [r"plan\s*[:|]\s*(.+)"]),
        "plan": find_value(text, [r"(?:plan|pian)\s*[:|]\s*(.+)"]),
        "date_of_birth": dob,
        "sum_insured": (
            float(sum_insured_raw.replace(",", ""))
            if sum_insured_raw else None
        ),
    }


def extract_lab_report(text: str) -> dict[str, Any]:
    tests = []

    for line in text.splitlines():
        line = line.strip()

        match = re.search(
            r"^([A-Za-z][A-Za-z /()-]+?)\s*[:|]?\s*"
            r"([<>]?\s*\d+(?:\.\d+)?)\s*([A-Za-z/%]+(?:/[A-Za-z]+)?)?\s*$",
            line,
        )

        if match:
            tests.append({
                "test_name": re.sub(
                r"\s+oe$", "", match.group(1).strip(), flags=re.IGNORECASE
                ),
                "value": match.group(2).strip(),
                "unit": match.group(3),
                "raw": line,
            })

    return {
        "collection_date": extract_date(text, ["collected", "collection date"]),
        "tests": tests,
    }


EXTRACTORS = {
    "invoice": extract_invoice,
    "discharge_summary": extract_discharge_summary,
    "prescription": extract_prescription,
    "member_id_card": extract_member_card,
    "lab_report": extract_lab_report,
}


def extract_document_fields(
    text: str,
    document_type: str,
    source_file: str | None = None,
) -> dict[str, Any]:
    """Extract structured fields while retaining original OCR text."""

    normalized = normalize_text(text)

    extractor = EXTRACTORS.get(document_type)

    if extractor is None:
        return {
            "source_file": source_file,
            "document_type": document_type,
            "fields": {},
            "warnings": ["Unsupported document type"],
            "raw_text": text,
        }

    fields = extractor(normalized)
    warnings = []

    if not fields:
        warnings.append("No fields extracted")

    if document_type == "invoice":
        if fields.get("total_amount") is None:
            warnings.append("Invoice total not found")

        if not fields.get("line_items"):
            warnings.append("No invoice line items extracted")

    # if document_type == "prescription" and not fields.get("medicines"):
    #     warnings.append("No medicine entries extracted")

    if document_type == "prescription":
        for medicine in fields.get("medicines", []):
            duration = medicine.get("duration")

            if duration and not re.fullmatch(
                r"\d+\s*(?:d|days?|wk|weeks?|months?)",
                duration,
                re.IGNORECASE,
            ):
                warnings.append(
                    f"Uncertain medicine duration: {duration} "
                    f"({medicine['raw']})"
                )

    if document_type == "lab_report" and not fields.get("tests"):
        warnings.append("No lab test results extracted")

    if document_type == "invoice":
        items = fields.get("line_items", [])
        total = fields.get("total_amount")

        if total is not None and items:
            item_sum = round(sum(item["amount"] for item in items), 2)

            if abs(item_sum - total) > 0.01:
                warnings.append(
                    f"Invoice arithmetic mismatch: "
                    f"line items={item_sum}, total={total}"
                )

        admission = fields.get("admission_date", {}).get("normalized")
        discharge = fields.get("discharge_date", {}).get("normalized")

        if admission and discharge and discharge < admission:
            warnings.append("Discharge date is before admission date")

    return {
        "source_file": source_file,
        "document_type": document_type,
        "fields": fields,
        "warnings": warnings,
        "raw_text": text,
    }
