"""URL 단축기. 저장은 직접 만든 해시 테이블 두 개로 한다.

- by_url : URL -> 코드 (같은 URL을 두 번 넣으면 같은 코드)
- by_code: 코드 -> URL
코드는 URL의 해시값이 아니라 일련번호를 base62로 바꾼 것이라 겹치지 않는다.
"""

from src.base62 import encode
from src.hash_table import HashTable

MAX_URL_LENGTH = 2048


class InvalidURLError(ValueError):
    """받아들이지 않는 URL."""


def validate_url(url):
    if not isinstance(url, str):
        raise InvalidURLError("URL은 문자열이어야 한다")
    if url == "":
        raise InvalidURLError("빈 URL")
    if len(url) > MAX_URL_LENGTH:
        raise InvalidURLError("URL이 너무 길다 (최대 %d자)" % MAX_URL_LENGTH)
    for ch in url:
        if ch.isspace() or ord(ch) < 32:
            raise InvalidURLError("공백이나 제어 문자가 있다")
    if url.startswith("http://"):
        rest = url[len("http://"):]
    elif url.startswith("https://"):
        rest = url[len("https://"):]
    else:
        raise InvalidURLError("http:// 또는 https://로 시작해야 한다")
    host = ""
    for ch in rest:
        if ch in "/?#":
            break
        host += ch
    if host == "":
        raise InvalidURLError("호스트가 없다")


class Shortener:
    def __init__(self, table_factory=HashTable):
        self.by_url = table_factory()
        self.by_code = table_factory()
        self._next_id = 1

    def __len__(self):
        return len(self.by_url)

    def shorten(self, url):
        validate_url(url)
        code = self.by_url.get(url)
        if code is not None:
            return code
        code = encode(self._next_id)
        self._next_id += 1
        self.by_code.put(code, url)
        self.by_url.put(url, code)
        return code

    def expand(self, code):
        """코드에 해당하는 URL. 없으면 None."""
        if not isinstance(code, str):
            return None
        return self.by_code.get(code)
