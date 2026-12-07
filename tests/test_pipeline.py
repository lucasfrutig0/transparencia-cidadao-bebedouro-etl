import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from etl.config import YEARS
from etl.pipeline import run
from etl.publish import publish

FIXTURES = Path(__file__).parent / "fixtures"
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
            output = Path(directory) / "output"
            cache_path = Path(directory) / "cache.json"
            lookups: list[str] = []

            def lookup(cnpj: str) -> dict:
                lookups.append(cnpj)
                return {
                    "razao_social": f"Empresa {cnpj}",
                    "cnae_fiscal_descricao": "Administração pública em geral",
                    "data_inicio_atividade": {
                        "20000000000001": "2025-07-01",
                        "20000000000002": "2025-01-01",
                        "20000000000003": "2025-01-02",
                    }.get(cnpj, "2000-01-01"),
                    "municipio": "BEBEDOURO",
                }

            run(
                YEARS,
                local_fetch,
                output,
                PROCESSED_AT,
                cnpj_lookup=lookup,
                cache_path=cache_path,
            )
            self.assert_output_files(output)
            self.assert_amendments(output)

            def read(kind: str) -> dict[int, dict]:
                return {
                    year: json.loads(
                        (output / f"{kind}_{year}.json").read_text(encoding="utf-8")
                    )
                    for year in YEARS
                }

            summaries = read("summary")
            categories = read("categories")
            suppliers = read("suppliers")
            self.assertEqual(
                set(lookups),
                {
                    entry["cnpj"]
                    for year in YEARS
                    for entry in suppliers[year]["suppliers"]
                },
            )
            raw_output = "".join(
                path.read_text(encoding="utf-8") for path in sorted(output.iterdir())
            )
            raw_totals = "".join(
                json.dumps(data, ensure_ascii=False)
                for mapping in (summaries, categories)
                for data in mapping.values()
            )

            self.assertEqual(len(lookups), len(set(lookups)))
            self.assertIn("20000000000001", lookups)
            self.assert_deterministic(output, lookup, lookups, cache_path, len(lookups))

        self.assert_summaries(summaries)
        self.assert_categories_2025(categories[2025])
        self.assert_categories_other_years(categories)
        self.assert_suppliers(suppliers)
        self.assert_event_details(suppliers)
        self.assert_no_decoys_in_totals(raw_totals, suppliers)
        self.assert_excluded_values(raw_output)

    def assert_output_files(self, output: Path) -> None:
        expected = {
            f"{kind}_{year}.json"
            for year in YEARS
            for kind in ("summary", "categories", "suppliers")
        } | {"amendments.json"}
        self.assertEqual({path.name for path in output.iterdir()}, expected)

    def assert_amendments(self, output: Path) -> None:
        self.assertEqual(
            json.loads((output / "amendments.json").read_text(encoding="utf-8")), []
        )

    def assert_deterministic(
        self, output: Path, lookup, lookups: list[str], cache_path: Path, first_lookup_count: int
    ) -> None:
        second = output.parent / "second"
        run(
            YEARS,
            local_fetch,
            second,
            PROCESSED_AT,
            cnpj_lookup=lookup,
            cache_path=cache_path,
        )
        self.assertEqual(len(lookups), first_lookup_count)
        self.assertEqual(
            {path.name: path.read_bytes() for path in output.iterdir() if path.is_file()},
            {path.name: path.read_bytes() for path in second.iterdir() if path.is_file()},
        )

    def assert_summaries(self, summaries: dict[int, dict]) -> None:
        self.assertEqual(
            summaries[2025],
            {
                "year": 2025,
                "total_revenue": "5800.00",
                "previous_year_revenue": "9000.00",
                "revenue_change_percent": -35.56,
                "total_paid": "4220.00",
                "executed_percent": 72.76,
                "balance": "1580.00",
                "processed_at": "2026-12-01T15:00:00Z",
                "source_last_modified": "2026-11-25T10:30:00Z",
            },
        )
        self.assertEqual(summaries[2024]["total_revenue"], "9000.00")
        self.assertEqual(summaries[2024]["total_paid"], "100.00")
        self.assertIsNone(summaries[2024]["previous_year_revenue"])
        self.assertIsNone(summaries[2024]["revenue_change_percent"])
        self.assertEqual(
            summaries[2026],
            {
                "year": 2026,
                "total_revenue": "100.00",
                "previous_year_revenue": "5800.00",
                "revenue_change_percent": -98.28,
                "total_paid": "2370.00",
                "executed_percent": 2370.0,
                "balance": "-2270.00",
                "processed_at": "2026-12-01T15:00:00Z",
                "source_last_modified": "2026-11-25T10:30:00Z",
            },
        )

    def assert_categories_2025(self, categories: dict) -> None:
        self.assertEqual(categories["year"], 2025)
        self.assertEqual(
            categories["largest"],
            [
                category(
                    "SAÚDE",
                    "1750.00",
                    41.77,
                    [
                        ("11111111000191", "1000.00"),
                        ("22222222000192", "500.00"),
                        ("44444444000194", "300.00"),
                        ("55555555000195", "100.00"),
                        ("66666666000196", "50.00"),
                    ],
                ),
                category("SANEAMENTO", "1200.00", 28.64, [("12121212000100", "1200.00")]),
                category("EDUCAÇÃO", "800.00", 19.09, [("77777777000197", "800.00")]),
                category("URBANISMO", "400.00", 9.55, [("88888888000198", "400.00")]),
                category(
                    "ASSISTÊNCIA SOCIAL", "100.00", 2.39, [("99999999000199", "100.00")]
                ),
            ],
        )
        self.assertEqual(
            categories["smallest"],
            [
                category("AGRICULTURA", "-60.00", -1.43, [("10101010000101", "-60.00")]),
                category(
                    "ASSISTÊNCIA SOCIAL", "100.00", 2.39, [("99999999000199", "100.00")]
                ),
                category("URBANISMO", "400.00", 9.55, [("88888888000198", "400.00")]),
                category("EDUCAÇÃO", "800.00", 19.09, [("77777777000197", "800.00")]),
                category("SANEAMENTO", "1200.00", 28.64, [("12121212000100", "1200.00")]),
            ],
        )

    def assert_categories_other_years(self, categories: dict[int, dict]) -> None:
        self.assertEqual(categories[2024]["year"], 2024)
        expected_2024 = [category("SAÚDE", "100.00", 100.0, [("11111111000191", "100.00")])]
        self.assertEqual(categories[2024]["largest"], expected_2024)
        self.assertEqual(categories[2024]["smallest"], expected_2024)

        self.assertEqual(categories[2026]["year"], 2026)
        self.assertEqual(
            categories[2026]["largest"],
            [
                category(
                    "SAÚDE",
                    "2370.00",
                    100.0,
                    [
                        ("20000000000001", "220.00"),
                        ("20000000000002", "200.00"),
                        ("20000000000003", "190.00"),
                        ("20000000000004", "180.00"),
                        ("20000000000005", "170.00"),
                    ],
                )
            ],
        )

    def assert_suppliers(self, suppliers: dict[int, dict]) -> None:
        self.assertEqual(suppliers[2024]["suppliers"][0]["total_paid"], "100.00")
        self.assertEqual(suppliers[2025]["suppliers"][0]["total_paid"], "1200.00")

        ranking = suppliers[2026]["suppliers"]
        self.assertEqual(suppliers[2026]["year"], 2026)
        self.assertEqual(len(ranking), 20)
        self.assertEqual(
            [(entry["cnpj"], entry["total_paid"]) for entry in ranking[:3]],
            [
                ("20000000000001", "220.00"),
                ("20000000000002", "200.00"),
                ("20000000000003", "190.00"),
            ],
        )
        self.assertEqual(ranking[-1]["cnpj"], "20000000000019")

        first = ranking[0]
        self.assertEqual(first["position"], 1)
        self.assertEqual(first["name"], "Empresa 20000000000001")
        self.assertEqual(first["cnae"], "Administração pública em geral")
        self.assertEqual(first["share_percent"], 9.28)
        self.assertEqual(first["opening_date"], "2025-07-01")
        self.assertEqual(first["city"], "BEBEDOURO")
        self.assertTrue(first["recent_company"])
        self.assertFalse(ranking[1]["recent_company"])
        self.assertTrue(ranking[2]["recent_company"])
        self.assertEqual(
            first["expenses"][0],
            {
                "history": "",
                "empenho_number": "123",
                "agency": "SAÚDE",
                "issue_date": "15/06/2026",
                "event": "Valor Pago",
                "value": "210.00",
            },
        )
        self.assertEqual(first["expenses"][1]["value"], "10.00")
        self.assertEqual(ranking[1]["expenses"][0]["history"], "Aquisição de equipamentos")

    def assert_event_details(self, suppliers: dict[int, dict]) -> None:
        entry = next(
            item
            for item in suppliers[2025]["suppliers"]
            if item["cnpj"] == "11111111000191"
        )
        self.assertEqual(
            {expense["event"] for expense in entry["expenses"]},
            {"Valor Pago", "Empenhado"},
        )
        empenhado = next(e for e in entry["expenses"] if e["event"] == "Empenhado")
        self.assertEqual(empenhado["value"], "999999.99")
        self.assertEqual(empenhado["empenho_number"], "123")

        other = next(
            item
            for item in suppliers[2025]["suppliers"]
            if item["cnpj"] == "77777777000197"
        )
        self.assertEqual(other["total_paid"], "800.00")
        self.assertEqual(
            {expense["event"] for expense in other["expenses"]},
            {"Valor Pago", "Reforço", "Anulação", "Valor Liquidado"},
        )

    def assert_no_decoys_in_totals(self, raw_totals: str, suppliers: dict[int, dict]) -> None:
        decoys = ("999999.99", "888888.88", "-777777.77", "666666.66")
        paid_values = {
            entry["total_paid"]
            for year in YEARS
            for entry in suppliers[year]["suppliers"]
        }
        self.assertFalse(paid_values.intersection(decoys))
        for decoy in ("999.999,99", "888.888,88", "777.777,77", "666.666,66"):
            self.assertNotIn(decoy, raw_totals)

    def assert_excluded_values(self, raw_output: str) -> None:
        for excluded in ("444678", "ATENÇÃO BÁSICA", '"category": "CULTURA"'):
            self.assertNotIn(excluded, raw_output)


