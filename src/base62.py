"""base62 인코딩. 글자 순서는 0-9, a-z, A-Z."""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = 62


def encode(n):
    """0 이상의 정수를 base62 문자열로. encode(0)은 "0"."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("encode는 0 이상의 정수만 받는다")
    if n == 0:
        return ALPHABET[0]
    digits = []
    while n > 0:
        n, r = divmod(n, BASE)
        digits.append(ALPHABET[r])
    digits.reverse()
    return "".join(digits)


def decode(s):
    """base62 문자열을 정수로. encode의 역변환."""
    if not isinstance(s, str) or s == "":
        raise ValueError("decode는 비어 있지 않은 문자열만 받는다")
    n = 0
    for ch in s:
        d = ALPHABET.find(ch)
        if d < 0:
            raise ValueError("base62에 없는 글자: %r" % ch)
        n = n * BASE + d
    return n
