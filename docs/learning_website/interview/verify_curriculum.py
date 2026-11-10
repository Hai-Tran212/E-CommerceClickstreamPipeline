"""Validate reviewed teaching examples and original fixtures; not a submission server."""

import copy
import json
import re
import runpy
import sqlite3
import unittest
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CATALOG = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
CHALLENGES = json.loads((HERE / "local_challenges.json").read_text(encoding="utf-8"))[
    "challenges"
]
PYTHON = runpy.run_path(str(HERE / "reference_python.py"))
SQL = json.loads((HERE / "reference_sql.json").read_text(encoding="utf-8"))
COUNTS = {
    "python_examples": 0,
    "sql_examples": 0,
    "python_cases": 0,
    "sql_cases": 0,
    "negative_controls": 0,
    "local_links": 0,
}


def equivalent(actual, expected, comparison):
    if comparison == "decimal_string":
        if not isinstance(actual, str):
            return False
        try:
            return Decimal(actual) == Decimal(expected)
        except InvalidOperation:
            return False
    if comparison == "bag_rows":
        return Counter(tuple(row) for row in actual) == Counter(
            tuple(row) for row in expected
        )
    if comparison == "ordered_rows":
        return [list(row) for row in actual] == expected
    if type(actual) is not type(expected):
        return False
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def sql_result(challenge, case, query):
    """Only authored schemas/rows are loaded into a fresh in-memory database."""
    with sqlite3.connect(":memory:") as connection:
        connection.executescript(challenge["schema"])
        for table, rows in case["input"].items():
            if re.fullmatch(r"[a-z_]+", table) is None:
                raise ValueError("Invalid fixture table name")
            columns = len(
                connection.execute(f'PRAGMA table_info("{table}")').fetchall()
            )
            placeholders = ",".join("?" for _ in range(columns))
            connection.executemany(
                f'INSERT INTO "{table}" VALUES ({placeholders})', rows
            )
        return connection.execute(query).fetchall()


