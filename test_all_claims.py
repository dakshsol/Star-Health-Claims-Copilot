
from pathlib import Path

from app.services.ocr import extract_text_from_image
from app.services.pdf_extractor import extract_text_from_pdf


CLAIMS_DIR = Path("data/claims")


def main():
    if not CLAIMS_DIR.exists():
        print(f"Claims directory not found: {CLAIMS_DIR.resolve()}")
        return

    extensions = {".pdf", ".jpg", ".jpeg", ".png"}

    files = sorted(
        path
        for path in CLAIMS_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in extensions
    )

    successful = 0
    empty = 0
    failed = 0

    print("=" * 60)
    print("FULL CLAIMS DOCUMENT EXTRACTION TEST")
    print("=" * 60)
    print(f"Total documents found: {len(files)}")

    for index, path in enumerate(files, start=1):
        try:
            if path.suffix.lower() == ".pdf":
                pages = extract_text_from_pdf(path)
                text = "\n".join(page["text"] for page in pages)
            else:
                result = extract_text_from_image(path)
                text = result.text

            if text.strip():
                successful += 1
                status = "SUCCESS"
            else:
                empty += 1
                status = "EMPTY"

            print(f"[{index}/{len(files)}] {status}: {path}")

        except Exception as error:
            failed += 1
            print(f"[{index}/{len(files)}] FAILED: {path}")
            print(f"    Error: {error}")

    print("\n" + "=" * 60)
    print("EXTRACTION SUMMARY")
    print("=" * 60)
    print(f"Total documents: {len(files)}")
    print(f"Successful:      {successful}")
    print(f"Empty:           {empty}")
    print(f"Failed:          {failed}")
    print("=" * 60)


if __name__ == "__main__":
    main()
