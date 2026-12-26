# Changelog

## [2026-12-26] - M7 Rules and Evaluation

### Added
- M7 effective-date handling for claims admitted on or after 1 January 2027.
- Day-care claim identification using explicit day-care wording or same-day admission and discharge.
- Exemption from room-rent capping and proportionate deductions for eligible day-care claims.
- Additional 15% copay for post-effective-date non-network claims.
- Combined age-based and network copay capped at 30%.
- Claim type and decision reasoning in claim assessment responses.
- Evaluation API endpoints for submitting claims and checking processing status.
- Fraud and consistency checks for duplicate bills, impossible dates, invoice total mismatches, and member/patient name or age mismatches.
- Automated unit tests for M7 rules and fraud detection.

### M7 Evaluation
Five controlled scenarios were evaluated against legacy and M7 rule behavior.

| Metric | Result |
|---|---:|
| Scenarios evaluated | 5 |
| Claim-type changes | 2 |
| Decision changes | 1 |
| Legacy total payable | ₹66,399.99 |
| M7 total payable | ₹95,633.33 |

Scenarios covered:
1. Pre-cutoff inpatient control.
2. Explicit day-care wording.
3. Same-day admission and discharge.
4. Non-network inpatient copay.
5. Senior non-network copay capped at 30%.

The pre-cutoff control retained the legacy outcome. Eligible day-care claims avoided room-rent and proportionate deductions.

### Existing Gold Evaluation
- 20 claims evaluated.
- 90% decision accuracy (18/20 matches).
- Payable amount MAE: ₹200.59.
- CLM002 and CLM007 remain documented mismatches requiring further review.

### Test Status
- 5 M7 rule tests passing.
- 4 fraud detection tests passing.
- Full test suite: 9 tests passing.

### Notes
This is a claims decision-support prototype. Fraud flags are indicators for review, not proof of fraud. Final claim settlement requires authorized human review.