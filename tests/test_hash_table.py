import unittest

from src.hash_table import HashTable, horner_index, horner_trace
from src.linear_probing import LinearProbingTable, TableFullError


def keys_with_index(capacity, index, n):
    """호너 해시가 index인 키 n개를 찾는다."""
    out = []
    i = 0
    while len(out) < n:
        k = "key%d" % i
        i += 1
        if horner_index(k, capacity) == index:
            out.append(k)
    return out


class TestHorner(unittest.TestCase):
    def test_empty_key(self):
        self.assertEqual(horner_index("", 97), 0)

    def test_known_value(self):
        # ord('a') = 97, ord('b') = 98 -> (31 * 97 + 98) mod 1000 = 105
        self.assertEqual(horner_index("ab", 1000), (31 * 97 + 98) % 1000)

    def test_trace_matches_index(self):
        steps = horner_trace("https://a.com", 11)
        self.assertEqual(steps[-1][3], horner_index("https://a.com", 11))
        self.assertEqual(steps[0][2], 0)

    def test_range(self):
        for k in ["a", "abc", "https://yonsei.ac.kr"]:
            self.assertTrue(0 <= horner_index(k, 11) < 11)


class TableContract:
    """두 테이블이 모두 지켜야 하는 동작. make()만 다르다."""

    def make(self, capacity=16, max_load=None):
        raise NotImplementedError

    def test_empty(self):
        t = self.make()
        self.assertEqual(len(t), 0)
        self.assertIsNone(t.get("x"))
        self.assertEqual(t.get("x", "기본"), "기본")
        self.assertFalse(t.contains("x"))
        self.assertNotIn("x", t)

    def test_put_get(self):
        t = self.make()
        self.assertTrue(t.put("a", 1))
        self.assertEqual(t.get("a"), 1)
        self.assertIn("a", t)
        self.assertEqual(len(t), 1)

    def test_update_keeps_size(self):
        t = self.make()
        t.put("a", 1)
        self.assertFalse(t.put("a", 2))
        self.assertEqual(t.get("a"), 2)
        self.assertEqual(len(t), 1)

    def test_empty_string_key(self):
        t = self.make()
        t.put("", "빈 키")
        self.assertEqual(t.get(""), "빈 키")

    def test_collision_keys_both_found(self):
        t = self.make(capacity=7)
        a, b, c = keys_with_index(7, 3, 3)
        t.put(a, 1)
        t.put(b, 2)
        self.assertEqual(t.get(a), 1)
        self.assertEqual(t.get(b), 2)
        self.assertIsNone(t.get(c))

    def test_load_factor(self):
        t = self.make(capacity=10)
        for i in range(4):
            t.put("k%d" % i, i)
        self.assertAlmostEqual(t.load_factor, 0.4)

    def test_last_probes_is_positive_after_hit(self):
        t = self.make()
        t.put("a", 1)
        t.get("a")
        self.assertGreaterEqual(t.last_probes, 1)

    def test_grows_and_keeps_everything(self):
        t = self.make(capacity=4, max_load=0.5)
        for i in range(300):
            t.put("https://example.com/%d" % i, i)
        self.assertEqual(len(t), 300)
        self.assertGreater(t.capacity, 4)
        for i in range(300):
            self.assertEqual(t.get("https://example.com/%d" % i), i)
        self.assertIsNone(t.get("https://example.com/none"))

    def test_slot_entries_cover_all_items(self):
        t = self.make(capacity=16)
        for i in range(8):
            t.put("k%d" % i, i)
        total = 0
        for s in range(t.capacity):
            total += len(t.slot_entries(s))
        self.assertEqual(total, 8)


