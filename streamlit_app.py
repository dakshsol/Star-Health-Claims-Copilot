
from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import asdict
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

from app.services.classification import classify_document
from app.services.decision_engine import evaluate_claim
from app.services.extraction import extract_document_fields
from app.services.ocr import extract_text_from_pil
from app.services.pdf_extractor import extract_text_from_pdf


st.set_page_config(
    page_title="Star Health Claims Copilot",
    page_icon="🏥",
    layout="wide",
)

st.title("🏥 Star Health Claims Copilot")
st.caption(
    "Multimodal document intelligence and preliminary "
    "health insurance claim assessment."
)

st.info(
    "Upload claim documents to classify, extract information, "
    "detect duplicates and generate a preliminary assessment."
)


def process_documents(files):
    records = []
    classifications = []
    seen_file_hashes = {}
    duplicate_files = []
    seen_invoice_keys = {}
    duplicate_invoices = []

    for uploaded_file in files:
        filename = uploaded_file.name or "uploaded_document"
        suffix = Path(filename).suffix.lower()

        if suffix not in {".pdf", ".png", ".jpg", ".jpeg"}:
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": "Unsupported file type",
            })
            continue

        content = uploaded_file.getvalue()

        if not content:
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": "Empty file",
            })
            continue

        if len(content) > 15 * 1024 * 1024:
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": "File exceeds 15 MB",
            })
            continue

        try:
            file_hash = hashlib.sha256(content).hexdigest()

            if file_hash in seen_file_hashes:
                duplicate_files.append({
                    "filename": filename,
                    "duplicate_of": seen_file_hashes[file_hash],
                    "reason": "Identical file content (SHA-256 match)",
                })
            else:
                seen_file_hashes[file_hash] = filename

            if suffix == ".pdf":
                with tempfile.TemporaryDirectory() as temp_dir:
                    pdf_path = Path(temp_dir) / "uploaded.pdf"
                    pdf_path.write_bytes(content)
                    pages = extract_text_from_pdf(pdf_path)

                text = "\n".join(
                    page.get("text", "") for page in pages
                )

            else:
                image = Image.open(BytesIO(content)).convert("RGB")
                ocr_result = extract_text_from_pil(
                    image=image,
                    source=filename,
                )
                text = ocr_result.text

        except Exception as exc:
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": str(exc),
            })
            continue

        if not text.strip():
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": "No text could be extracted",
            })
            continue

        try:
            classification = classify_document(text)
            classification_data = asdict(classification)

            classifications.append({
                "filename": filename,
                **classification_data,
            })

            if classification.review_required or classification.document_type in {
                "unknown",
                "ambiguous",
            }:
                continue

            record = extract_document_fields(
                text,
                classification.document_type,
                source_file=filename,
            )
            records.append(record)

            if record.get("document_type") == "invoice":
                fields = record.get("fields", {})
                bill_number = str(
                    fields.get("bill_number") or ""
                ).strip().upper()
                policy_number = str(
                    fields.get("policy_number") or ""
                ).strip().upper()
                patient_name = str(
                    fields.get("patient_name") or ""
                ).strip().upper()

                if bill_number and (policy_number or patient_name):
                    invoice_key = (
                        policy_number or patient_name,
                        bill_number,
                    )

                    if invoice_key in seen_invoice_keys:
                        duplicate_invoices.append({
                            "filename": filename,
                            "duplicate_of": seen_invoice_keys[invoice_key],
                            "bill_number": bill_number,
                            "policy_number": policy_number,
                            "reason": (
                                "Same policy number and invoice bill number"
                                if policy_number
                                else "Same patient name and invoice bill number"
                            ),
                        })
                    else:
                        seen_invoice_keys[invoice_key] = filename

        except Exception as exc:
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": f"Processing error: {str(exc)}",
            })

    assessment = evaluate_claim(records) if records else None

    document_warnings = [
        {
            "source_file": record.get("source_file"),
            "document_type": record.get("document_type"),
            "warning": warning,
        }
        for record in records
        for warning in record.get("warnings", [])
    ]

    return {
        "uploaded_documents": len(files),
        "duplicate_files": duplicate_files,
        "duplicate_invoices": duplicate_invoices,
        "classified_documents": classifications,
        "extracted_records": records,
        "document_warnings": document_warnings,
        "assessment": assessment,
        "note": (
            "Assessment is preliminary. Verify extracted fields "
            "and policy evidence before making a claim decision."
        ),
    }


uploaded_files = st.file_uploader(
    "Upload claim documents",
    type=["pdf", "png", "jpg", "jpeg"],
    accept_multiple_files=True,
    help="PDF, PNG and JPG files. Maximum 15 MB per file.",
)

if uploaded_files:
    st.write(f"**{len(uploaded_files)} document(s) selected**")

    for file in uploaded_files:
        st.write(f"📄 {file.name} — {file.size / 1024:.1f} KB")

if st.button(
    "Process Claim Documents",
    type="primary",
    disabled=not uploaded_files,
):
    with st.spinner("Processing documents. Please wait..."):
        try:
            result = process_documents(uploaded_files)
            st.session_state["claim_result"] = result
        except Exception as exc:
            st.error(f"Claim processing failed: {exc}")

result = st.session_state.get("claim_result")

if result:
    st.divider()
    st.header("Claim Processing Results")

    col1, col2, col3 = st.columns(3)

    col1.metric("Uploaded Documents", result["uploaded_documents"])
    col2.metric(
        "Successfully Extracted",
        len(result["extracted_records"]),
    )
    col3.metric(
        "Duplicate Files",
        len(result["duplicate_files"]),
    )

    with st.expander("Document Classification", expanded=True):
        st.json(result["classified_documents"])

    with st.expander("Extracted Information", expanded=True):
        st.json(result["extracted_records"])

    with st.expander("Duplicate Files and Invoices"):
        st.write("Duplicate files")
        st.json(result["duplicate_files"])
        st.write("Duplicate invoices")
        st.json(result["duplicate_invoices"])

    with st.expander("Document Warnings"):
        st.json(result["document_warnings"])

    st.header("Claim Assessment")

    if result["assessment"] is not None:
        st.json(result["assessment"])
    else:
        st.warning(
            "No usable documents were extracted. "
            "A claim assessment could not be generated."
        )

    st.warning(result["note"])

    st.download_button(
        "Download Complete Claim Results (JSON)",
        data=json.dumps(result, indent=2, default=str),
        file_name="claim_assessment_results.json",
        mime="application/json",
    )

st.divider()
st.caption(
    "Star Health Claims Copilot | AI-assisted preliminary assessment. "
    "Final claim decisions require authorized human review."
)