def prepare_publish_dirs(directory: str) -> tuple[Path, Path]:
    source = Path(directory) / "output"
    destination = Path(directory) / "web"
    source.mkdir()
    destination.mkdir()
    return source, destination


class PublishTest(unittest.TestCase):
    def test_publish_skips_identical_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source, destination = prepare_publish_dirs(directory)
            files = {"summary_2026.json": "{}\n", "amendments.json": "[]\n"}
            for name, body in files.items():
                (source / name).write_text(body, encoding="utf-8")
                target = destination / name
                target.write_text(body, encoding="utf-8")
                os.utime(target, (1000000000, 1000000000))

            self.assertFalse(publish(source, destination))
            self.assertEqual(
                [
                    (path.name, path.stat().st_mtime)
                    for path in sorted(destination.iterdir())
                ],
                [
                    ("amendments.json", 1000000000),
                    ("summary_2026.json", 1000000000),
                ],
            )

    def test_publish_copies_changed_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source, destination = prepare_publish_dirs(directory)
            (source / "summary_2026.json").write_text('{"year": 2026}\n', encoding="utf-8")
            (source / "amendments.json").write_text("[]\n", encoding="utf-8")
            (destination / "summary_2026.json").write_text(
                '{"year": 2025}\n', encoding="utf-8"
            )
            unchanged = destination / "amendments.json"
            unchanged.write_text("[]\n", encoding="utf-8")
            os.utime(unchanged, (1000000000, 1000000000))

            self.assertTrue(publish(source, destination))
            self.assertEqual(
                (destination / "summary_2026.json").read_text(encoding="utf-8"),
                '{"year": 2026}\n',
            )
            self.assertEqual(unchanged.stat().st_mtime, 1000000000)

    def test_publish_ignores_processed_at_only_changes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source, destination = prepare_publish_dirs(directory)
            published = (
                "{\n"
                '  "year": 2026,\n'
                '  "total_paid": "10.00",\n'
                '  "processed_at": "2026-12-01T00:00:00Z"\n'
                "}\n"
            )
            target = destination / "summary_2026.json"
            target.write_text(published, encoding="utf-8")
            (source / "summary_2026.json").write_text(
                published.replace("2026-12-01T00:00:00Z", "2026-12-08T00:00:00Z"),
                encoding="utf-8",
            )
            os.utime(target, (1000000000, 1000000000))

            self.assertFalse(publish(source, destination))
            self.assertEqual(target.read_text(encoding="utf-8"), published)
            self.assertEqual(target.stat().st_mtime, 1000000000)


if __name__ == "__main__":
    unittest.main()
