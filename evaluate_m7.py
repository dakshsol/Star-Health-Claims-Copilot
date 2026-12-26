
import copy
import json
from pathlib import Path
from unittest.mock import patch

from app.services.decision_engine import evaluate_claim


def make_records(
    admission,
    discharge,
    plan="Starr Senior Care",
    network=True,
    raw_text="DISCHARGE SUMMARY",
    room_description="Room 12000/day x 2",
    line_items=None,
):
    if line_items is None:
        line_items = [
            {"description": "Room charges", "amount": 24000},
            {"description": "Doctor charges", "amount": 10000},
            {"description": "Medicines", "amount": 6000},
        ]

    total = sum(item["amount"] for item in line_items)

    records = [
        {
            "document_type": "member_id_card",
            "fields": {
                "plan": plan,
                "sum_insured": 500000,
                "date_of_birth": "1970-01-01",
            },
        },
        {
            "document_type": "invoice",
            "fields": {
                "total_amount": total,
                "line_items": copy.deepcopy(line_items),
                "room_description": room_description,
            },
        },
        {
            "document_type": "discharge_summary",
            "fields": {
                "admission_date": {
                    "raw": admission,
                    "normalized": admission,
                },
                "discharge_date": {
                    "raw": discharge,
                    "normalized": discharge,
                },
                "diagnosis": "Fever",
                "procedure": "Medical management",
                "raw_text": raw_text,
            },
        },
    ]

    return records


SCENARIOS = [
    {
        "id": "M7-01",
        "name": "Pre-cutoff inpatient control",
        "records": make_records(
            "2026-12-31",
            "2027-01-02",
            network=False,
        ),
        "network": False,
        "legacy_dates": ("2026-12-31", "2027-01-02"),
    },
    {
        "id": "M7-02",
        "name": "Explicit day-care wording",
        "records": make_records(
            "2027-01-02",
            "2027-01-03",
            raw_text="Patient admitted for DAY-CARE procedure.",
        ),
        "network": True,
        "legacy_dates": ("2026-12-31", "2027-01-02"),
    },
    {
        "id": "M7-03",
        "name": "Same-day admission and discharge",
        "records": make_records(
            "2027-01-01",
            "2027-01-01",
        ),
        "network": True,
        "legacy_dates": ("2026-12-31", "2027-01-01"),
    },
    {
        "id": "M7-04",
        "name": "Non-network inpatient claim",
        "records": make_records(
            "2027-01-02",
            "2027-01-03",
            plan="Starr Family Floater",
            network=False,
            line_items=[
                {"description": "Medicines", "amount": 10000},
            ],
        ),
        "network": False,
        "legacy_dates": ("2026-12-31", "2027-01-02"),
    },
    {
        "id": "M7-05",
        "name": "Senior non-network copay cap",
        "records": make_records(
            "2027-01-02",
            "2027-01-03",
            plan="Starr Senior Care",
            network=False,
            line_items=[
                {"description": "Medicines", "amount": 10000},
            ],
        ),
        "network": False,
        "legacy_dates": ("2026-12-31", "2027-01-02"),
    },
]


def set_dates(records, admission, discharge):
    updated = copy.deepcopy(records)

    summary = next(
        r for r in updated
        if r["document_type"] == "discharge_summary"
    )

    summary["fields"]["admission_date"] = {
        "raw": admission,
        "normalized": admission,
    }
    summary["fields"]["discharge_date"] = {
        "raw": discharge,
        "normalized": discharge,
    }

    return updated


def run_engine(records, network):
    # Policy retrieval is mocked so this evaluation tests
    # decision calculations without loading embedding models.
    with patch(
        "app.services.policy_rag.search_policy",
        return_value=[],
    ):
        return evaluate_claim(records, network=network)


def summarize(result):
    return {
        "decision": result.get("decision"),
        "payable_amount": result.get("payable_amount"),
        "claim_type": result.get("claim_type"),
        "deductions": result.get("deductions", []),
        "warnings": result.get("warnings", []),
        "decision_reason": result.get("decision_reason"),
    }


def main():
    results = []

    for scenario in SCENARIOS:
        legacy_records = set_dates(
            scenario["records"],
            *scenario["legacy_dates"],
        )

        legacy = run_engine(
            legacy_records,
            network=scenario["network"],
        )

        m7 = run_engine(
            scenario["records"],
            network=scenario["network"],
        )

        old_payable = legacy.get("payable_amount")
        new_payable = m7.get("payable_amount")

        difference = (
            round(new_payable - old_payable, 2)
            if old_payable is not None and new_payable is not None
            else None
        )

        results.append({
            "scenario_id": scenario["id"],
            "scenario": scenario["name"],
            "before_legacy_rules": summarize(legacy),
            "after_m7_rules": summarize(m7),
            "payable_change": difference,
            "decision_changed": (
                legacy.get("decision") != m7.get("decision")
            ),
            "claim_type_changed": (
                legacy.get("claim_type") != m7.get("claim_type")
            ),
        })

    valid_before = [
        r["before_legacy_rules"]["payable_amount"]
        for r in results
        if r["before_legacy_rules"]["payable_amount"] is not None
    ]

    valid_after = [
        r["after_m7_rules"]["payable_amount"]
        for r in results
        if r["after_m7_rules"]["payable_amount"] is not None
    ]

    report = {
        "evaluation": "M7 controlled before-and-after comparison",
        "effective_date": "2027-01-01",
        "scenario_count": len(results),
        "decision_changes": sum(
            r["decision_changed"] for r in results
        ),
        "claim_type_changes": sum(
            r["claim_type_changed"] for r in results
        ),
        "legacy_total_payable": round(sum(valid_before), 2),
        "m7_total_payable": round(sum(valid_after), 2),
        "legacy_average_payable": (
            round(sum(valid_before) / len(valid_before), 2)
            if valid_before else None
        ),
        "m7_average_payable": (
            round(sum(valid_after) / len(valid_after), 2)
            if valid_after else None
        ),
        "scenarios": results,
    }

    output_path = Path("m7_evaluation_results.json")
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n========== M7 EVALUATION ==========")
    print(f"Scenarios evaluated: {report['scenario_count']}")
    print(f"Decision changes: {report['decision_changes']}")
    print(f"Claim type changes: {report['claim_type_changes']}")
    print(f"Legacy total payable: INR {report['legacy_total_payable']}")
    print(f"M7 total payable: INR {report['m7_total_payable']}")
    print(f"Legacy average payable: INR {report['legacy_average_payable']}")
    print(f"M7 average payable: INR {report['m7_average_payable']}")

    print("\n---------- SCENARIO RESULTS ----------")

    for item in results:
        before = item["before_legacy_rules"]
        after = item["after_m7_rules"]

        print(f"\n{item['scenario_id']}: {item['scenario']}")
        print(
            f"  Legacy: {before['decision']} | "
            f"{before['claim_type']} | "
            f"Payable: {before['payable_amount']}"
        )
        print(
            f"  M7:     {after['decision']} | "
            f"{after['claim_type']} | "
            f"Payable: {after['payable_amount']}"
        )
        print(f"  Payable change: {item['payable_change']}")

    print(f"\nDetailed results saved to: {output_path}")


if __name__ == "__main__":
    main()
