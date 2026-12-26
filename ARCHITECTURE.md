# System Architecture â€” Star Health Claims Copilot

## 1. Overview

Star Health Claims Copilot is a multimodal insurance-claims processing and decision-support prototype. It automates document ingestion, OCR, document classification, structured information extraction, policy retrieval, financial validation, fraud-indicator detection and preliminary claim assessment.

The system is designed around a modular processing pipeline. Each stage has a distinct responsibility so that extraction, validation and decision-making can be tested and improved independently.

**Primary objectives**
- Process digital PDFs, scanned PDFs and image-based claim documents.
- Extract and normalize important claim information.
- Identify financial inconsistencies and potential duplicate bills.
- Retrieve relevant policy passages for supporting evidence.
- Apply deterministic claim assessment rules.
- Return explainable decisions and warnings for human review.

## 2. High-Level System Architecture

The following diagram describes the logical architecture of the platform.

```mermaid
flowchart TD
    A["Claim Documents<br/>PDF / Scanned PDF / Images"] --> B["FastAPI Ingestion"]
    B --> C["PDF Extraction / OCR"]
    C --> D["Document Classification"]
    D --> E["Structured Field Extraction"]
    E --> F["Normalization and Validation"]

    F --> G["Fraud and Consistency Checks"]
    F --> H["Policy Retrieval<br/>Keyword-Based Retrieval"]

    G --> I["Claim Decision Engine"]
    H --> I

    I --> J{"Assessment Outcome"}
    J -->|Approve / Partial / Reject| K["Preliminary Claim Result"]
    J -->|Query / Uncertain| L["Human Review Required"]

    K --> M["API Response"]
    L --> M

    N["Gold Evaluation Dataset"] --> O["Evaluation Scripts"]
    M --> O
```

**Architecture note:** This is a logical component diagram. It represents the intended relationship between processing stages, not a claim that every component is implemented as a separately deployed service. The current prototype uses Python modules within one FastAPI application.

## 3. Document Processing Pipeline

### 3.1 Document Ingestion
- Accepts PDF and image documents through FastAPI.
- Supports claim-document uploads.
- Uses file hashing to identify exact duplicate files.
- Applies file-size validation to evaluation API downloads.

### 3.2 Text Extraction and OCR
- PyMuPDF extracts embedded text from digital PDFs.
- Tesseract OCR processes scanned PDFs and images.
- Pillow and OpenCV support image handling and preprocessing.
- Extracted text is passed to classification and extraction modules.

### 3.3 Document Classification

Identifies the following document categories:
- Invoice
- Discharge summary
- Prescription
- Lab report
- Member ID card

Uncertain or unknown classifications should be treated as requiring review rather than silently assigned an incorrect type.

### 3.4 Structured Information Extraction

Extracts relevant fields, including:
- Patient and member information
- Policy and bill identifiers
- Admission and discharge dates
- Diagnosis
- Invoice totals
- Invoice line items

Extracted values are normalized where possible, especially dates and financial amounts.

### 3.5 Validation and Fraud Indicators

The fraud-detection module checks:
- Duplicate bills using policy and bill identifiers.
- Impossible admission and discharge dates.
- Differences between invoice totals and line-item totals.
- Patient/member name inconsistencies.
- Invalid or implausible age values.

These checks generate informational flags. A flag is not proof of fraud and does not independently justify rejecting a claim.

### 3.6 Policy Retrieval

- PyMuPDF extracts text from the policy PDFs.
- A lightweight keyword-based retrieval approach identifies relevant policy passages.
- Retrieved passages provide supporting context for policy investigation.

**Current limitation:** Policy retrieval is available as a supporting component. Retrieved text is not automatically treated as an authoritative input to every calculation in the decision engine. This implementation does not use embedding-based semantic search.
### 3.7 Claim Decision Engine

The decision engine applies configured rules for:
- Room-rent limits.
- Proportionate deductions.
- Non-payable expenses.
- Cataract sub-limits.
- Age-based copay.
- M7 effective-date and day-care rules.
- Network-related copay.

It returns a preliminary decision, payable amount, deductions, warnings and decision reasoning.

### 3.8 API Response and Evaluation

FastAPI provides:
- Claim health and retrieval endpoints.
- Document upload.
- Claim evaluation submission.
- Evaluation job status and result retrieval.

Evaluation jobs currently use FastAPI background processing and in-memory tracking. They are not persisted in a distributed queue.

## 4. M7 Rule Handling

M7 rules apply to claims with admission dates on or after **1 January 2027**.

| Rule | Implemented behavior |
|---|---|
| Effective date | Activates M7 for eligible admission dates |
| Day-care identification | Explicit day-care wording or same-day admission and discharge |
| Room-rent capping | Not applied to eligible day-care claims |
| Proportionate deductions | Not applied to eligible day-care claims |
| Other deductions | Non-payables and applicable policy limits remain relevant |
| Network copay | Additional 15% for non-network claims |
| Combined copay | Age-based and network copay capped at 30% |
| Pre-effective-date claims | Retain legacy inpatient treatment |

