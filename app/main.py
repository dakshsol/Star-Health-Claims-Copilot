
from __future__ import annotations
import tempfile
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import BackgroundTasks
import json
import re
import hashlib
from dataclasses import asdict
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image

from app.services.classification import classify_document
from app.services.decision_engine import evaluate_claim
from app.services.extraction import extract_document_fields
from app.services.fraud_detection import detect_fraud_flags
from app.services.ocr import extract_text_from_pil
from app.services.pdf_extractor import extract_text_from_pdf


BASE_DIR = Path(__file__).resolve().parent.parent
CLAIMS_DIR = BASE_DIR / "data" / "claims"
EXTRACTIONS_FILE = BASE_DIR / "all_extraction_results.json"

app = FastAPI(
    title="Star Health Claims Copilot",
    description="Document classification, extraction and claim assessment API.",
    version="1.0.0",
)
# In-memory evaluation job store (prototype)
EVAL_JOBS: dict[str, dict] = {}

def process_eval_claim(job_id: str, payload: dict):
    EVAL_JOBS[job_id]["status"] = "processing"

    try:
        records = []
        seen_hashes = set()

        with httpx.Client(timeout=60.0, follow_redirects=True) as client:
            for index, file_url in enumerate(payload["files"]):
                response = client.get(file_url)
                response.raise_for_status()

                content = response.content
                if not content:
                    continue

                if len(content) > 15 * 1024 * 1024:
                    raise ValueError("A document exceeds the 15 MB limit.")

                file_hash = hashlib.sha256(content).hexdigest()
                if file_hash in seen_hashes:
                    continue
                seen_hashes.add(file_hash)

                filename = f"eval_{job_id}_{index}{Path(file_url).suffix.lower()}"

                with tempfile.TemporaryDirectory() as temp_dir:
                    file_path = Path(temp_dir) / filename
                    file_path.write_bytes(content)

                    if file_path.suffix.lower() == ".pdf":
                        pages = extract_text_from_pdf(file_path)
                        text = "\n".join(
                            page.get("text", "") for page in pages
                        )
                    elif file_path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                        image = Image.open(BytesIO(content)).convert("RGB")
                        text = extract_text_from_pil(
                            image=image,
                            source=filename,
                        ).text
                    else:
                        raise ValueError(
                            f"Unsupported document type: {file_path.suffix}"
                        )

                if not text.strip():
                    continue

                classification = classify_document(text)

                if (
                    classification.review_required
                    or classification.document_type in {"unknown", "ambiguous"}
                ):
                    continue

                record = extract_document_fields(
                    text,
                    classification.document_type,
                    source_file=f"{payload['claim_id']}/{filename}",
                )
                records.append(record)

        if not records:
            raise ValueError("No usable documents could be extracted.")

        assessment = evaluate_claim(
            records,
            network=payload.get("network"),
        )

        all_fields = {}
        for record in records:
            all_fields.update(record.get("fields", {}))

        def normalized_value(value):
            if isinstance(value, dict):
                return value.get("normalized") or value.get("raw")
            return value

        fields = {
            "patient_name": all_fields.get("patient_name"),
            "admission_date": normalized_value(
                all_fields.get("admission_date")
            ),
            "discharge_date": normalized_value(
                all_fields.get("discharge_date")
            ),
            "diagnosis": all_fields.get("diagnosis"),
            "total_billed": assessment.get("billed_amount"),
        }

                # Fraud and consistency checks
                        # Run fraud and consistency checks
        existing_records = []

        if EXTRACTIONS_FILE.exists():
            with EXTRACTIONS_FILE.open("r", encoding="utf-8") as f:
                existing_records = json.load(f)

        fraud_flags = detect_fraud_flags(
            records=records,
            claim_id=payload["claim_id"],
            existing_records=existing_records,
        )
        #fraud_flags = []

        # 1. Duplicate bill detection across different claims
        invoice = next(
            (
                r.get("fields", {})
                for r in records
                if r.get("document_type") == "invoice"
            ),
            {},
        )

        current_policy = str(
            invoice.get("policy_number") or payload.get("policy_number") or ""
        ).strip().upper()

        current_bill = str(
            invoice.get("bill_number") or ""
        ).strip().upper()

        if EXTRACTIONS_FILE.exists() and current_policy and current_bill:
            with EXTRACTIONS_FILE.open("r", encoding="utf-8") as f:
                existing_records = json.load(f)

            for old in existing_records:
                source = str(old.get("source_file", ""))
                if re.search(
                    rf"(^|[\\/]){re.escape(payload['claim_id'])}([\\/]|$)",
                    source,
                    re.IGNORECASE,
                ):
                    continue

                old_fields = old.get("fields", {})
                if (
                    old.get("document_type") == "invoice"
                    and str(old_fields.get("policy_number") or "").strip().upper()
                    == current_policy
                    and str(old_fields.get("bill_number") or "").strip().upper()
                    == current_bill
                ):
                    fraud_flags.append("duplicate_bill")
                    break

        # 2. Impossible admission/discharge dates
        admission = normalized_value(all_fields.get("admission_date"))
        discharge = normalized_value(all_fields.get("discharge_date"))

        try:
            if admission and discharge:
                admission_dt = datetime.fromisoformat(str(admission)[:10])
                discharge_dt = datetime.fromisoformat(str(discharge)[:10])

                if discharge_dt < admission_dt:
                    fraud_flags.append("impossible_dates")
        except (ValueError, TypeError):
            fraud_flags.append("impossible_dates")

        # 3. Invoice total versus line-item total
        line_items = invoice.get("line_items", [])
        invoice_total = invoice.get("total_amount")

        try:
            if invoice_total is not None and line_items:
                item_total = sum(
                    float(item.get("amount", 0) or 0)
                    for item in line_items
                )

                if abs(float(invoice_total) - item_total) > max(
                    10.0, float(invoice_total) * 0.01
                ):
                    fraud_flags.append("total_mismatch")
        except (ValueError, TypeError):
            fraud_flags.append("total_mismatch")

        # 4. Member/patient name and age consistency
        member_card = next(
            (
                r.get("fields", {})
                for r in records
                if r.get("document_type") == "member_id_card"
            ),
            {},
        )

        member_name = str(
            member_card.get("member_name") or ""
        ).strip().casefold()

        patient_names = [
            str(r.get("fields", {}).get("patient_name") or "").strip().casefold()
            for r in records
            if r.get("document_type") in {"invoice", "discharge_summary"}
        ]

        names_mismatch = bool(
            member_name
            and any(name and name != member_name for name in patient_names)
        )

        invalid_age = False
        dob = normalized_value(member_card.get("date_of_birth"))

        try:
            if dob and admission:
                dob_dt = datetime.fromisoformat(str(dob)[:10])
                admission_dt = datetime.fromisoformat(str(admission)[:10])
                age = (
                    admission_dt.year
                    - dob_dt.year
                    - (
                        (admission_dt.month, admission_dt.day)
                        < (dob_dt.month, dob_dt.day)
                    )
                )
                invalid_age = age < 0 or age > 120
        except (ValueError, TypeError):
            invalid_age = True

        if names_mismatch or invalid_age:
            fraud_flags.append("name_age_mismatch")

        fraud_flags = sorted(set(fraud_flags))

        EVAL_JOBS[job_id].update({
            "status": "ready",
            "result": {
                "decision": assessment["decision"],
                "payable_amount": assessment["payable_amount"],
                "fields": fields,
                "fraud_flags":fraud_flags,
                "claim_type": assessment.get("claim_type", "inpatient"),
                "decision_reason": assessment.get("decision_reason", ""),
                "warnings": assessment.get("warnings", []),
            },
        })

    except Exception as exc:
        EVAL_JOBS[job_id].update({
            "status": "failed",
            "error": str(exc),
        })

