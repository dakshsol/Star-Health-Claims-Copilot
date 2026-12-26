
import json
from pathlib import Path

from app.services.extraction import extract_document_fields
from app.services.ocr import extract_text_from_image
from app.services.pdf_extractor import extract_text_from_pdf


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        pages = extract_text_from_pdf(path)
        return "\n".join(page["text"] for page in pages)

    return extract_text_from_image(path).text


def main():
    with open("classification_results.json", encoding="utf-8") as file:
        records = json.load(file)

    categories = [
        "invoice",
        "discharge_summary",
        "prescription",
        "member_id_card",
        "lab_report",
    ]

    results = []

    for category in categories:
        record = next(
            (item for item in records
             if item["document_type"] == category),
            None,
        )

        if not record:
            continue

        path = Path(record["file"])
        text = extract_text(path)

        extracted = extract_document_fields(
            text=text,
            document_type=category,
            source_file=str(path),
        )

        results.append(extracted)

        print("\n" + "=" * 70)
        print("DOCUMENT:", category)
        print("FILE:", path)
        print(json.dumps(extracted["fields"], indent=4, ensure_ascii=False))
        print("WARNINGS:", extracted["warnings"])

    output_path = Path("extraction_test_results.json")

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("\nTest results saved to:", output_path.resolve())


if __name__ == "__main__":
    main()
