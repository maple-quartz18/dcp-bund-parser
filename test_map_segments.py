import unittest

from map_segments import log_ranges


class LogOrderTests(unittest.TestCase):
    def test_both_orders(self):
        specs = [("large", 8, 6), ("small", 4, 3)]
        large = b"hello\0\0\0"
        small = b"hi\0\0"
        self.assertEqual(log_ranges(large + small, (0, 12), specs),
                         {"large": (0, 8), "small": (8, 12)})
        self.assertEqual(log_ranges(small + large, (0, 12), specs),
                         {"small": (0, 4), "large": (4, 12)})

    def test_ambiguous_order(self):
        self.assertEqual(log_ranges(bytes(12), (0, 12),
                                    [("large", 8, 6), ("small", 4, 3)]), {})
