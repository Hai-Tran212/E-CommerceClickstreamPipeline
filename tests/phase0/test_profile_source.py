"""Correctness checks for the current learning profiler.

These cover global keys, weighted blanks, multiline records, exact identifiers,
chunk invariance, parse failures, empty input, and nonfinite values. The obsolete
tests for the removed optional reference implementation have been retired.
"""

import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/phase0/profile_source.py"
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

    def test_keys_across_chunks_and_weighted_blank_rates(self):
        path = self.csv_file(
            'article_id,description\n'
            '0001,"two\nlines"\n'
            '0002,\n'
            '0001,NA\n'
            '"   ",coat\n'
            '0003,"   "\n'
        )
        result = profiler.profile_file(path, key="article_id", chunk_size=2)
        self.assertEqual(result["rows"], 5)
        self.assertEqual(result["blank_keys"], 1)
        self.assertEqual(result["distinct_nonblank_keys"], 3)
        self.assertEqual(result["extra_key_occurrences"], 1)
        self.assertEqual(result["blank_counts"]["description"], 2)
        self.assertEqual(result["blank_rates"]["description"], 2 / 5)

    def test_identifiers_preserve_zeros_and_nonblank_spaces(self):
        path = self.csv_file(
            'article_id,description\n0001,a\n1,b\n" 0001",c\n0001,d\n'
        )
        result = profiler.profile_file(path, key="article_id", chunk_size=1)
        self.assertEqual(result["distinct_nonblank_keys"], 3)
        self.assertEqual(result["extra_key_occurrences"], 1)

    def test_transaction_results_do_not_depend_on_chunk_size(self):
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
        self.assertEqual(small["parsed_dates"], 3)
        self.assertEqual(small["bad_dates"], 1)
        self.assertEqual(small["bad_prices"], 1)
        self.assertEqual(str(small["earliest_date"]), "2019-12-31 00:00:00")
        self.assertEqual(str(small["latest_date"]), "2020-01-02 00:00:00")
        self.assertEqual(small["lowest_price"], 1.23)
        self.assertEqual(small["highest_price"], 2.5)
        self.assertEqual(small["channels"], {"1": 3, "2": 2})
        # Both matching business rows contribute; no purchases were removed.
        self.assertEqual(small["rows"], 5)

    def test_empty_file_has_unavailable_rates_and_ranges(self):
        path = self.csv_file(
            "t_dat,customer_id,article_id,price,sales_channel_id\n"
        )
        result = profiler.profile_file(path, transaction=True)
        self.assertEqual(result["rows"], 0)
        self.assertIsNone(result["blank_rates"]["t_dat"])
        self.assertIsNone(result["earliest_date"])
        self.assertIsNone(result["lowest_price"])

        entity = self.csv_file("article_id,description\n")
        result = profiler.profile_file(entity, key="article_id")
        self.assertEqual(result["distinct_nonblank_keys"], 0)
        self.assertEqual(result["extra_key_occurrences"], 0)

    def test_nonfinite_prices_do_not_set_the_finite_range(self):
        path = self.csv_file(
            "t_dat,customer_id,article_id,price,sales_channel_id\n"
            "bad,c1,0001,inf,1\n"
            "bad,c2,0002,-inf,1\n"
            "bad,c3,0003,1e2,2\n"
        )
        result = profiler.profile_file(path, transaction=True, chunk_size=1)
        self.assertEqual(result["nonfinite_prices"], 2)
        self.assertEqual(result["lowest_price"], 100.0)
        self.assertEqual(result["highest_price"], 100.0)
        self.assertIsNone(result["earliest_date"])
        self.assertEqual(result["bad_dates"], 3)

    def test_chunk_size_must_be_positive(self):
        path = self.csv_file("article_id\n0001\n")
        with self.assertRaises(ValueError):
            profiler.profile_file(path, chunk_size=0)


if __name__ == "__main__":
    unittest.main()
