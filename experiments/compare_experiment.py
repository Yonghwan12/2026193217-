"""과제: 개별 체이닝과 선형 탐지의 탐색 비용 비교.

같은 키, 같은 칸 수(4093), 적재율 0.1 ~ 0.9. 시도 여러 번 평균.
체이닝은 비교한 노드 수, 선형 탐지는 들여다본 칸 수.
실행: PYTHONPATH=. python3 experiments/compare_experiment.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from experiments.plot import plot_svg  # noqa: E402
from src.hash_table import HashTable  # noqa: E402
from src.linear_probing import LinearProbingTable  # noqa: E402

M = 4093
ALPHAS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
TRIALS = 5
FAIL_TRIALS = 2000
HERE = os.path.dirname(os.path.abspath(__file__))


def random_url(rng, prefix):
    return "%s/%016x" % (prefix, rng.getrandbits(64))


def measure(table, keys, misses):
    for i, k in enumerate(keys):
        table.put(k, i)
    total = 0
    for k in keys:
        table.get(k)
        total += table.last_probes
    succ = total / len(keys)
    total = 0
    for k in misses:
        table.get(k)
        total += table.last_probes
    return succ, total / len(misses)


def run():
    rows = []
    for alpha in ALPHAS:
        n = int(round(alpha * M))
        acc = [0.0, 0.0, 0.0, 0.0]
        for t in range(TRIALS):
            rng = random.Random(1000 * t + n)
            keys = [random_url(rng, "https://example.com/page") for _ in range(n)]
            misses = [random_url(rng, "https://missing.example.org/q") for _ in range(FAIL_TRIALS)]
            cs, cf = measure(HashTable(capacity=M, max_load=None), keys, misses)
            ls, lf = measure(LinearProbingTable(capacity=M, max_load=None), keys, misses)
            for j, v in enumerate((cs, cf, ls, lf)):
                acc[j] += v / TRIALS
        a = n / M
        theory = (1 + a / 2, a, (1 + 1 / (1 - a)) / 2, (1 + 1 / (1 - a) ** 2) / 2)
        rows.append((a, acc, theory))
    return rows


def main():
    rows = run()
    print("%5s | %-17s | %-17s | %-17s | %-17s" % ("alpha", "chain succ e/t", "chain fail e/t", "linear succ e/t", "linear fail e/t"))
    for a, e, t in rows:
        print("%5.2f | %7.2f /%7.2f | %7.2f /%7.2f | %7.2f /%7.2f | %7.2f /%7.2f" % (
            a, e[0], t[0], e[1], t[1], e[2], t[2], e[3], t[3]))
    with open(os.path.join(HERE, "compare_results.csv"), "w", encoding="utf-8") as f:
        f.write("alpha,chain_succ_exp,chain_succ_th,chain_fail_exp,chain_fail_th,"
                "linear_succ_exp,linear_succ_th,linear_fail_exp,linear_fail_th\n")
        for a, e, t in rows:
            f.write("%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n" % (
                a, e[0], t[0], e[1], t[1], e[2], t[2], e[3], t[3]))
    xs = [r[0] for r in rows]

    def col(idx, which):
        return [r[idx][which] for r in rows]

    series = [
        {"label": "chaining succ (theory)", "xs": xs, "ys": col(2, 0), "color": "#1f77b4"},
        {"label": "chaining succ (exp)", "xs": xs, "ys": col(1, 0), "color": "#1f77b4", "marker": True},
        {"label": "chaining fail (theory)", "xs": xs, "ys": col(2, 1), "color": "#1f77b4", "dashed": True},
        {"label": "chaining fail (exp)", "xs": xs, "ys": col(1, 1), "color": "#1f77b4", "dashed": True, "marker": True},
        {"label": "linear succ (theory)", "xs": xs, "ys": col(2, 2), "color": "#d62728"},
        {"label": "linear succ (exp)", "xs": xs, "ys": col(1, 2), "color": "#d62728", "marker": True},
        {"label": "linear fail (theory)", "xs": xs, "ys": col(2, 3), "color": "#d62728", "dashed": True},
        {"label": "linear fail (exp)", "xs": xs, "ys": col(1, 3), "color": "#d62728", "dashed": True, "marker": True},
    ]
    plot_svg(os.path.join(HERE, "compare.svg"),
             "Chaining vs linear probing (M=%d, log scale)" % M,
             "load factor (n / M)", "avg cost (nodes compared / slots examined)",
             series, xticks=[0, 0.2, 0.4, 0.6, 0.8, 1.0], ylog=True)


if __name__ == "__main__":
    main()
