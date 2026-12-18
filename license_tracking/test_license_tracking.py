from datetime import date
import json
import unittest

from license_tracking import (
    CsvReportExporter,
    FixedClock,
    InMemoryLicenseRepository,
    JsonReportExporter,
    License,
    LicenseService,
    LicenseValidationError,
    LicenseValidator,
)


class LicenseServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = InMemoryLicenseRepository()
        self.exporter = CsvReportExporter()
        self.clock = FixedClock(date(2026, 12, 18))
        self.service = LicenseService(
            self.repo,
            self.exporter,
            self.clock,
            LicenseValidator(),
        )

    def test_register_and_report_statuses(self) -> None:
        self.service.register_license(License("L-1", "Clinic A", date(2027, 5, 1)))
        self.service.register_license(License("L-2", "Clinic B", date(2025, 1, 1)))
        self.service.register_license(License("L-3", "Clinic C", date(2027, 1, 1), revoked=True))

        csv_output = self.service.build_report()
        self.assertIn("L-1,Clinic A,active,2027-05-01", csv_output)
        self.assertIn("L-2,Clinic B,expired,2025-01-01", csv_output)
        self.assertIn("L-3,Clinic C,revoked,2027-01-01", csv_output)

    def test_swap_exporter_adapter_without_changing_core(self) -> None:
        self.service.register_license(License("L-1", "Clinic A", date(2027, 5, 1)))
        json_service = LicenseService(self.repo, JsonReportExporter(), self.clock)

        parsed = json.loads(json_service.build_report())
        self.assertEqual(
            parsed,
            [
                {
                    "id": "L-1",
                    "holder": "Clinic A",
                    "status": "active",
                    "expires_on": "2027-05-01",
                }
            ],
        )

    def test_revoke_updates_state_without_changing_core(self) -> None:
        self.service.register_license(License("L-10", "Clinic D", date(2027, 10, 10)))
        updated = self.service.revoke_license("L-10")
        self.assertTrue(updated.revoked)

    def test_duplicate_id_raises(self) -> None:
        lic = License("L-1", "Clinic A", date(2027, 5, 1))
        self.service.register_license(lic)
        with self.assertRaises(LicenseValidationError):
            self.service.register_license(lic)


if __name__ == "__main__":
    unittest.main()