@app.post("/api/eval/claims")
def submit_eval_claim(
    payload: dict,
    background_tasks: BackgroundTasks,
):
    claim_id = payload.get("claim_id")
    policy_number = payload.get("policy_number")
    files = payload.get("files")
    network = payload.get("network")

    if not claim_id or not policy_number:
        raise HTTPException(
            status_code=400,
            detail="claim_id and policy_number are required.",
        )

    if not isinstance(files, list) or not files:
        raise HTTPException(
            status_code=400,
            detail="At least one document URL is required.",
        )

    if network is not None and not isinstance(network, bool):
        raise HTTPException(
            status_code=400,
            detail="network must be true, false, or null.",
        )

    job_id = str(uuid.uuid4())

    EVAL_JOBS[job_id] = {
        "status": "queued",
    }

    background_tasks.add_task(
        process_eval_claim,
        job_id,
        payload,
    )

    return {
        "status_url": f"/api/eval/claims/{job_id}"
    }


@app.get("/api/eval/claims/{job_id}")
def get_eval_claim_status(job_id: str):
    if job_id not in EVAL_JOBS:
        raise HTTPException(
            status_code=404,
            detail="Evaluation job not found.",
        )

    job = EVAL_JOBS[job_id]

    response = {
        "status": job["status"],
    }

    if job["status"] == "ready":
        response["result"] = job["result"]

    elif job["status"] == "failed":
        response["error"] = job.get("error")

    return response