The day-care classification is based on document wording or admission/discharge dates, not merely the name of a medical procedure.

The implementation is a configurable prototype and should be validated against authoritative policy wording before production use.

## 5. Logical Data Model

The following model describes the logical entities needed to represent the platform's information.

It is a proposed relational data model, not a claim that all entities are already implemented as database tables.

### 5.1 Entities

| Entity | Primary key | Important attributes | Purpose |
|---|---|---|---|
| Claim | claim_id | policy_number, claim_status | Represents an insurance claim |
| Document | document_id | claim_id, file_name, document_type, file_hash | Tracks claim documents |
| ExtractedField | field_id | document_id, field_name, raw_value, normalized_value | Stores extracted information |
| PolicyChunk | chunk_id | policy_name, text, metadata | Represents searchable policy passages |
| ClaimDecision | decision_id | claim_id, decision, payable_amount, decision_reason | Stores assessment results |
| FraudFlag | flag_id | claim_id, flag_type, description | Records potential inconsistencies |
| EvaluationJob | job_id | claim_id, status, result | Tracks evaluation requests |

### 5.2 Entity Relationships

```mermaid
erDiagram
    CLAIM ||--o{ DOCUMENT : contains
    DOCUMENT ||--o{ EXTRACTED_FIELD : produces
    CLAIM ||--o{ CLAIM_DECISION : receives
    CLAIM ||--o{ FRAUD_FLAG : generates
    CLAIM ||--o{ EVALUATION_JOB : processes

    CLAIM {
        string claim_id PK
        string policy_number
        string claim_status
    }

    DOCUMENT {
        string document_id PK
        string claim_id FK
        string file_name
        string document_type
        string file_hash
    }

    EXTRACTED_FIELD {
        string field_id PK
        string document_id FK
        string field_name
        string raw_value
        string normalized_value
    }

    CLAIM_DECISION {
        string decision_id PK
        string claim_id FK
        string decision
        decimal payable_amount
        string decision_reason
    }

    FRAUD_FLAG {
        string flag_id PK
        string claim_id FK
        string flag_type
        string description
    }

    EVALUATION_JOB {
        string job_id PK
        string claim_id FK
        string status
    }

    POLICY_CHUNK {
        string chunk_id PK
        string policy_name
        string text
        string metadata
    }
```

### 5.3 Relationship Explanation

- One claim can contain multiple documents.
- One document can produce multiple extracted fields.
- One claim can have multiple assessment decisions over time.
- One claim can generate multiple fraud or consistency flags.
- One claim can have multiple evaluation jobs.
- Policy chunks are retrieved independently using semantic search and relevant metadata.

**Implementation status:** The current prototype uses JSON extraction outputs, local policy retrieval and in-memory evaluation-job tracking. Persistent relational storage for this complete model is a proposed enhancement.

## 6. Technology Stack

| Component | Technology | Responsibility |
|---|---|---|
| Backend API | FastAPI, Uvicorn | API and request handling |
| Language | Python | Processing and business logic |
| PDF extraction | PyMuPDF | Digital PDF text extraction |
| OCR | Tesseract | Scanned document recognition |
| Image processing | Pillow, OpenCV | Image loading and preprocessing |
| Classification | Python-based classification logic | Document categorization |
| Structured extraction | Python extraction modules | Field extraction and normalization |
| Policy retrieval | PyMuPDF, Python keyword matching | Lightweight retrieval of relevant policy passages |
| Vision fallback | Ollama, Qwen2.5-VL | Optional visual extraction fallback |
| Validation | Python rules | Claim consistency checks |
| Testing | Python unittest | Automated unit testing |

## 7. Design Decisions and Trade-offs

### 7.1 Local OCR versus Vision Models

**Selected approach:** PyMuPDF and Tesseract as the primary extraction pipeline.

Advantages:
- Lightweight and cost-effective.
- Local processing reduces external service dependency.
- Easy to test and reproduce.

Trade-offs:
- OCR quality depends on scan quality.
- Complex tables and handwritten text may require additional processing.
- A vision model may perform better on certain layouts but needs more compute resources.

Qwen2.5-VL is available as a standalone fallback, not yet integrated into the automatic OCR pipeline.

### 7.2 Rule-Based Decisions versus LLM Decisions

**Selected approach:** Deterministic rule-based calculations.

Advantages:
- Reproducible payable amounts.
- Explicit and testable business rules.
- Easier to explain deductions and copay calculations.
- Less risk of an LLM inventing financial calculations.

Trade-offs:
- Policy changes require rule/configuration updates.
- Complex policy interpretation may require additional human validation.
- Rule coverage must be continuously tested.

### 7.3 Keyword-Based Policy Retrieval versus Managed Vector Database

**Selected approach:** Lightweight keyword-based retrieval using locally extracted policy text.

Advantages:
- No dependency on embedding models or a managed vector database.
- Lower infrastructure and compute requirements.
- Simple and reproducible retrieval for a prototype.

Trade-offs:
- Keyword matching may miss relevant passages when query wording differs from policy wording.
- Retrieval quality depends on text extraction, normalization and keyword matching.
- Less effective at understanding semantic relationships than embedding-based retrieval.

