"""Regression checks for the public README and Pages calendar. Runs offline."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from update_activity import first_month, save, validate


class ActivityTest(unittest.TestCase):
    def test_dates_and_views(self):
        for end, start in [(date(2027, 1, 1), date(2026, 2, 1)),
                           (date(2028, 2, 29), date(2027, 3, 1)),
                           (date(2028, 12, 31), date(2028, 1, 1))]:
            self.assertEqual(first_month(end), start)
            history = {start + timedelta(days=i): 0 for i in range((end-start).days+1)}
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                md = root / "README.md"
                md.write_bytes(b"Before\n<!-- activity:start -->\n<!-- activity:end -->\nAfter\n")
                save(history, root)
                empty = md.read_bytes()
                history[end] = 3
                history[start] = 41
                save(history, root)
                output = md.read_bytes()
                self.assertNotEqual(output, empty)
                self.assertNotIn(b'href=', output)
                self.assertEqual(output.count(b'<details>'), 14)
                self.assertIn(b'<summary align="center"><picture>', output)
                self.assertTrue(output.startswith(b"Before\n"))
                self.assertTrue(output.endswith(b"After\n"))
                save(history, root)
                self.assertEqual(md.read_bytes(), output)
                data = json.loads((root / "assets/activity/data.json").read_bytes())
                self.assertEqual(len(data["months"]), 12)
                self.assertEqual(data["total"], 44)
                self.assertEqual([n for m in data["months"] for n in m["counts"]], list(history.values()))
                self.assertEqual(len(list((root / "assets/activity").glob("*.svg"))), 24)
                for graphic in root.glob("activity*.svg"):
                    svg = graphic.read_bytes()
                    self.assertIn(b"44 contributions", svg)
                    self.assertEqual(b"<animate" in svg, "still" not in graphic.stem)

    def test_missing_or_invalid_records(self):
        day = date(2026, 3, 1)
        row = {"date": day.isoformat(), "contributionCount": 4}
        for rows in [[], [row, row], [dict(row, contributionCount=-1)],
                     [dict(row, contributionCount=3)], [dict(row, contributionCount=True)]]:
            record = {"totalContributions": 4, "weeks": [{"contributionDays": rows}]}
            with self.assertRaises(ValueError):
                validate(record, day, day)


if __name__ == "__main__":
    unittest.main()