class TestChaining(TableContract, unittest.TestCase):
    def make(self, capacity=16, max_load=None):
        return HashTable(capacity=capacity, max_load=max_load)

    def test_load_above_one_still_works(self):
        t = self.make(capacity=4)
        for i in range(40):
            t.put("k%d" % i, i)
        self.assertAlmostEqual(t.load_factor, 10.0)
        for i in range(40):
            self.assertEqual(t.get("k%d" % i), i)

    def test_probe_counts_are_nodes_compared(self):
        t = self.make(capacity=7)
        a, b, c = keys_with_index(7, 3, 3)
        t.put(a, 1)
        t.put(b, 2)
        t.get(a)
        self.assertEqual(t.last_probes, 1)
        t.get(b)
        self.assertEqual(t.last_probes, 2)
        t.get(c)  # 없는 키: 체인 전체를 비교
        self.assertEqual(t.last_probes, 2)

    def test_failed_search_in_empty_slot_costs_zero(self):
        t = self.make(capacity=7)
        t.get(keys_with_index(7, 5, 1)[0])
        self.assertEqual(t.last_probes, 0)

    def test_chain_order_is_insertion_order(self):
        t = self.make(capacity=7)
        a, b = keys_with_index(7, 3, 2)
        t.put(a, 1)
        t.put(b, 2)
        self.assertEqual(t.slot_entries(3), [(a, 1), (b, 2)])


class TestLinearProbing(TableContract, unittest.TestCase):
    def make(self, capacity=16, max_load=None):
        return LinearProbingTable(capacity=capacity, max_load=max_load)

    def test_collision_moves_to_next_slot(self):
        t = self.make(capacity=7)
        a, b = keys_with_index(7, 3, 2)
        t.put(a, 1)
        t.put(b, 2)
        self.assertEqual(t.probe_path(b), [3, 4])
        self.assertEqual(t.slot_entries(4), [(b, 2)])

    def test_wraps_from_last_slot_to_zero(self):
        t = self.make(capacity=5)
        a, b = keys_with_index(5, 4, 2)
        t.put(a, 1)
        t.put(b, 2)
        self.assertEqual(t.probe_path(b), [4, 0])
        self.assertEqual(t.slot_entries(0), [(b, 2)])
        self.assertEqual(t.get(b), 2)

    def test_probe_counts_are_slots_examined(self):
        t = self.make(capacity=7)
        a, b, c = keys_with_index(7, 3, 3)
        t.put(a, 1)
        t.put(b, 2)
        t.get(a)
        self.assertEqual(t.last_probes, 1)
        t.get(b)
        self.assertEqual(t.last_probes, 2)
        t.get(c)  # 없는 키: 빈 칸을 만날 때까지 (3, 4, 5번 칸)
        self.assertEqual(t.last_probes, 3)

    def test_failed_search_in_empty_slot_costs_one(self):
        t = self.make(capacity=7)
        t.get(keys_with_index(7, 5, 1)[0])
        self.assertEqual(t.last_probes, 1)

    def test_full_table_rejects_new_key(self):
        t = self.make(capacity=3)
        for k in ["a", "b", "c"]:
            t.put(k, k)
        self.assertEqual(len(t), 3)
        with self.assertRaises(TableFullError):
            t.put("d", "d")
        self.assertEqual(len(t), 3)

    def test_full_table_lookup_terminates(self):
        t = self.make(capacity=3)
        for k in ["a", "b", "c"]:
            t.put(k, k)
        self.assertIsNone(t.get("zzz"))
        self.assertEqual(t.last_probes, 3)
        self.assertEqual(t.get("c"), "c")

    def test_full_table_allows_updating_existing_key(self):
        t = self.make(capacity=3)
        for k in ["a", "b", "c"]:
            t.put(k, 1)
        t.put("b", 99)
        self.assertEqual(t.get("b"), 99)
        self.assertEqual(len(t), 3)

    def test_bad_max_load(self):
        for bad in [0, 1, 1.5, -0.1]:
            with self.assertRaises(ValueError):
                LinearProbingTable(max_load=bad)


if __name__ == "__main__":
    unittest.main()
