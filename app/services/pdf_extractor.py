from __future__ import annotations

from pathlib import Path

import pymupdf
from PIL import Image

from app.services.ocr import extract_text_from_pil


def extract_text_from_pdf(
    pdf_path: str | Path,
    language: str = "eng",
    dpi: int = 300,
) -> list[dict]:

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a PDF file, received: {path.suffix}")

    results = []

    with pymupdf.open(path) as document:

        for page_number, page in enumerate(document, start=1):

            digital_text = page.get_text("text").strip()

            # Use embedded text when the PDF contains selectable text.
            if len(digital_text) >= 30:
                results.append({
                    "page": page_number,
                    "text": digital_text,
                    "method": "digital_text",
                    "confidence": None,
                })
                continue

            # Render scanned PDF page.
            pixmap = page.get_pixmap(
                matrix=pymupdf.Matrix(dpi / 72, dpi / 72),
                colorspace=pymupdf.csRGB,
                alpha=False,
            )

            pil_image = Image.frombytes(
                "RGB",
                (pixmap.width, pixmap.height),
                pixmap.samples,
            )

            # PSM 3 works better for this invoice-style page.
            ocr_result = extract_text_from_pil(
                image=pil_image,
                language=language,
                source=f"{path.name}:page_{page_number}",
                psm=3,
                denoise=False,
            )

            results.append({
                "page": page_number,
                "text": ocr_result.text,
                "method": "tesseract_ocr",
                "confidence": ocr_result.confidence,
            })

    return results