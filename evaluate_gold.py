import json
from pathlib import Path
from statistics import mean

from app.services.decision_engine import evaluate_claim

with open("data/gold_set_20.json", encoding="utf-8") as f:
    gold = json.load(f)

with open("all_extraction_results.json", encoding="utf-8") as f:
    records = json.load(f)

results = []
correct = 0
amount_errors = []

print("\n" + "=" * 75)
print("STAR HEALTH CLAIMS COPILOT - GOLD SET EVALUATION")
print("=" * 75)

for expected in gold:
    claim_id = expected["claim_id"]

    claim_records = [
        r for r in records
        if claim_id in Path(r.get("source_file", "")).parts
    ]

    if not claim_records:
        print(f"{claim_id}: NO DOCUMENTS FOUND")
        continue

    actual = evaluate_claim(claim_records)

    expected_decision = expected["decision"].lower()
    actual_decision = actual["decision"].lower()

    decision_match = expected_decision == actual_decision

    if decision_match:
        correct += 1

    expected_amount = float(expected["payable_amount"])
    actual_amount = actual["payable_amount"]

    amount_error = (
        abs(expected_amount - float(actual_amount))
        if actual_amount is not None else None
    )

    if amount_error is not None:
        amount_errors.append(amount_error)

    results.append({
        "claim_id": claim_id,
        "expected_decision": expected_decision,
        "actual_decision": actual_decision,
        "decision_match": decision_match,
        "expected_payable": expected_amount,
        "actual_payable": actual_amount,
        "amount_error": amount_error,
        "warnings": actual["warnings"],
        "deductions": actual["deductions"],
    })

    status = "PASS" if decision_match else "MISMATCH"

    print(
        f"{claim_id} | {status:8} | "
        f"Expected: {expected_decision:7} | "
        f"Actual: {actual_decision:7} | "
        f"Expected payable: {expected_amount:10.2f} | "
        f"Actual payable: {str(actual_amount):>10}"
    )

accuracy = correct / len(gold) * 100 if gold else 0
mae = mean(amount_errors) if amount_errors else None

print("\n" + "=" * 75)
print("EVALUATION SUMMARY")
print("=" * 75)
print(f"Gold claims:             {len(gold)}")
print(f"Claims evaluated:        {len(results)}")
print(f"Decision matches:        {correct}")
print(f"Decision mismatches:     {len(results) - correct}")
print(f"Decision accuracy:       {accuracy:.2f}%")
print(f"Payable amount MAE:      {mae:.2f}" if mae is not None else "Payable amount MAE: N/A")

print("\nMISMATCH DETAILS")
for r in results:
    if not r["decision_match"]:
        print(f"\n{r['claim_id']}: {r['expected_decision']} -> {r['actual_decision']}")
        print("Warnings:", r["warnings"])

with open("gold_evaluation_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print("\nSaved: gold_evaluation_results.json")
print("=" * 75)
