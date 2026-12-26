import unittest

from app.services.fraud_detection import detect_fraud_flags


class TestFraudDetection(unittest.TestCase):

    def test_duplicate_bill(self):
        records = [{
            "document_type": "invoice",
            "fields": {
                "policy_number": "POL123",
                "bill_number": "BILL001",
            },
        }]

        existing = [{
            "document_type": "invoice",
            "source_file": "CLM999/invoice.pdf",
            "fields": {
                "policy_number": "POL123",
                "bill_number": "BILL001",
            },
        }]

        flags = detect_fraud_flags(records, "CLM001", existing)
        self.assertIn("duplicate_bill", flags)

    def test_impossible_dates(self):
        records = [{
            "document_type": "invoice",
            "fields": {
                "admission_date": "2026-11-27",
                "discharge_date": "2026-11-21",
            },
        }]

        flags = detect_fraud_flags(records, "CLM001")
        self.assertIn("impossible_dates", flags)

    def test_total_mismatch(self):
        records = [{
            "document_type": "invoice",
            "fields": {
                "total_amount": 10000,
                "line_items": [
                    {"amount": 4000},
                    {"amount": 3000},
                ],
            },
        }]

        flags = detect_fraud_flags(records, "CLM001")
        self.assertIn("total_mismatch", flags)

    def test_name_mismatch(self):
        records = [
            {
                "document_type": "member_id_card",
                "fields": {
                    "member_name": "Rahul Sharma",
                    "date_of_birth": "1990-01-01",
                },
            },
            {
                "document_type": "invoice",
                "fields": {
                    "patient_name": "Amit Sharma",
                    "admission_date": "2026-11-21",
                },
            },
        ]

        flags = detect_fraud_flags(records, "CLM001")
        self.assertIn("name_age_mismatch", flags)


if __name__ == "__main__":
    unittest.main()