@app.get("/health")
def health():
    return {"status": "healthy", "service": "Star Health Claims Copilot"}


@app.get("/claims")
def list_claims():
    if not CLAIMS_DIR.exists():
        return {"claims": [], "total": 0}

    claims = sorted(
        folder.name
        for folder in CLAIMS_DIR.iterdir()
        if folder.is_dir() and re.fullmatch(r"CLM\d+", folder.name)
    )
    return {"claims": claims, "total": len(claims)}


@app.get("/claims/{claim_id}")
def get_claim(claim_id: str):
    if not re.fullmatch(r"CLM\d+", claim_id):
        raise HTTPException(status_code=400, detail="Invalid claim ID")

    if not EXTRACTIONS_FILE.exists():
        raise HTTPException(status_code=404, detail="Extraction results not found")

    with EXTRACTIONS_FILE.open("r", encoding="utf-8") as file:
        all_records = json.load(file)

    records = [
        record for record in all_records
        if re.search(
            rf"(^|[\\/]){re.escape(claim_id)}([\\/]|$)",
            str(record.get("source_file", "")),
            re.IGNORECASE,
        )
    ]

    if not records:
        raise HTTPException(status_code=404, detail="No extracted documents found")

    # assessment = evaluate_claim(records)

    # return {
    #     "claim_id": claim_id,
    #     "documents": records,
    #     "assessment": assessment,
    # }

    assessment = evaluate_claim(records)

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
        "claim_id": claim_id,
        "documents": records,
        "document_warnings": document_warnings,
        "assessment": assessment,
    }


@app.post("/claims/upload")
async def upload_claim_documents(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one document")

    # records = []
    # classifications = []
    records = []
    classifications = []
    seen_file_hashes = {}
    duplicate_files = []
    seen_invoice_keys = {}
    duplicate_invoices = []


    for uploaded_file in files:
        filename = uploaded_file.filename or "uploaded_document"
        suffix = Path(filename).suffix.lower()

        if suffix not in {".pdf", ".png", ".jpg", ".jpeg"}:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {filename}",
            )

        content = await uploaded_file.read()

        if not content:
            classifications.append({
                "filename": filename,
                "document_type": "unknown",
                "error": "Empty file",
            })
            continue

        if len(content) > 15 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds 15 MB: {filename}",
            )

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
            # if suffix == ".pdf":
            #     import tempfile

            #     with tempfile.NamedTemporaryFile(suffix=".pdf") as temp_file:
            #         temp_file.write(content)
            #         temp_file.flush()
            #         pages = extract_text_from_pdf(temp_file.name)

            #     text = "\n".join(page.get("text", "") for page in pages)
            if suffix == ".pdf":
                 import tempfile
                 with tempfile.TemporaryDirectory() as temp_dir:
                      pdf_path = Path(temp_dir) / "uploaded.pdf"
                      pdf_path.write_bytes(content)
                      pages = extract_text_from_pdf(pdf_path)
                 text = "\n".join(page.get("text", "") for page in pages)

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
            bill_number = str(fields.get("bill_number") or "").strip().upper()
            policy_number = str(fields.get("policy_number") or "").strip().upper()

            patient_name = str(fields.get("patient_name") or "").strip().upper()

            if bill_number and (policy_number or patient_name):
                invoice_key = (
                policy_number or patient_name,
                bill_number,
                )
            # if bill_number and policy_number:
            #     invoice_key = (policy_number, bill_number)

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
                        # "reason": "Same policy number and invoice bill number",
                    })
                else:
                    seen_invoice_keys[invoice_key] = filename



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
            "Assessment is preliminary. Verify extracted fields and policy "
            "evidence before making a claim decision."
        ),
    }