class CurriculumChecks(unittest.TestCase):
    def test_catalog_and_dependencies(self):
        questions = CATALOG["problems"]
        self.assertEqual(len(questions), len({item["id"] for item in questions}))
        self.assertEqual(
            Counter(item["track"] for item in questions), {"python": 86, "sql": 59}
        )
        for item in questions:
            with self.subTest(problem=item["id"]):
                self.assertRegex(
                    item["url"], r"^https://leetcode\.com/problems/[a-z0-9-]+/$"
                )
                self.assertIn(item["difficulty"], ("Easy", "Medium", "Hard"))
                self.assertEqual(item["verification"], "official_problem_page")
                self.assertEqual(item["verified_on"], "2026-11-10")
                self.assertFalse(item["local_judge_available"])
                self.assertIn(item["theory_id"], CATALOG["theory"])
                self.assertTrue(all(tag in CATALOG["tags"] for tag in item["tags"]))
                catalog_name = (
                    "SQL_CATALOG.md" if item["track"] == "sql" else "PYTHON_CATALOG.md"
                )
                self.assertIn(
                    f"[{item['id']}. {item['title']}]({item['url']})",
                    (HERE / catalog_name).read_text(encoding="utf-8"),
                )
        visited, active = set(), set()

        def visit(key):
            self.assertNotIn(key, active, "Prerequisite cycle")
            if key in visited:
                return
            active.add(key)
            topic = CATALOG["theory"][key]
            self.assertTrue((HERE / topic["path"]).exists())
            for previous in topic["prerequisites"]:
                self.assertIn(previous, CATALOG["theory"])
                visit(previous)
            active.remove(key)
            visited.add(key)

        for key in CATALOG["theory"]:
            visit(key)
        for tag in CATALOG["tags"].values():
            self.assertTrue(all(key in CATALOG["theory"] for key in tag["theory_ids"]))

    def test_marked_examples(self):
        identities = set()
        for path in sorted((HERE / "theory").glob("*.md")):
            content = path.read_text(encoding="utf-8")
            self.assertIn("```text", content, "Every theory card needs an illustration")
            self.assertIn("Checkpoint", content)
            for language, body in re.findall(
                r"```(python|sql)\n(.*?)\n```", content, re.DOTALL
            ):
                marker = re.search(
                    r"^(?:# study-check: |-- sql-check: )([a-z0-9-]+)$",
                    body,
                    re.MULTILINE,
                )
                if marker is None:
                    continue
                with self.subTest(example=marker[1]):
                    self.assertNotIn(marker[1], identities)
                    identities.add(marker[1])
                    if language == "python":
                        # Execute only the explicitly marked, reviewed author examples.
                        exec(  # noqa: S102 - only marked, reviewed author examples
                            compile(body, str(path), "exec"),
                            {"__name__": "__reviewed_example__"},
                        )
                        COUNTS["python_examples"] += 1
                    else:
                        expected = re.search(r"^-- expected: (.+)$", body, re.MULTILINE)
                        self.assertIsNotNone(expected)
                        with sqlite3.connect(":memory:") as connection:
                            rows = [
                                list(row) for row in connection.execute(body).fetchall()
                            ]
                        self.assertEqual(rows, json.loads(expected[1]))
                        COUNTS["sql_examples"] += 1

    def test_original_cases(self):
        self.assertEqual(len({item["id"] for item in CHALLENGES}), 11)
        known_ids = {item["id"] for item in CATALOG["problems"]}
        for challenge in CHALLENGES:
            self.assertEqual(challenge["origin"], "local-original")
            self.assertTrue(
                all(key in CATALOG["theory"] for key in challenge["theory_ids"])
            )
            self.assertTrue(all(key in CATALOG["tags"] for key in challenge["tags"]))
            self.assertTrue(set(challenge["leetcode_refs"]).issubset(known_ids))
            self.assertEqual(
                {case["visibility"] for case in challenge["cases"]},
                {"sample", "submission"},
            )
            for case in challenge["cases"]:
                with self.subTest(challenge=challenge["id"], case=case["name"]):
                    if challenge["track"] == "python":
                        function = PYTHON[challenge["id"].lower()]
                        arguments = copy.deepcopy(case["input"])
                        if "expected_error" in case:
                            with self.assertRaises(ValueError) as raised:
                                function(arguments)
                            self.assertEqual(
                                type(raised.exception).__name__, case["expected_error"]
                            )
                        else:
                            actual = function(arguments)
                            self.assertTrue(
                                equivalent(
                                    actual, case["expected"], challenge["comparison"]
                                ),
                                (actual, case["expected"]),
                            )
                        self.assertEqual(arguments, case["input"], "Input mutation")
                        COUNTS["python_cases"] += 1
                    else:
                        actual = sql_result(challenge, case, SQL[challenge["id"]])
                        self.assertTrue(
                            equivalent(
                                actual, case["expected"], challenge["comparison"]
                            ),
                            (actual, case["expected"]),
                        )
                        COUNTS["sql_cases"] += 1

    def test_negative_controls(self):
        by_id = {item["id"]: item for item in CHALLENGES}
        wrong_queries = {
            "SQL01": "SELECT c.id, COUNT(*),COALESCE(SUM(e.amount),0) FROM customers c LEFT JOIN events e ON e.customer_id=c.id GROUP BY c.id ORDER BY c.id",
            "SQL02": "WITH r AS(SELECT id,team,amount,ROW_NUMBER() OVER(PARTITION BY team ORDER BY amount DESC,id) AS n FROM measurements) SELECT team,id,amount FROM r WHERE n<=2",
            "SQL03": "SELECT id,SUM(amount) OVER(ORDER BY day_no) FROM events ORDER BY day_no,id",
            "SQL05": "SELECT id FROM customers WHERE id NOT IN(SELECT customer_id FROM purchases) ORDER BY id",
        }
        for key, query in wrong_queries.items():
            challenge = by_id[key]
            case = challenge["cases"][0]
            actual = sql_result(challenge, case, query)
            self.assertFalse(
                equivalent(actual, case["expected"], challenge["comparison"]), key
            )
            COUNTS["negative_controls"] += 1
        challenge = by_id["PY06"]
        case = next(
            item for item in challenge["cases"] if item["name"] == "tiny_digits"
        )
        wrong = str(sum(float(text) for text in case["input"]))
        self.assertFalse(equivalent(wrong, case["expected"], "decimal_string"))
        self.assertFalse(equivalent([[1], [1]], [[1]], "bag_rows"))
        COUNTS["negative_controls"] += 2

    def test_local_links(self):
        for path in HERE.rglob("*.md"):
            prose = re.sub(r"```[\s\S]*?```", "", path.read_text(encoding="utf-8"))
            for target in re.findall(r"(?<!!)\[[^\]]+\]\(([^)\n]+)\)", prose):
                if not target.startswith(("https://", "http://", "#")):
                    self.assertTrue(
                        (path.parent / target.split("#")[0]).exists(),
                        (str(path), target),
                    )
                    COUNTS["local_links"] += 1


def main():
    for key in COUNTS:
        COUNTS[key] = 0
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CurriculumChecks)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    report = {
        "status": "PASSED" if result.wasSuccessful() else "FAILED",
        "checked_at_utc": datetime.now(UTC).isoformat(),
        "python_problem_links": 86,
        "sql_problem_links": 59,
        "learning_tags": len(CATALOG["tags"]),
        "theory_cards": len(CATALOG["theory"]),
        "sqlite_version": sqlite3.sqlite_version,
        **COUNTS,
        "scope": "Reviewed local examples/original fixtures and catalog consistency; no LeetCode submissions, untrusted runner or web implementation.",
    }
    output = REPO / "data/probes/interview_curriculum.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
