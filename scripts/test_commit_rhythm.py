from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import patch

from commit_rhythm import N, hourly_counts, panel


def item(sha, stamp):
    return {'sha': sha, 'commit': {'author': {'date': stamp}}}


def result(items, total=None, incomplete=False):
    return {'items': items, 'total_count': len(items) if total is None else total,
            'incomplete_results': incomplete}


class RhythmChecks(unittest.TestCase):
    now = datetime(2026, 12, 24, 4, 30, tzinfo=timezone.utc)

    @patch('commit_rhythm.search')
    def test_calendar_window_pagination_and_deduplication(self, search):
        first = item('a', '2025-12-24T16:00:00Z')
        search.side_effect = [
            result([first] * 100, 104),
            result([first, item('b', '2026-12-23T15:59:59Z'),
                    item('c', '2025-12-24T15:59:59Z'), item('d', '2026-12-24T04:30:01Z')], 104),
        ]
        counts = hourly_counts(self.now)
        start = datetime(2025, 12, 24, 16, tzinfo=timezone.utc)
        self.assertEqual(search.call_args.args, (start, self.now, 2))
        self.assertEqual(counts, [1] + [0] * 22 + [1])

    def test_split_ranges_and_reject_empty_results(self):
        for partial in (result([], 1001), result([], incomplete=True)):
            with patch('commit_rhythm.search', side_effect=[
                partial, result([item('a', '2026-01-03T05:00:00Z')]), result([]),
            ]) as search:
                self.assertEqual(hourly_counts(self.now)[13], 1)
                left, right = search.call_args_list[1:]
                self.assertEqual(left.args[1] + timedelta(seconds=1), right.args[0])
        with patch('commit_rhythm.search', return_value=result([])), self.assertRaises(ValueError):
            hourly_counts(self.now)

    def test_noon_first_and_midnight_centered(self):
        for dark in (False, True):
            chart = panel(list(range(24)), dark)
            bars = chart.findall(N + 'rect')
            self.assertEqual(len(bars), 24)
            self.assertTrue(bars[0][0].text.startswith('12:00'))
            self.assertEqual(float(bars[12].get('height')), 0)
            self.assertGreater(float(bars[11].get('height')), float(bars[0].get('height')))


if __name__ == '__main__':
    unittest.main()
