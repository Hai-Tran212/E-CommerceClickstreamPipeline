"""Regression checks for chunk aggregation, using tiny CSVs only."""

import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/phase0/profile_source_reference.py"
spec = importlib.util.spec_from_file_location("profile_source", SCRIPT)
profiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profiler)


class ProfileSourceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

    def csv_file(self, text):
        path = Path(self.directory.name) / "source.csv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_global_keys_weighted_blanks_and_multiline_records(self):
        path = self.csv_file(
            'article_id,description\n'
            '0001,"two\nlines"\n'
            '0002,\n'
            '0001,NA\n'
            '"   ",coat\n'
            '0003,"   "\n'
        )
        result = profiler.profile_file(path, key="article_id", chunk_size=2,
                                       sample_size=3)
        self.assertEqual(result["rows"], 5)
        self.assertEqual(result["key"], {
            "column": "article_id", "blank_count": 1,
            "distinct_nonblank": 3, "extra_nonblank_occurrences": 1,
        })
        self.assertEqual(result["blank_counts"]["description"], 2)
        self.assertEqual(result["blank_rates"]["description"], 2 / 5)
        self.assertEqual(result["sample"]["rows"], 3)
        # Literal NA is preserved as text, and the multiline field is one row.
        self.assertEqual(result["sample"]["blank_counts"]["description"], 1)

    def test_keys_are_not_trimmed_or_converted_to_numbers(self):
        path = self.csv_file(
            'article_id,description\n0001,a\n1,b\n" 0001",c\n0001,d\n'
        )
        result = profiler.profile_file(path, key="article_id", chunk_size=1)
        self.assertEqual(result["key"]["distinct_nonblank"], 3)
        self.assertEqual(result["key"]["extra_nonblank_occurrences"], 1)

    def test_transaction_summary_is_independent_of_chunk_boundaries(self):
        path = self.csv_file(
            "t_dat,customer_id,article_id,price,sales_channel_id\n"
            "2020-01-02,c1,0001,1.2300,1\n"
            "broken,c2,0002,nope,2\n"
            ' ,c3,0003,"   ",2\n'
            "2019-12-31,c4,0004,2.5,1\n"
            "2020-01-02,c1,0001,1.2300,1\n"
        )
        small = profiler.profile_file(path, transaction=True, chunk_size=2)
        large = profiler.profile_file(path, transaction=True, chunk_size=100)
        self.assertEqual(small, large)
        tx = small["transactions"]
        self.assertEqual(tx["parsed_dates"], 3)
        self.assertEqual(tx["bad_nonblank_dates"], 1)
        self.assertEqual(tx["bad_nonblank_prices"], 1)
        self.assertEqual(tx["date_min"], "2019-12-31T00:00:00")
        self.assertEqual(tx["date_max"], "2020-01-02T00:00:00")
        self.assertEqual(tx["price_min"], 1.23)
        self.assertEqual(tx["max_written_fractional_digits"], 4)
        self.assertEqual(tx["channels"], {"1": 3, "2": 2})
        self.assertEqual(small["sample"]["repeated_complete_row_occurrences"], 1)

    def test_empty_file_has_unavailable_rates_and_ranges(self):
        path = self.csv_file(
            "t_dat,customer_id,article_id,price,sales_channel_id\n"
        )
        result = profiler.profile_file(path, transaction=True)
        self.assertEqual(result["rows"], 0)
        self.assertIsNone(result["blank_rates"]["t_dat"])
        self.assertIsNone(result["transactions"]["date_min"])
        self.assertIsNone(result["transactions"]["price_min"])

    def test_nonfinite_prices_are_separate_from_finite_range(self):
        path = self.csv_file(
            "t_dat,customer_id,article_id,price,sales_channel_id\n"
            "bad,c1,0001,inf,1\n"
            "bad,c2,0002,-inf,1\n"
            "bad,c3,0003,1e2,2\n"
        )
        result = profiler.profile_file(path, transaction=True, chunk_size=1)
        tx = result["transactions"]
        self.assertEqual(tx["nonfinite_prices"], 2)
        self.assertEqual(tx["price_min"], 100.0)
        self.assertEqual(tx["price_max"], 100.0)
        self.assertIsNone(tx["date_min"])
        self.assertEqual(tx["bad_nonblank_dates"], 3)
        self.assertIsNone(tx["max_written_fractional_digits"])


if __name__ == "__main__":
    unittest.main()
