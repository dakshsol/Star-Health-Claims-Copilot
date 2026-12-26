
import json
from pathlib import Path

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.extraction import extract_document_fields


claims = ["CLM003", "CLM014", "CLM030", "CLM040"]

with open("classification_results.json", "r", encoding="utf-8") as file:
    records = json.load(file)

for claim in claims:
    candidates = [
        record for record in records
        if record["document_type"] == "invoice"
        and claim in Path(record["file"]).parts
    ]

    print(f"\n{'=' * 55}")
    print(f"CLAIM: {claim}")

    if not candidates:
        print("No invoice document found in classification results.")
        continue

    for record in candidates:
        pdf_path = Path(record["file"])

        pages = extract_text_from_pdf(pdf_path)
        text = "\n".join(page["text"] for page in pages)

        result = extract_document_fields(
            text,
            "invoice",
            source_file=str(pdf_path),
        )

        fields = result["fields"]
        item_sum = round(
            sum(item["amount"] for item in fields["line_items"]),
            2,
        )

        print(f"\nFILE: {pdf_path.name}")
        print("TOTAL:", fields["total_amount"])
        print("ITEM SUM:", item_sum)
        print("ITEM COUNT:", len(fields["line_items"]))
        print("WARNINGS:", result["warnings"])

        for item in fields["line_items"]:
            print(f"  {item['description']}: {item['amount']}")
