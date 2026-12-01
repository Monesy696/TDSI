from datetime import date, datetime
from math import lcm
from calendar import monthrange
from dateutil.rrule import rrule, MONTHLY
from fixture import archive, PERIOD, ORIGIN, PRIOR, SCOPES, RULES, VIEWS, wire

def index(d):
    return d.year * 12 + d.month - 1

def month(i):
    return divmod(i, 12)[0], i % 12 + 1

def native(key, a, interval, h, count=None):
    w, d, p = RULES[key]
    return rrule(MONTHLY, dtstart=datetime.combine(a, datetime.min.time()),
                 until=datetime.combine(h, datetime.min.time()), count=count,
                 interval=interval, byweekday=w, bymonthday=d, bysetpos=p)

def dates(i, mask):
    y, m = month(i)
    while mask:
        b = mask & -mask
        yield date(y, m, b.bit_length())
        mask ^= b

def run():
    tables, raw_size, archive_size = archive()
    rows, views, ledger = {}, {}, {}
    for name, (key, start, interval, badstart) in SCOPES.items():
        a, stale = date(*start), date(*badstart)
        left = index(a) - 2
        period = lcm(interval, PERIOD)
        right = max(index(a) + period + 2, max(index(date(*hi)) + 1 for _, n, _, hi, _ in VIEWS if n == name))
        y, m = month(right - 1)
        masks = {s: [0] * (right - left) for s in ("ordinary-native", "reuse-inner",
                                                   "wrapped-phase", "stale-anchor")}
        native_count = 0
        for d in native(key, a, interval, date(y, m, monthrange(y, m)[1])):
            masks["ordinary-native"][index(d) - left] |= 1 << (d.day - 1)
            native_count += 1
        scans = {s: 0 for s in masks if s != "ordinary-native"}
        for t in range(left, right):
            for s in scans:
                anchor = stale if s == "stale-anchor" else a
                relative = t - index(anchor)
                if relative < 0:
                    continue
                phase = relative % PERIOD if s == "wrapped-phase" else relative
                if phase % interval:
                    continue
                scans[s] += 1
                selected = tables[key][(t - ORIGIN) % PERIOD]
                if relative == 0:
                    selected &= ~((1 << (anchor.day - 1)) - 1)
                masks[s][t - left] = selected
        ledger[name] = dict(full_months=right-left, native_yields=native_count,
                            table_reads=scans, native_full_calls=1)
        rows[name] = dict(left=left, right=right, period=period, masks=masks)
    for label, name, l, h, cap in VIEWS:
        key, start, interval, _ = SCOPES[name]
        lo, hi = date(*l), date(*h)
        row = rows[name]
        resp = {"ordinary-native": [d.date().isoformat() for d in
                                    native(key, date(*start), interval, hi, cap) if lo <= d.date()]}
        work = {}
        for s, masks in row["masks"].items():
            if s == "ordinary-native":
                continue
            n, bucket_visits, out = 0, 0, []
            for i in range(row["left"], index(hi)+1):
                if cap is not None and n >= cap:
                    break
                bucket_visits += 1
                for d in dates(i, masks[i-row["left"]]):
                    if (cap is not None and n >= cap) or d > hi:
                        break
                    n += 1
                    if d >= lo:
                        out.append(d.isoformat())
            resp[s], work[s] = out, dict(enumerated_dates=n, visited_buckets=bucket_visits)
        views[label] = dict(responses=resp, scope=name, candidate_work=work, native_view_calls=1)
    return dict(rows=rows, views=views, ledger=ledger, carried=dict(prior_sha=PRIOR,
        decompressed_prior_bytes=raw_size, archive_file_base64_bytes=archive_size,
        table_canonical_json_bytes=len(wire(tables)), native_learning_observations=0,
        historical_paid_learning_observations=3))

if __name__ == "__main__":
    print(wire(run()).decode())
