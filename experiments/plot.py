"""외부 라이브러리 없이 SVG 꺾은선 그래프를 쓴다."""

import math

COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b"]


def _nice_step(raw):
    exp = math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if m * 10 ** exp >= raw:
            return m * 10 ** exp
    return 10 ** (exp + 1)


def plot_svg(path, title, xlabel, ylabel, series, xticks, ylog=False):
    """series: {label, xs, ys, color, dashed, marker} 목록."""
    w, h = 760, 460
    ml, mr, mt, mb = 70, 230, 45, 60
    pw, ph = w - ml - mr, h - mt - mb
    xmin, xmax = min(xticks), max(xticks)
    ys = [y for s in series for y in s["ys"] if y > 0 or not ylog]
    if ylog:
        lo = math.floor(math.log10(min(ys)))
        hi = math.ceil(math.log10(max(ys)))
        yticks = [10 ** e for e in range(lo, hi + 1)]
        ymin, ymax = yticks[0], yticks[-1]

        def ty(v):
            return mt + ph * (1 - (math.log10(max(v, ymin)) - lo) / (hi - lo))
    else:
        step = _nice_step(max(ys) / 5)
        ymax = math.ceil(max(ys) / step) * step
        yticks = [i * step for i in range(int(round(ymax / step)) + 1)]

        def ty(v):
            return mt + ph * (1 - v / ymax)

    def tx(v):
        return ml + pw * (v - xmin) / (xmax - xmin)

    o = []
    o.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="sans-serif" font-size="12">' % (w, h, w, h))
    o.append('<rect width="100%" height="100%" fill="white"/>')
    o.append('<text x="%d" y="26" font-size="15" font-weight="bold">%s</text>' % (ml, title))
    for v in yticks:
        y = ty(v)
        o.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#ddd"/>' % (ml, y, ml + pw, y))
        o.append('<text x="%d" y="%.1f" text-anchor="end">%g</text>' % (ml - 6, y + 4, v))
    for v in xticks:
        x = tx(v)
        o.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#eee"/>' % (x, mt, x, mt + ph))
        o.append('<text x="%.1f" y="%d" text-anchor="middle">%g</text>' % (x, mt + ph + 18, v))
    o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="black"/>' % (ml, mt + ph, ml + pw, mt + ph))
    o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="black"/>' % (ml, mt, ml, mt + ph))
    o.append('<text x="%d" y="%d" text-anchor="middle">%s</text>' % (ml + pw // 2, h - 14, xlabel))
    o.append('<text transform="translate(18 %d) rotate(-90)" text-anchor="middle">%s</text>' % (mt + ph // 2, ylabel))
    ly = mt + 6
    for n, s in enumerate(series):
        color = s.get("color") or COLORS[n % len(COLORS)]
        dash = ' stroke-dasharray="6 4"' if s.get("dashed") else ""
        pts = " ".join("%.1f,%.1f" % (tx(x), ty(y)) for x, y in zip(s["xs"], s["ys"]))
        o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2"%s/>' % (pts, color, dash))
        if s.get("marker"):
            for x, y in zip(s["xs"], s["ys"]):
                o.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s"/>' % (tx(x), ty(y), color))
        lx = ml + pw + 14
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2"%s/>' % (lx, ly, lx + 26, ly, color, dash))
        if s.get("marker"):
            o.append('<circle cx="%d" cy="%d" r="3.5" fill="%s"/>' % (lx + 13, ly, color))
        o.append('<text x="%d" y="%d">%s</text>' % (lx + 32, ly + 4, s["label"]))
        ly += 20
    o.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(o))
