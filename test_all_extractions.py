
import json
from pathlib import Path
from collections import Counter

from app.services.pdf_extractor import extract_text_from_pdf
from app.services.ocr import extract_text_from_image
from app.services.extraction import extract_document_fields

INPUT_FILE = Path("classification_results.json")
OUTPUT_FILE = Path("all_extraction_results.json")

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}

def extract_file_text(file_path):
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        pages = extract_text_from_pdf(file_path)
        return "\n".join(page["text"] for page in pages)

    if suffix in IMAGE_EXTENSIONS:
        return extract_text_from_image(file_path).text

    raise ValueError(f"Unsupported file type: {suffix}")


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    results = []
    failed = []
    warning_count = 0

    for index, record in enumerate(records, start=1):
        file_path = Path(record["file"])
        document_type = record["document_type"]

        try:
            text = extract_file_text(file_path)

            result = extract_document_fields(
                text=text,
                document_type=document_type,
                source_file=str(file_path)
            )

            results.append(result)
            warning_count += len(result.get("warnings", []))

        except Exception as error:
            failed.append({
                "file": str(file_path),
                "error": str(error)
            })

        if index % 25 == 0 or index == len(records):
            print(f"Processed {index}/{len(records)} documents")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    type_counts = Counter(
        result["document_type"] for result in results
    )

    print("\n========== EXTRACTION SUMMARY ==========")
    print(f"Total documents: {len(records)}")
    print(f"Successful extractions: {len(results)}")
    print(f"Failed extractions: {len(failed)}")
    print(f"Documents with warnings: {sum(bool(r.get('warnings')) for r in results)}")
    print(f"Total warnings: {warning_count}")

    print("\nDocument type counts:")
    for document_type, count in type_counts.items():
        print(f"{document_type}: {count}")

    if failed:
        print("\nFailed documents:")
        for item in failed:
            print(item)

    print(f"\nOutput saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
