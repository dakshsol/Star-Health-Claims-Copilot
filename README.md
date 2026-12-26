# Star Health Claims Copilot

An AI-assisted, multimodal health insurance claims processing and preliminary decision-support platform. The application automates document ingestion, OCR, document classification, structured information extraction, policy evidence retrieval, financial validation, fraud indicators, and preliminary claim assessment.

The application includes a Streamlit web interface and a FastAPI backend.

## Live Application

**Streamlit Community Cloud:** [Star Health Claims Copilot](https://star-health-claims-copilot.streamlit.app/)

The deployed application allows users to upload claim documents and review extracted information, classification results, duplicate checks, policy evidence, and preliminary claim assessments.

## Screenshots

### 1. Application Home Page
![Application Home Page](screenshots/01_app_home.png)

### 2. Document Processing and Classification
![Document Processing](screenshots/02_document_processing.png)

### 3. Claim Assessment and Policy Evidence
![Claim Assessment](screenshots/03_claim_assessment.png)
## Key Features

- **Multimodal document ingestion:** Supports PDF documents, scanned PDFs, and image uploads.
- **OCR and text extraction:** Uses PyMuPDF and Tesseract OCR.
- **Document classification:** Identifies invoices, discharge summaries, prescriptions, lab reports, and member ID cards.
- **Structured information extraction:** Extracts patient, policy, hospitalization, diagnosis, invoice, and line-item information.
- **Policy evidence retrieval (RAG):** Uses lightweight keyword-based retrieval to find relevant passages from policy wording PDFs, including source filename and page information.
- **Rules-based claim assessment:** Evaluates room-rent limits, proportionate deductions, non-payable expenses, cataract sub-limits, and copayment.
- **M7 rule implementation:** Handles the 1 January 2027 effective date, day-care exemptions, non-network copay, and the 30% combined copay cap.
- **Fraud and consistency indicators:** Detects duplicate bills, impossible dates, invoice arithmetic mismatches, and member/patient name or age inconsistencies.
- **Evaluation API:** Supports claim submission and asynchronous status retrieval.
- **Optional vision fallback:** Includes a standalone Ollama Qwen2.5-VL extraction fallback.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.13 |
| Web interface | Streamlit |
| Backend API | FastAPI, Uvicorn |
| PDF processing | PyMuPDF |
| OCR | Tesseract OCR, pytesseract |
| Image processing | Pillow, OpenCV |
| Policy retrieval | Lightweight keyword-based retrieval |
| Data validation | Pydantic |
| Vision fallback | Ollama, Qwen2.5-VL (optional) |
| Testing | Python unittest |
| Deployment | Streamlit Community Cloud, Docker configuration |

## Project Structure

```text
Star_Health_Claims_Copilot/
â”œâ”€â”€ app/
â”‚   â”œâ”€â”€ main.py
â”‚   â””â”€â”€ services/
â”‚       â”œâ”€â”€ classification.py
â”‚       â”œâ”€â”€ extraction.py
â”‚       â”œâ”€â”€ ocr.py
â”‚       â”œâ”€â”€ pdf_extractor.py
â”‚       â”œâ”€â”€ ollama_fallback.py
â”‚       â”œâ”€â”€ policy_rag.py
â”‚       â”œâ”€â”€ decision_engine.py
â”‚       â””â”€â”€ fraud_detection.py
â”œâ”€â”€ data/
â”‚   â””â”€â”€ policies/
â”‚       â”œâ”€â”€ family_policy_wording.pdf
â”‚       â”œâ”€â”€ senior_policy_wording.pdf
â”‚       â””â”€â”€ smart_policy_wording.pdf
â”œâ”€â”€ tests/
â”‚   â”œâ”€â”€ test_m7_rules.py
â”‚   â””â”€â”€ test_fraud_detection.py
â”œâ”€â”€ streamlit_app.py
â”œâ”€â”€ evaluate_gold.py
â”œâ”€â”€ evaluate_m7.py
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ requirements_streamlit.txt
â”œâ”€â”€ requirements-render.txt
â”œâ”€â”€ packages.txt
â”œâ”€â”€ Dockerfile
â”œâ”€â”€ .dockerignore
â”œâ”€â”€ ARCHITECTURE.md
â”œâ”€â”€ CHANGELOG.md
â””â”€â”€ README.md
```

## Local Setup

### Prerequisites

- Python 3.11 or later
- Tesseract OCR installed and available in PATH
- Git

Ollama is optional and only required for the standalone vision fallback.

### 1. Clone the repository

```bash
git clone https://github.com/dakshsol/Star-Health-Claims-Copilot.git
cd Star-Health-Claims-Copilot
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv test
.\test\Scripts\Activate.ps1
```

### 3. Install dependencies

For the complete backend:

```powershell
pip install -r requirements.txt
```

For the Streamlit application:

```powershell
pip install -r requirements_streamlit.txt
```

Install Tesseract OCR separately and ensure it is available in the system PATH.

### 4. Run the Streamlit application

```powershell
streamlit run streamlit_app.py
```

The application will be available at:

```text
http://localhost:8501
```

### 5. Run the FastAPI backend

```powershell
uvicorn app.main:app --reload
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Optional vision fallback

Install Ollama and pull the vision model:

```powershell
ollama pull qwen2.5vl:3b
```

The vision fallback is standalone and is not required for the deployed Streamlit workflow.

## Sample Claim Processing Workflow

The deployed application supports the following workflow:

1. Upload claim documents, including scanned PDFs and images.
2. Extract text using OCR and PDF processing.
3. Classify documents into supported categories.
4. Extract structured information from each document.
5. Identify duplicate files and invoices.
6. Retrieve relevant policy passages from the selected policy wording.
7. Apply claim assessment rules and calculate applicable deductions.
8. Display the preliminary decision, payable amount, deductions, warnings, and policy evidence.

### Example workflow

A sample claim was processed using five documents:

| Document | Classification |
|---|---|
| IMG_4265.jpg | Prescription |
| IMG_5569.jpg | Member ID card |
| scan_01.pdf | Invoice |
| scan_03.pdf | Discharge summary |
| scan_05.pdf | Lab report |

**Observed assessment output:**

| Metric | Result |
|---|---:|
| Documents uploaded | 5 |
| Successfully extracted | 5 |
| Duplicate files | 0 |
| Billed amount | INR 51,950 |
| Non-payable deductions | INR 650 |
| Preliminary payable amount | INR 51,300 |
| Preliminary decision | Approve |
| Policy evidence passages retrieved | 3 |

The deductions in this example were INR 400 for attendant diet and INR 250 for gloves.

The retrieved evidence included coverage, room-rent limits, exclusions, and copayment provisions from the Smart Health policy wording.

This is an illustrative test case, not an actual insurance settlement.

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

### Document Extraction Evaluation

A dataset of 286 documents was processed.

| Metric | Result |
|---|---:|
| Documents processed | 286 |
| Successful extractions | 286 |
| Empty extractions | 0 |
| Failed extractions | 0 |

### Gold-Set Evaluation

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

### M7 Evaluation

Five additional controlled scenarios were evaluated using legacy and M7 rule behavior.

| Metric | Result |
|---|---:|
| Scenarios evaluated | 5 |
| Claim-type changes | 2 |
| Decision changes | 1 |
| Legacy total payable | INR 66,399.99 |
| M7 total payable | INR 95,633.33 |

Scenarios cover pre-cutoff inpatient treatment, explicit day-care, same-day admission and discharge, non-network copay, and the senior combined-copay cap.

### Automated Tests

Run the test suite:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Latest previously verified result: **9 tests passed** (5 M7 rule tests and 4 fraud detection tests).

Run the evaluation scripts:

```powershell
python evaluate_gold.py
python evaluate_m7.py
```

## Evaluation Results

See [EVALUATION_SUMMARY.md](EVALUATION_SUMMARY.md) for the gold-set evaluation metrics, M7 comparison results, and evaluation limitations.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the processing pipeline, API components, M7 implementation, technology stack, and current limitations.

See [CHANGELOG.md](CHANGELOG.md) for implementation history.

## Limitations

- OCR quality depends on document image quality, resolution, and formatting. Uncertain extracted values may require manual verification.
- Policy retrieval uses keyword matching and does not provide semantic embedding-based retrieval.
- Policy retrieval provides supporting evidence; it does not automatically determine every decision-engine rule.
- Evaluation jobs currently use in-memory tracking and background processing.
- Production-grade authentication, authorization, and persistent job storage are not implemented.
- The Qwen2.5-VL fallback is standalone and is not integrated into the complete OCR pipeline.
- Fraud indicators require human investigation.
- The gold evaluation still contains two known mismatches.
- Production deployment, monitoring, persistent audit logging, and a complete human approval workflow require further work.

## Responsible Use

Star Health Claims Copilot is a prototype for preliminary claims assessment and decision support. It is not an official insurer settlement system.

All extracted information, policy evidence, fraud indicators, and claim assessments must be verified by authorized claims personnel before any real-world action.
