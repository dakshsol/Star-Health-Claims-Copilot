# Star Health Claims Copilot

An AI-powered health insurance claims processing and decision-support prototype. It automates document ingestion, OCR, classification, structured information extraction, policy retrieval, claim validation, fraud indicators, and preliminary claim assessment.

## Key Features

- **Multimodal document ingestion:** Supports PDF documents, scanned PDFs, and images.
- **OCR and text extraction:** Uses PyMuPDF and Tesseract OCR.
- **Document classification:** Identifies invoices, discharge summaries, prescriptions, lab reports, and member ID cards.
- **Structured extraction:** Extracts patient, policy, hospitalization, diagnosis, invoice, and line-item information.
- **Policy retrieval:** Uses Sentence Transformers to retrieve relevant policy passages.
- **Rules-based claim assessment:** Evaluates room-rent limits, proportionate deductions, non-payable expenses, cataract sub-limits, and copay.
- **M7 rule implementation:** Handles the 1 January 2027 effective date, day-care exemptions, non-network copay, and the 30% combined copay cap.
- **Fraud and consistency indicators:** Detects duplicate bills, impossible dates, invoice arithmetic mismatches, and member/patient name or age inconsistencies.
- **Evaluation API:** Supports claim submission and asynchronous status retrieval.
- **Optional vision fallback:** Includes a standalone Ollama Qwen2.5-VL extraction fallback.

## Technology Stack

- Python 3.13
- FastAPI and Uvicorn
- PyMuPDF
- Tesseract OCR
- Pillow and OpenCV
- Sentence Transformers (`all-MiniLM-L6-v2`)
- Ollama and Qwen2.5-VL (optional standalone fallback)
- Pydantic
- Python unittest

## Project Structure

```text
Star_Health_Claims_Copilot/
├── app/
│   ├── main.py
│   └── services/
│       ├── classification.py
│       ├── extraction.py
│       ├── ocr.py
│       ├── pdf_extractor.py
│       ├── ollama_fallback.py
│       ├── policy_rag.py
│       ├── decision_engine.py
│       └── fraud_detection.py
├── data/
│   ├── claims/
│   ├── policies/
│   └── gold_set_20.json
├── tests/
│   ├── test_m7_rules.py
│   └── test_fraud_detection.py
├── evaluate_gold.py
├── evaluate_m7.py
├── requirements.txt
├── CHANGELOG.md
├── ARCHITECTURE.md
└── README.md
```

## Setup

### Prerequisites

- Python 3.11 or later
- Tesseract OCR installed and available in PATH
- Ollama is optional and only required for the standalone vision fallback.

### Installation

Create and activate a virtual environment:

```powershell
python -m venv test
.\test\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### Optional vision fallback

Install Ollama and pull the vision model if you want to use the standalone fallback:

```powershell
ollama pull qwen2.5vl:3b
```

## Run the API

From the project root:

```powershell
uvicorn app.main:app --reload
```

Open the interactive API documentation:

`http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health check |
| GET | `/claims` | List claims |
| GET | `/claims/{claim_id}` | Retrieve claim details |
| POST | `/claims/upload` | Upload claim documents |
| POST | `/api/eval/claims` | Submit claim evaluation |
| GET | `/api/eval/claims/{job_id}` | Retrieve evaluation status and result |

The evaluation endpoint accepts claim identifiers, a policy number, document URLs, and an optional network-status value. It returns a status URL that can be polled for the completed assessment.

## M7 Rule Handling

M7 rules apply to claims with an admission date on or after **1 January 2027**.

- Claims admitted before the effective date retain legacy inpatient treatment.
- Day-care is identified through explicit day-care wording or same-day admission and discharge.
- Eligible day-care claims are exempt from room-rent capping and proportionate room-rent deductions.
- Other applicable deductions remain in effect.
- Post-effective-date non-network claims receive an additional 15% copay.
- Combined age-based and network copay is capped at 30%.
- Claim type and decision reasoning are included in the assessment response.

## Fraud and Consistency Checks

The system identifies the following review indicators:

- `duplicate_bill`: Matching policy and bill identifiers found in existing claim records.
- `impossible_dates`: Invalid hospitalization dates or discharge before admission.
- `total_mismatch`: Invoice total differs materially from the sum of line items.
- `name_age_mismatch`: Member/patient name inconsistency or implausible age.

These indicators support manual review. They do not establish fraud and do not independently reject claims.

## Evaluation and Test Results

### Document extraction

| Metric | Result |
|---|---:|
| Documents processed | 286 |
| Successful extractions | 286 |
| Empty extractions | 0 |
| Failed extractions | 0 |

### Gold-set evaluation

| Metric | Result |
|---|---:|
| Gold claims evaluated | 20 |
| Decision matches | 18 |
| Decision accuracy | 90% |
| Payable amount MAE | INR 200.59 |

Two known decision mismatches remain under review:

- **CLM002:** Expected partial; actual approve.
- **CLM007:** Expected approve; actual query due to invoice arithmetic mismatch.

The query outcome for CLM007 is retained as a safety-oriented manual-review result.

### M7 evaluation

Five additional controlled scenarios were evaluated using legacy and M7 rule behavior.

| Metric | Result |
|---|---:|
| Scenarios evaluated | 5 |
| Claim-type changes | 2 |
| Decision changes | 1 |
| Legacy total payable | INR 66,399.99 |
| M7 total payable | INR 95,633.33 |

Scenarios cover pre-cutoff inpatient treatment, explicit day-care, same-day admission and discharge, non-network copay, and the senior combined-copay cap.

### Automated tests

Run the complete test suite:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Latest verified result: **9 tests passed** (5 M7 rule tests and 4 fraud detection tests).

Run the evaluation scripts:

```powershell
python evaluate_gold.py
python evaluate_m7.py
```

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the processing pipeline, API components, M7 implementation, technology stack, and current limitations.

See [CHANGELOG.md](CHANGELOG.md) for implementation history.

## Limitations

- Evaluation jobs currently use in-memory tracking and background processing.
- Production-grade authentication, authorization, and persistent job storage are not implemented.
- Policy retrieval provides supporting evidence; it does not automatically determine every decision-engine rule.
- The Qwen2.5-VL fallback is standalone and is not integrated into the complete OCR pipeline.
- Fraud indicators require human investigation.
- The gold evaluation still contains two known mismatches.
- Production deployment, monitoring, persistent audit logging, and a complete human approval workflow require further work.

## Responsible Use

Star Health Claims Copilot is a prototype for preliminary claims assessment and decision support. It is not an official insurer settlement system. All claim decisions must be validated by authorized claims personnel before any real-world action.
