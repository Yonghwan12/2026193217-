"""단축 URL 웹 서비스. 표준 모듈 http.server만 쓴다.

  /                  URL 입력 폼, 줄이기 결과
  POST /shorten      폼 제출
  /<코드>            원래 주소로 이동
  /table?kind=...    해시 테이블 보기 (chaining 또는 linear)

두 테이블(체이닝, 선형 탐지)에 같은 URL을 똑같이 넣어 두고,
--table 로 고른 쪽이 짧은 링크를 풀어 준다.
"""

import html
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote_plus

from src.hash_table import HashTable, horner_trace
from src.linear_probing import LinearProbingTable
from src.shortener import InvalidURLError, Shortener

PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>URL 단축기</title>
<style>
body{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;line-height:1.5}
nav a{margin-right:1rem}
input[type=text]{width:100%;padding:.6rem;font-size:1rem;box-sizing:border-box}
button{padding:.6rem 1.2rem;font-size:1rem;margin-top:.5rem}
.err{color:#b00020}
.slot{margin:.4rem 0;padding:.3rem .5rem;border-left:4px solid #999}
.node{display:inline-block;vertical-align:top;border:1px solid #888;border-radius:6px;padding:.2rem .5rem;margin:0 .2rem;max-width:100%;overflow-wrap:anywhere}
.null{color:#888}
table.t{border-collapse:collapse;font-size:.85rem}
table.t td,table.t th{border:1px solid #bbb;padding:.1rem .4rem}
.muted{color:#666}
</style></head><body>
<nav><a href="/">단축기</a><a href="/table?kind=chaining">체이닝 테이블</a><a href="/table?kind=linear">선형 탐지 테이블</a></nav>
@@BODY@@
</body></html>"""


class State:
    chaining = Shortener(HashTable)
    linear = Shortener(LinearProbingTable)
    active = "chaining"

    @classmethod
    def pick(cls, kind):
        return cls.linear if kind == "linear" else cls.chaining


def esc(s):
    return html.escape(str(s), quote=True)


def trace_html(key, capacity, path, kind):
    rows = []
    for ch, code, before, after in horner_trace(key, capacity):
        rows.append(
            "<tr><td>%s</td><td>%d</td><td>(%d &times; 31 + %d) mod %d</td><td>%d</td></tr>"
            % (esc(ch), code, before, code, capacity, after)
        )
    final = horner_trace(key, capacity)[-1][3] if key else 0
    out = "<p class='muted'>호너 해시, M = %d. 마지막 값 %d이 시작 칸입니다.</p>" % (capacity, final)
    if kind == "linear":
        out += "<p class='muted'>들여다본 칸: %s</p>" % " &rarr; ".join(str(i) for i in path)
    out += "<table class='t'><tr><th>글자</th><th>코드</th><th>계산</th><th>h</th></tr>%s</table>" % "".join(rows)
    return out


def node_html(key, code, link, capacity, path, kind):
    return (
        "<details class='node'><summary>%s &rArr; <b>%s</b></summary>"
        "<div>짧은 링크: <a href='%s'>%s</a></div>%s</details>"
        % (esc(key), esc(code), esc(link), esc(link), trace_html(key, capacity, path, kind))
    )


def table_body(kind, base):
    shortener = State.pick(kind)
    table = shortener.by_url
    cap = table.capacity
    head = "<h2>URL &rarr; 코드 테이블 (%s)</h2>" % ("선형 탐지" if kind == "linear" else "개별 체이닝")
    head += "<p class='muted'>칸 수 %d, 저장된 URL %d개, 적재율 %.3f</p>" % (cap, len(table), table.load_factor)
    parts = []
    for i in range(cap):
        entries = table.slot_entries(i)
        if kind == "chaining":
            if entries:
                nodes = " &rarr; ".join(
                    node_html(k, v, base + "/" + v, cap, table.probe_path(k), kind) for k, v in entries
                )
                parts.append(
                    "<div class='slot'><b>[%d]</b> 길이 %d: %s &rarr; <span class='null'>NULL</span></div>"
                    % (i, len(entries), nodes)
                )
            else:
                parts.append("<div class='slot'><b>[%d]</b> <span class='null'>NULL</span></div>" % i)
        else:
            if entries:
                k, v = entries[0]
                parts.append(
                    "<div class='slot'><b>[%d]</b> %s</div>"
                    % (i, node_html(k, v, base + "/" + v, cap, table.probe_path(k), kind))
                )
            else:
                parts.append("<div class='slot'><b>[%d]</b> <span class='null'>(빈 칸)</span></div>" % i)
    return head + "".join(parts)


def home_body(result=None, error=None, base=""):
    body = "<h1>URL 단축기</h1>"
    body += (
        "<form method='post' action='/shorten'>"
        "<input type='text' name='url' placeholder='https://...' autofocus>"
        "<button type='submit'>줄이기</button></form>"
    )
    if error:
        body += "<p class='err'>%s</p>" % esc(error)
    if result:
        link = base + "/" + result[0]
        body += "<h2>짧은 링크</h2><p><a href='%s'>%s</a></p><p class='muted'>원래 주소: %s</p>" % (
            esc(link), esc(link), esc(result[1]))
    return body


class Handler(BaseHTTPRequestHandler):
    def base(self):
        proto = (self.headers.get("X-Forwarded-Proto") or "http").split(",")[0].strip()
        host = (self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or "localhost:8000")
        host = host.split(",")[0].strip()
        return "%s://%s" % (proto, host)

    def send_html(self, body, status=200):
        data = PAGE.replace("@@BODY@@", body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/":
            self.send_html(home_body())
        elif path == "/table":
            kind = "chaining"
            for pair in query.split("&"):
                k, _, v = pair.partition("=")
                if k == "kind" and v == "linear":
                    kind = "linear"
            self.send_html(table_body(kind, self.base()))
        else:
            code = path[1:]
            url = State.pick(State.active).expand(code) if code != "" else None
            if url is None:
                self.send_html("<h1>404</h1><p>없는 짧은 링크입니다.</p>", 404)
            else:
                self.send_response(302)
                self.send_header("Location", url)
                self.send_header("Content-Length", "0")
                self.end_headers()

    def do_POST(self):
        if self.path != "/shorten":
            self.send_html("<h1>404</h1>", 404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(length, 10000)).decode("utf-8", "replace")
        url = ""
        for pair in raw.split("&"):
            k, _, v = pair.partition("=")
            if unquote_plus(k) == "url":
                url = unquote_plus(v).strip()
        try:
            code = State.chaining.shorten(url)
            State.linear.shorten(url)
        except InvalidURLError as e:
            self.send_html(home_body(error="올바른 주소가 아닙니다: %s" % e), 400)
            return
        self.send_html(home_body(result=(code, url), base=self.base()))


def main():
    port = 8000
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--table" and i + 1 < len(args) and args[i + 1] in ("chaining", "linear"):
            State.active = args[i + 1]
        if a == "--port" and i + 1 < len(args):
            port = int(args[i + 1])
    server = HTTPServer(("0.0.0.0", port), Handler)
    print("http://localhost:%d (짧은 링크 해석: %s)" % (port, State.active))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
