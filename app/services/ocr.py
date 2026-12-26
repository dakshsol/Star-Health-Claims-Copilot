from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytesseract
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


@dataclass
class OCRResult:
    text: str
    confidence: float
    source: str


def preprocess_image(
    image: Image.Image,
    denoise: bool = True,
) -> Image.Image:
    image = ImageOps.exif_transpose(image)
    image = image.convert("L")
    image = ImageOps.autocontrast(image)
    image = ImageEnhance.Contrast(image).enhance(1.5)

    if denoise:
        image = image.filter(ImageFilter.MedianFilter(size=3))

    return image


def extract_text_from_pil(
    image: Image.Image,
    language: str = "eng",
    source: str = "in_memory_image",
    psm: int = 6,
    denoise: bool = True,
) -> OCRResult:

    processed = preprocess_image(image, denoise=denoise)
    config = f"--oem 3 --psm {psm}"

    text = pytesseract.image_to_string(
        processed,
        lang=language,
        config=config,
    )

    data = pytesseract.image_to_data(
        processed,
        lang=language,
        config=config,
        output_type=pytesseract.Output.DICT,
    )

    confidence_values = []

    for value in data["conf"]:
        try:
            confidence = float(value)
            if confidence >= 0:
                confidence_values.append(confidence)
        except (ValueError, TypeError):
            continue

    average_confidence = (
        sum(confidence_values) / len(confidence_values)
        if confidence_values
        else 0.0
    )

    return OCRResult(
        text=text.strip(),
        confidence=round(average_confidence, 2),
        source=source,
    )


def extract_text_from_image(
    image_path: str | Path,
    language: str = "eng",
) -> OCRResult:

    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    with Image.open(path) as image:
        return extract_text_from_pil(
            image=image,
            language=language,
            source=str(path),
            psm=6,
            denoise=True,
        )