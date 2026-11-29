import unittest

from src.base62 import ALPHABET, decode, encode


class TestBase62(unittest.TestCase):
    def test_zero_is_zero_char(self):
        self.assertEqual(encode(0), "0")

    def test_alphabet_order(self):
        self.assertEqual(ALPHABET[:10], "0123456789")
        self.assertEqual(encode(10), "a")
        self.assertEqual(encode(35), "z")
        self.assertEqual(encode(36), "A")
        self.assertEqual(encode(61), "Z")

    def test_carry(self):
        self.assertEqual(encode(62), "10")
        self.assertEqual(encode(3843), "ZZ")
        self.assertEqual(encode(3844), "100")

    def test_round_trip(self):
        for n in [0, 1, 61, 62, 3843, 3844, 100_000_000, 10**18]:
            self.assertEqual(decode(encode(n)), n)

    def test_round_trip_range(self):
        for n in range(5000):
            self.assertEqual(decode(encode(n)), n)

    def test_distinct(self):
        codes = [encode(n) for n in range(5000)]
        self.assertEqual(len(codes), len(sorted(codes)))
        for i in range(1, len(codes)):
            self.assertNotEqual(codes[i], codes[i - 1])

    def test_encode_rejects_bad_input(self):
        for bad in [-1, 1.5, "1", None, True]:
            with self.assertRaises(ValueError):
                encode(bad)

    def test_decode_rejects_bad_input(self):
        for bad in ["", "a-b", "가", " ", None, 5]:
            with self.assertRaises(ValueError):
                decode(bad)


if __name__ == "__main__":
    unittest.main()
