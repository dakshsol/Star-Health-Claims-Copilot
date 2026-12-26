from pathlib import Path

from app.services.ocr import extract_text_from_image
from app.services.pdf_extractor import extract_text_from_pdf


CLAIMS_DIR = Path("data/claims")


def main():
    pdf_files = list(CLAIMS_DIR.rglob("*.pdf"))
    image_files = []

    for extension in ("*.jpg", "*.jpeg", "*.png"):
        image_files.extend(CLAIMS_DIR.rglob(extension))

    if not pdf_files:
        print("ERROR: No PDF files found.")
        return

    if not image_files:
        print("ERROR: No image files found.")
        return

    print("=" * 60)
    print("PDF EXTRACTION TEST")
    print("=" * 60)

    pdf_path = pdf_files[0]
    print(f"\nTesting: {pdf_path}")

    pages = extract_text_from_pdf(pdf_path)

    for page in pages:
        print(f"\nPage: {page['page']}")
        print(f"Method: {page['method']}")
        print(f"Confidence: {page['confidence']}")
        print("Extracted text:")
        print(page["text"][:1000] or "[No text extracted]")

    print("\n" + "=" * 60)
    print("IMAGE OCR TEST")
    print("=" * 60)

    image_path = image_files[0]
    print(f"\nTesting: {image_path}")

    result = extract_text_from_image(image_path)

    print(f"Confidence: {result.confidence}")
    print("Extracted text:")
    print(result.text[:1000] or "[No text extracted]")

    print("\n" + "=" * 60)
    print("EXTRACTION TEST COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()