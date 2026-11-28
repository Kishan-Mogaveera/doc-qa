"""Evaluation: accuracy, precision, recall, F1, rejection rate, latency, per-rule breakdown."""
import time, collections
from reasoner import ask

def run_eval(kb, tests):
    rows = []
    for t in tests:
        t0 = time.perf_counter(); r = ask(kb, t['q']); ms = (time.perf_counter() - t0) * 1000
        unans = [e.lower() for e in t['expected']] == ["don't know"]
        ok = all(e.lower() in r['answer'].lower() for e in t['expected'])
        rows.append(dict(q=t['q'], expected=t['expected'], answer=r['answer'], rule=r['rule'],
                         correct=ok, unanswerable=unans, ms=round(ms, 3)))
    n = len(rows); ans = [x for x in rows if x['unanswerable'] is False]
    answered = [x for x in rows if not x['answer'].startswith("I don't know")]
    tp = sum(x['correct'] for x in ans)
    p = tp / len(answered) if answered else 0; r_ = tp / len(ans) if ans else 0
    un = [x for x in rows if x['unanswerable']]
    by = collections.defaultdict(lambda: [0, 0])
    for x in rows: by[x['rule']][0] += x['correct']; by[x['rule']][1] += 1
    return dict(total=n, accuracy=round(sum(x['correct'] for x in rows) / n, 3) if n else 0,
                precision=round(p, 3), recall=round(r_, 3), f1=round(2 * p * r_ / (p + r_), 3) if p + r_ else 0,
                rejection_accuracy=round(sum(x['correct'] for x in un) / len(un), 3) if un else None,
                avg_ms=round(sum(x['ms'] for x in rows) / n, 3) if n else 0,
                per_rule={k: f"{v[0]}/{v[1]}" for k, v in by.items()}, rows=rows)