**Production option:** Use an embedding-based retrieval system with persistent storage, metadata filtering, policy versioning and retrieval evaluation, such as Qdrant.
### 7.4 In-Memory Jobs versus Persistent Queue

**Selected approach:** FastAPI background processing with in-memory job tracking.

Advantages:
- Simple implementation.
- Suitable for demonstrating asynchronous API behavior.
- Minimal infrastructure requirements.

Trade-offs:
- Job status is lost when the application restarts.
- No durable retries or distributed worker coordination.
- Not suitable for high-volume production processing.

**Production option:** Redis-backed task queues or a durable workflow engine.

### 7.5 JSON Outputs versus Relational Persistence

**Selected approach:** JSON-based extraction and evaluation outputs for the prototype.

Advantages:
- Easy inspection and debugging.
- Simple evaluation workflows.
- Minimal database setup.

Trade-offs:
- Limited concurrent access and querying.
- No transactional guarantees for claim updates.
- More difficult to maintain long-term audit history.

**Production option:** PostgreSQL for structured claim data and Qdrant or an equivalent vector database for policy retrieval.

## 8. Failure Handling and Human Review

| Scenario | Expected handling |
|---|---|
| Unreadable document | Report extraction failure and request review |
| Unknown document type | Flag for classification review |
| Missing critical field | Avoid making an unsupported assessment |
| Invoice total mismatch | Generate warning and query outcome where appropriate |
| Duplicate bill | Generate duplicate-bill flag |
| Impossible dates | Generate consistency flag |
| Uncertain policy evidence | Require policy verification |
| Uncertain claim outcome | Return query for human review |

Fraud indicators and extraction warnings are intended to assist authorized claim officers. They are not automatic proof of wrongdoing.

## 9. Security, Privacy and Auditability

The prototype is intended for controlled demonstration and requires additional safeguards before real-world deployment.

Production requirements include:
- Authentication and role-based access control.
- Encryption for documents and stored claim information.
- Secure secrets management.
- Restricted access to member and patient information.
- Redaction of sensitive information from application logs.
- Defined document retention and deletion policies.
- Traceable assessment reasons, deductions and warnings.
- Versioning of policy documents and decision rules.

Synthetic or anonymized data should be used in public demonstrations. Private claim documents, policy files and generated personal-data outputs must not be committed to the public repository.

## 10. Evaluation and Testing

### 10.1 Document Processing

- Total documents processed: 286.
- Successful extraction: 286.
- Empty or failed extraction results: 0.

### 10.2 Gold-Set Evaluation

| Metric | Result |
|---|---:|
| Gold-set claims evaluated | 20 |
| Decision matches | 18 |
| Decision accuracy | 90% |
| Payable amount MAE | INR 200.59 |

Two decision mismatches remain under investigation. A query outcome caused by an invoice inconsistency is retained rather than silently overriding the warning.

### 10.3 M7 Evaluation

Five controlled scenarios were evaluated.

| Metric | Result |
|---|---:|
| Scenarios evaluated | 5 |
| Claim-type changes | 2 |
| Decision changes | 1 |
| Legacy total payable | INR 66,399.99 |
| M7 total payable | INR 95,633.33 |

The M7 scenarios cover pre-effective-date behavior, explicit day-care wording, same-day admission/discharge, non-network copay and the combined copay cap.

### 10.4 Automated Tests

Nine unit tests are passing:
- Five M7 rule tests.
- Four fraud-detection tests.

Evaluation scripts and test cases are maintained separately from the application processing modules.

## 11. Scalability and Production Roadmap

| Current prototype | Proposed production enhancement |
|---|---|
| JSON-based extraction outputs | PostgreSQL-backed claim records |
| In-memory job tracking | Durable queue and worker services |
| Local policy retrieval | Persistent vector database such as Qdrant |
| Local document processing | Encrypted object storage |
| Basic API endpoints | Authentication, authorization and rate limiting |
| Basic evaluation scripts | Continuous evaluation and regression testing |
| Basic warning outputs | Officer review interface and approval workflow |
| Local execution | Containerized deployment and observability |

These enhancements would improve durability, concurrency, security, maintainability and operational monitoring.

## 12. Current Limitations

- Evaluation job tracking is in memory and is not a persistent distributed queue.
- Production-grade authentication and authorization are not implemented.
- Policy retrieval provides supporting evidence but does not automatically determine every decision-engine rule.
- The Qwen2.5-VL fallback is standalone and not integrated into the complete OCR pipeline.
- The logical relational data model is not yet implemented as PostgreSQL tables.
- Fraud flags are preliminary consistency indicators, not proof of fraudulent activity.
- Gold-set mismatches require further investigation and policy validation.
- Production deployment, monitoring, persistent audit retention and a complete human approval workflow require additional implementation.

## 13. Responsible Use

Star Health Claims Copilot is a preliminary claim assessment and decision-support prototype.

It must not independently authorize or reject real insurance claims. Extracted information, policy interpretation, fraud indicators and financial calculations must be verified by authorized claims personnel before a final decision is made.
