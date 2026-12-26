
from pathlib import Path
import json

from app.services.classification import classify_document
from app.services.ocr import extract_text_from_image
from app.services.pdf_extractor import extract_text_from_pdf


CLAIMS_DIR = Path("data/claims")
OUTPUT_FILE = Path("classification_results.json")

SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


def extract_document_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        pages = extract_text_from_pdf(path)

        return "\n".join(
            page["text"] for page in pages
        )

    result = extract_text_from_image(path)
    return result.text


def main():
    files = sorted(
        path
        for path in CLAIMS_DIR.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    results = []
    category_counts = {}
    review_count = 0
    failed_count = 0

    print("=" * 65)
    print("CLAIM DOCUMENT CLASSIFICATION")
    print("=" * 65)
    print("Documents found:", len(files))

    for index, path in enumerate(files, start=1):
        try:
            text = extract_document_text(path)
            classification = classify_document(text)

            category = classification.document_type

            category_counts[category] = (
                category_counts.get(category, 0) + 1
            )

            if classification.review_required:
                review_count += 1

            result = {
                "file": str(path),
                "document_type": category,
                "score": classification.score,
                "matched_keywords": classification.matched_keywords,
                "review_required": classification.review_required,
            }

            results.append(result)

            print(
                f"[{index}/{len(files)}] "
                f"{category} | "
                f"score={classification.score} | "
                f"review={classification.review_required} | "
                f"{path}"
            )

        except Exception as error:
            failed_count += 1
            print(f"[{index}/{len(files)}] FAILED: {path}")
            print("Error:", error)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 65)
    print("CLASSIFICATION SUMMARY")
    print("=" * 65)

    for category, count in sorted(category_counts.items()):
        print(f"{category}: {count}")

    print("Total documents:", len(files))
    print("Review required:", review_count)
    print("Failed:", failed_count)
    print("Results saved to:", OUTPUT_FILE.resolve())
    print("=" * 65)


if __name__ == "__main__":
    main()
