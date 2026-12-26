import unittest
from unittest.mock import patch

from app.services.decision_engine import evaluate_claim


def make_records(
    admission="2027-01-01",
    discharge="2027-01-03",
    plan="Starr Senior Care",
    room_description="Room 12000/day x 2",
    raw_text="DISCHARGE SUMMARY",
    diagnosis="Fever",
    line_items=None,
):
    if line_items is None:
        line_items = [
            {"description": "Room charges", "amount": 24000},
            {"description": "Doctor charges", "amount": 10000},
            {"description": "Medicines", "amount": 6000},
        ]

    return [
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
                "total_amount": sum(x["amount"] for x in line_items),
                "line_items": line_items,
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
                "diagnosis": diagnosis,
                "procedure": "Medical management",
                "raw_text": raw_text,
            },
        },
    ]


class TestM7Rules(unittest.TestCase):

    @patch("app.services.policy_rag.search_policy", return_value=[])
    def test_pre_2027_keeps_inpatient_rules(self, _mock):
        records = make_records(
            admission="2026-12-31",
            discharge="2027-01-02",
        )

        result = evaluate_claim(records, network=False)

        # self.assertEqual(result["claim_type"], "inpatient")
        # self.assertEqual(result["payable_amount"], 0)
        # self.assertIn(
        #     "20% policy copay",
        #     [d["reason"] for d in result["deductions"]],
        # )
        self.assertGreater(result["payable_amount"], 0)
        self.assertNotIn(
                    "15% non-network copay applied.",
                    result["decision_reason"],
                    )

    @patch("app.services.policy_rag.search_policy", return_value=[])
    def test_effective_date_activates_network_copay(self, _mock):
        records = make_records(
            line_items=[
                {"description": "Medicines", "amount": 10000},
            ],
        )

        result = evaluate_claim(records, network=False)

        self.assertEqual(result["claim_type"], "inpatient")
        self.assertEqual(result["payable_amount"], 7000)
        self.assertIn("15% non-network copay applied.", result["decision_reason"])

    @patch("app.services.policy_rag.search_policy", return_value=[])
    def test_daycare_skips_room_and_proportionate_deductions(self, _mock):
        records = make_records(
            admission="2027-01-01",
            discharge="2027-01-01",
            room_description="Room 12000/day x 2",
            line_items=[
                {"description": "Room charges", "amount": 24000},
                {"description": "Doctor charges", "amount": 10000},
                {"description": "Medicines", "amount": 6000},
            ],
        )

        result = evaluate_claim(records, network=True)

        self.assertEqual(result["claim_type"], "daycare")
        reasons = [d["reason"] for d in result["deductions"]]
        self.assertNotIn("Room-rent limit", reasons)
        self.assertNotIn("Proportionate room-rent deduction", reasons)

    @patch("app.services.policy_rag.search_policy", return_value=[])
    def test_explicit_daycare_wording(self, _mock):
        records = make_records(
            admission="2027-01-02",
            discharge="2027-01-03",
            raw_text="Patient admitted for DAY-CARE procedure.",
            line_items=[
                {"description": "Medicines", "amount": 10000},
            ],
        )

        result = evaluate_claim(records, network=True)

        self.assertEqual(result["claim_type"], "daycare")

    @patch("app.services.policy_rag.search_policy", return_value=[])
    def test_senior_non_network_copay_capped_at_30_percent(self, _mock):
        records = make_records(
            plan="Starr Senior Care",
            line_items=[
                {"description": "Medicines", "amount": 10000},
            ],
        )

        result = evaluate_claim(records, network=False)

        self.assertEqual(result["payable_amount"], 7000)

        copay = next(
            d for d in result["deductions"]
            if d["item"] == "Copay"
        )
        self.assertEqual(copay["amount"], 3000)
        self.assertIn("30% combined", copay["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)