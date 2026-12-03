"""Unit tests for labs/lab1/pr_flow.py analysis (no network)."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "labs" / "lab1"))
import pr_flow  # noqa: E402

END = datetime(2026, 3, 1, tzinfo=timezone.utc)


def rec(n, created, closed="", merged="", bot=False):
    return {"number": n, "author": "b[bot]" if bot else "u", "is_bot": bot,
            "created_at": created, "closed_at": closed, "merged_at": merged}


class TestPercentile(unittest.TestCase):
    def test_nearest_rank(self):
        self.assertEqual(pr_flow.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 50), 5)
        self.assertEqual(pr_flow.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 85), 9)
        self.assertEqual(pr_flow.percentile([7], 95), 7)


class TestBots(unittest.TestCase):
    def test_bot_detection(self):
        self.assertTrue(pr_flow.is_bot({"login": "dependabot[bot]", "type": "Bot"}))
        self.assertTrue(pr_flow.is_bot({"login": "k8s-infra-cherrypick-robot", "type": "User"}))
        self.assertFalse(pr_flow.is_bot({"login": "alice", "type": "User"}))
        self.assertTrue(pr_flow.is_bot({"login": "redhat-chai-bot", "type": "User"}))
        self.assertFalse(pr_flow.is_bot_login("vbottu"))


class TestAnalyse(unittest.TestCase):
    def setUp(self):
        self.records = [
            # open before window, merged inside: departure, 30 days in system
            rec(1, "2026-01-01T00:00:00Z", "2026-01-31T00:00:00Z", "2026-01-31T00:00:00Z"),
            # created and closed (not merged) inside window
            rec(2, "2026-02-01T00:00:00Z", "2026-02-03T00:00:00Z"),
            # created inside, still open
            rec(3, "2026-02-10T00:00:00Z"),
            # bot PR, merged inside
            rec(4, "2026-02-11T00:00:00Z", "2026-02-12T00:00:00Z", "2026-02-12T00:00:00Z", bot=True),
        ]

    def test_counts_and_bot_filter(self):
        m = pr_flow.analyse([dict(r) for r in self.records], END, 28 * 2, exclude_bots=True)
        c = m["counts"]
        self.assertEqual(c["bots_removed"], 1)
        self.assertEqual(c["merged"], 1)
        self.assertEqual(c["departures"], 2)
        self.assertEqual(c["closed_unmerged"], 1)
        self.assertEqual(m["wip"]["end"], 1)

    def test_bots_kept(self):
        m = pr_flow.analyse([dict(r) for r in self.records], END, 56, exclude_bots=False)
        self.assertEqual(m["counts"]["merged"], 2)

    def test_time_in_system_and_little(self):
        m = pr_flow.analyse([dict(r) for r in self.records], END, 56, exclude_bots=True)
        self.assertEqual(m["time_in_system_days"]["merged"]["p50"], 30.0)
        self.assertEqual(m["littles_law"]["W_mean_days_closed"], 16.0)  # (30 + 2) / 2
        self.assertEqual(len(m["throughput_weekly"]["weeks"]), 8)
        self.assertEqual(sum(w["merged"] for w in m["throughput_weekly"]["weeks"]), 1)


if __name__ == "__main__":
    unittest.main()
