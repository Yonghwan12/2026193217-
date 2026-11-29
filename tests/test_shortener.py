import unittest

from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable
from src.shortener import MAX_URL_LENGTH, InvalidURLError, Shortener


class ShortenerContract:
    factory = None

    def make(self):
        return Shortener(self.factory)

    def test_same_url_same_code(self):
        s = self.make()
        self.assertEqual(s.shorten("https://www.yonsei.ac.kr"), s.shorten("https://www.yonsei.ac.kr"))
        self.assertEqual(len(s), 1)

    def test_different_urls_different_codes(self):
        s = self.make()
        self.assertNotEqual(s.shorten("https://a.com"), s.shorten("https://b.com"))

    def test_expand_round_trip(self):
        s = self.make()
        code = s.shorten("https://github.com")
        self.assertEqual(s.expand(code), "https://github.com")

    def test_unknown_code(self):
        s = self.make()
        self.assertIsNone(s.expand("nope"))
        self.assertIsNone(s.expand(""))
        self.assertIsNone(s.expand(None))

    def test_codes_are_sequential_base62(self):
        s = self.make()
        self.assertEqual(s.shorten("https://a.com"), "1")
        self.assertEqual(s.shorten("https://b.com"), "2")

    def test_url_is_case_sensitive(self):
        s = self.make()
        self.assertNotEqual(s.shorten("https://a.com/X"), s.shorten("https://a.com/x"))

    def test_http_and_https_accepted(self):
        s = self.make()
        s.shorten("http://a.com")
        s.shorten("https://a.com/path?q=1#frag")

    def test_invalid_urls(self):
        s = self.make()
        bad = [
            "", "ftp://files.example.com", "a.com", "https://", "http:///path",
            "https://a.com/with space", " https://a.com", "https://a.com\n",
            "javascript:alert(1)", None, 123,
        ]
        for url in bad:
            with self.assertRaises(InvalidURLError, msg=repr(url)):
                s.shorten(url)
        self.assertEqual(len(s), 0)

    def test_length_limit(self):
        s = self.make()
        ok = "https://a.com/" + "x" * (MAX_URL_LENGTH - len("https://a.com/"))
        self.assertEqual(len(ok), MAX_URL_LENGTH)
        s.shorten(ok)
        with self.assertRaises(InvalidURLError):
            s.shorten(ok + "x")

    def test_many_urls(self):
        s = self.make()
        codes = []
        for i in range(1000):
            codes.append(s.shorten("https://example.com/page/%d" % i))
        self.assertEqual(len(s), 1000)
        for i in range(1000):
            self.assertEqual(s.expand(codes[i]), "https://example.com/page/%d" % i)
        for i in range(1, 1000):
            self.assertNotEqual(codes[i], codes[i - 1])


class TestShortenerChaining(ShortenerContract, unittest.TestCase):
    factory = HashTable


class TestShortenerLinear(ShortenerContract, unittest.TestCase):
    factory = LinearProbingTable


if __name__ == "__main__":
    unittest.main()
