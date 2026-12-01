import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from etl.pipeline import run

FIXTURES = Path(__file__).parent / "fixtures"
YEARS = (2024, 2025, 2026)
PROCESSED_AT = datetime(2026, 12, 1, 15, tzinfo=timezone.utc)
SOURCE_MODIFIED = datetime(2026, 11, 25, 10, 30, tzinfo=timezone.utc)


def local_fetch(kind: str, year: int) -> tuple[bytes, datetime]:
    path = FIXTURES / f"{kind}-bebedouro-{year}.csv"
    return path.read_bytes(), SOURCE_MODIFIED


def category(name: str, paid: str, share: float, suppliers: list[tuple[str, str]]) -> dict:
    return {
        "category": name,
        "total_paid": paid,
        "share_percent": share,
        "suppliers": [{"cnpj": cnpj, "total_paid": value} for cnpj, value in suppliers],
    }


class PipelineTest(unittest.TestCase):
    def test_pipeline_produces_summary_and_categories(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            run(YEARS, local_fetch, output, PROCESSED_AT)

            expected_files = {
                f"{kind}_{year}.json" for year in YEARS for kind in ("summary", "categories")
            }
            self.assertEqual({path.name for path in output.iterdir()}, expected_files)

            summaries = {
                year: json.loads((output / f"summary_{year}.json").read_text(encoding="utf-8"))
                for year in YEARS
            }
            categories_2025 = json.loads(
                (output / "categories_2025.json").read_text(encoding="utf-8")
            )
            raw_output = "".join(
                path.read_text(encoding="utf-8") for path in sorted(output.iterdir())
            )

            second = output / "second"
            run(YEARS, local_fetch, second, PROCESSED_AT)
            self.assertEqual(
                {path.name: path.read_bytes() for path in output.iterdir() if path.is_file()},
                {path.name: path.read_bytes() for path in second.iterdir() if path.is_file()},
            )

        self.assertEqual(
            summaries[2025],
            {
                "year": 2025,
                "total_revenue": "5800.00",
                "previous_year_revenue": "9000.00",
                "revenue_change_percent": -35.56,
                "total_paid": "4340.00",
                "executed_percent": 74.83,
                "balance": "1460.00",
                "processed_at": "2026-12-01T15:00:00Z",
                "source_last_modified": "2026-11-25T10:30:00Z",
            },
        )
        self.assertEqual(summaries[2024]["total_revenue"], "9000.00")
        self.assertEqual(summaries[2024]["total_paid"], "100.00")
        self.assertIsNone(summaries[2024]["previous_year_revenue"])
        self.assertIsNone(summaries[2024]["revenue_change_percent"])
        self.assertEqual(summaries[2026]["total_revenue"], "100.00")
        self.assertEqual(summaries[2026]["previous_year_revenue"], "5800.00")

        self.assertEqual(
            categories_2025,
            {
                "year": 2025,
                "largest": [
                    category(
                        "SAÚDE",
                        "1750.00",
                        40.6,
                        [
                            ("11111111000191", "1000.00"),
                            ("22222222000192", "500.00"),
                            ("44444444000194", "300.00"),
                            ("55555555000195", "100.00"),
                            ("66666666000196", "50.00"),
                        ],
                    ),
                    category("SANEAMENTO", "1200.00", 27.84, [("12121212000100", "1200.00")]),
                    category("EDUCAÇÃO", "800.00", 18.56, [("77777777000197", "800.00")]),
                    category("URBANISMO", "400.00", 9.28, [("88888888000198", "400.00")]),
                    category(
                        "ASSISTÊNCIA SOCIAL",
                        "100.00",
                        2.32,
                        [("99999999000199", "100.00")],
                    ),
                ],
                "smallest": [
                    category("AGRICULTURA", "60.00", 1.39, [("10101010000101", "60.00")]),
                    category(
                        "ASSISTÊNCIA SOCIAL",
                        "100.00",
                        2.32,
                        [("99999999000199", "100.00")],
                    ),
                    category("URBANISMO", "400.00", 9.28, [("88888888000198", "400.00")]),
                    category("EDUCAÇÃO", "800.00", 18.56, [("77777777000197", "800.00")]),
                    category("SANEAMENTO", "1200.00", 27.84, [("12121212000100", "1200.00")]),
                ],
            },
        )

        for excluded in (
            "999.999,99",
            "888.888,88",
            "777.777,77",
            "666.666,66",
            "444678",
            "ATENÇÃO BÁSICA",
        ):
            self.assertNotIn(excluded, raw_output)


if __name__ == "__main__":
    unittest.main()
