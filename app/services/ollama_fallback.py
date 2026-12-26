
from __future__ import annotations

import base64
import json
from io import BytesIO

import requests
from PIL import Image


OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen2.5vl:3b"


def extract_with_ollama(image: Image.Image) -> dict:
    """
    Extract document information from an image using local Ollama vision.
    Returns structured JSON. Does not invent unreadable values.
    """

    buffer = BytesIO()
    image.save(buffer, format="PNG")

    image_base64 = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    prompt = """
    Read this medical insurance claim document.

    Extract the visible information into JSON with these keys:
    document_type, patient_name, policy_number, bill_number,
    bill_date, total_amount, line_items, diagnosis, admission_date,
    discharge_date, doctor_name, warnings.

    Rules:
    - Do not guess or invent information.
    - Use null when a value is missing or unreadable.
    - Preserve monetary amounts accurately.
    - line_items must be a list of objects with description and amount.
    - warnings must list uncertain or unreadable fields.
    - Return valid JSON only.
    """

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                        "images": [image_base64],
                    }
                ],
                "stream": False,
                "format": "json",
            },
            timeout=180,
        )

        response.raise_for_status()

        content = response.json()["message"]["content"]
        result = json.loads(content)

        return {
            "success": True,
            "source": "ollama_vision",
            "fields": result,
        }

    except (requests.RequestException, KeyError, ValueError) as exc:
        return {
            "success": False,
            "source": "ollama_vision",
            "fields": {},
            "error": str(exc),
        }
