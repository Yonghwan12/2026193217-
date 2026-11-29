"""6단계: 체이닝 해시 테이블의 적재율별 평균 비교 노드 수.

칸 수 4093 고정, max_load=None. 적재율 0.25 ~ 4.
이론값: 성공 1 + a/2, 실패 a.
실행: PYTHONPATH=. python3 experiments/probe_experiment.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from experiments.plot import plot_svg  # noqa: E402
from src.hash_table import HashTable  # noqa: E402

M = 4093
ALPHAS = [0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 3.5, 4]
FAIL_TRIALS = 2000
SEED = 2026
HERE = os.path.dirname(os.path.abspath(__file__))


def random_url(rng, prefix):
    return "%s/%016x" % (prefix, rng.getrandbits(64))


def run():
    rng = random.Random(SEED)
    rows = []
    for alpha in ALPHAS:
        n = int(round(alpha * M))
        table = HashTable(capacity=M, max_load=None)
        keys = []
        for _ in range(n):
            k = random_url(rng, "https://example.com/page")
            keys.append(k)
            table.put(k, len(keys))
        total = 0
        for k in keys:
            table.get(k)
            total += table.last_probes
        succ = total / n
        total = 0
        for _ in range(FAIL_TRIALS):
            table.get(random_url(rng, "https://missing.example.org/q"))
            total += table.last_probes
        fail = total / FAIL_TRIALS
        a = n / M
        rows.append((a, succ, 1 + a / 2, fail, a))
    return rows


def main():
    rows = run()
    print("%6s %10s %10s %10s %10s" % ("alpha", "succ(exp)", "succ(th)", "fail(exp)", "fail(th)"))
    for r in rows:
        print("%6.2f %10.2f %10.2f %10.2f %10.2f" % r)
    with open(os.path.join(HERE, "results.csv"), "w", encoding="utf-8") as f:
        f.write("alpha,success_exp,success_theory,fail_exp,fail_theory\n")
        for r in rows:
            f.write("%.4f,%.4f,%.4f,%.4f,%.4f\n" % r)
    xs = [r[0] for r in rows]
    series = [
        {"label": "성공 (이론)", "xs": xs, "ys": [r[2] for r in rows], "color": "#1f77b4"},
        {"label": "성공 (실험)", "xs": xs, "ys": [r[1] for r in rows], "color": "#1f77b4", "marker": True},
        {"label": "실패 (이론)", "xs": xs, "ys": [r[4] for r in rows], "color": "#d62728", "dashed": True},
        {"label": "실패 (실험)", "xs": xs, "ys": [r[3] for r in rows], "color": "#d62728", "dashed": True, "marker": True},
    ]
    plot_svg(os.path.join(HERE, "probe_experiment.svg"),
             "Chaining: avg nodes compared vs load factor (M=%d)" % M,
             "load factor (n / M)", "avg nodes compared", series, xticks=[0, 1, 2, 3, 4])


if __name__ == "__main__":
    main()
