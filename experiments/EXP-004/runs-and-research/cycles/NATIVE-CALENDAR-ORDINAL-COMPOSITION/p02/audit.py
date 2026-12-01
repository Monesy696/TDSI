from calendar import Calendar
from datetime import date
from math import gcd
import json
import sys
from fixture import SCOPES, RULES, VIEWS, PERIOD, wire

def bucket(absolute, key):
    y, m0 = divmod(absolute, 12)
    cells = list(Calendar().itermonthdays2(y, m0 + 1))
    length = max(d for d, _ in cells)
    w, signed, positions = RULES[key]
    translated = [i if i > 0 else length + i + 1 for i in signed]
    values = [day for day, weekday in cells if day and day in translated and weekday in w]
    chosen = set()
    for i in positions:
        pos = i - 1 if i > 0 else len(values) + i
        if 0 <= pos < len(values):
            chosen.add(values[pos])
    return [date(y, m0 + 1, d) for d in sorted(chosen)]

def check(raw):
    truth, score = {}, {"months": {}, "views": {}, "earned": {}}
    for name, (key, anchor, interval, _) in SCOPES.items():
        y, m, _ = anchor
        a = y * 12 + m - 1
        joint = PERIOD * interval // gcd(PERIOD, interval)
        rec = raw["rows"][name]
        upper = max([a+joint+2] + [12*h[0]+h[1] for _, n, _, h, _ in VIEWS if n == name])
        assert (rec["left"], rec["right"], rec["period"]) == (a-2, upper, joint)
        exact = [0] * (upper - (a-2))
        assert date(*anchor) in bucket(a, key)
        truth[name] = []
        for i in range(a, upper, interval):
            for d in bucket(i, key):
                if d >= date(*anchor):
                    truth[name].append(d)
                    exact[i-(a-2)] += 2**(d.day-1)
        score["months"][name] = {}
        for arm, delivered in rec["masks"].items():
            assert len(delivered) == len(exact)
            wrong = [i + rec["left"] for i, (x, z) in enumerate(zip(delivered, exact)) if x != z]
            score["months"][name][arm] = dict(exact=len(exact)-len(wrong), wrong=len(wrong),
                                              first_wrong_absolute_month=wrong[0] if wrong else None)
        for arm in ("ordinary-native", "reuse-inner"):
            assert score["months"][name][arm]["wrong"] == 0
        assert bool(score["months"][name]["wrapped-phase"]["wrong"]) == bool(PERIOD % interval)
        assert score["months"][name]["stale-anchor"]["wrong"] > 0
    for label, name, l, h, cap in VIEWS:
        expected = [d.isoformat() for d in truth[name][:cap] if date(*l) <= d <= date(*h)]
        score["views"][label] = dict(expected=expected, equal={
            s: result == expected for s, result in raw["views"][label]["responses"].items()
        })
        assert score["views"][label]["equal"]["ordinary-native"]
        assert score["views"][label]["equal"]["reuse-inner"]
    for arm in ("ordinary-native", "reuse-inner", "wrapped-phase", "stale-anchor"):
        groups = score["months"]
        retained = int(groups["divisor"][arm]["wrong"] == 0 and score["views"]["wrap-divisor"]["equal"][arm])
        dependent_views = [label for label, name, *_ in VIEWS if name != "divisor"]
        new = sum(groups[name][arm]["wrong"] == 0 and all(score["views"][label]["equal"][arm]
            for label, n, *_ in VIEWS if n == name) for name in SCOPES if name != "divisor")
        score["earned"][arm] = dict(retained_divisor_control=retained, new_nondivisor_scope_passes=new,
            new_scope_total=3, view_contracts_passed=sum(score["views"][label]["equal"][arm]
            for label in dependent_views))
    return score

if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as source:
        print(wire(check(json.load(source))).decode())
