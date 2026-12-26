# Evaluation Summary

## 1. Gold-Set Evaluation

The claims assessment pipeline was evaluated against a 20-claim reference dataset.

| Metric | Result |
|---|---:|
| Total claims evaluated | 20 |
| Decision matches | 18 |
| Decision mismatches | 2 |
| Decision accuracy | 90% |
| Mean absolute payable amount error | INR 200.59 |

### Evaluation observations

- One decision mismatch involved a partial-versus-approve classification, while the payable amount matched.
- Another mismatch involved a query-versus-approve classification and an invoice line-item reconciliation discrepancy.
- Minor payable differences were observed due to rounding and extraction variations.

## 2. M7 Rule Evaluation

A controlled before-and-after comparison was performed for five scenarios to evaluate the M7 rule changes effective January 1, 2027.

| Metric | Result |
|---|---:|
| Scenarios evaluated | 5 |
| Decision changes | 1 |
| Claim-type changes | 2 |

The evaluation checks the effect of the updated rules against legacy behavior. Changes in payable amounts are scenario-dependent and should not be interpreted as a general increase or decrease in claim payouts.

## 3. Limitations

- Results depend on document quality and OCR accuracy.
- Invoice extraction and line-item reconciliation can affect assessment outcomes.
- The evaluation dataset is limited and does not establish production-grade accuracy.
- The system generates preliminary assessments; final claim decisions require authorized human review.

## 4. Reproducibility

Detailed machine-readable evaluation outputs are retained locally and excluded from the public repository to avoid exposing claim-level financial details.

