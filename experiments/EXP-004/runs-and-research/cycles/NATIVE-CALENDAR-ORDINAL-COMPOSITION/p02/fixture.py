from hashlib import sha256
from pathlib import Path
import base64
import json
import lzma

PERIOD = 4800
ORIGIN = 2000 * 12
PRIOR = "cb4cb74f7785b8e5da981c1186d5e39663435103f158ec8bc669c17bcafd6214"
SCOPES = {
    "divisor": ("last-workday-late", (2001, 1, 31), 3, (2001, 2, 28)),
    "seven": ("last-workday-late", (2001, 1, 31), 7, (2001, 2, 28)),
    "seven-shifted": ("last-workday-late", (2001, 2, 28), 7, (2001, 1, 31)),
    "eleven": ("signed-days", (2001, 4, 25), 11, (2001, 5, 30)),
}
RULES = {
    "last-workday-late": ([0, 1, 2, 3, 4], [27, 28, 29, 30, 31], [-1]),
    "signed-days": ([0, 2, 4], [-1, -2, -3, -5, -6], [-1, 1]),
}
VIEWS = (
    ("pre-anchor", "seven", (2000, 11, 19), (2001, 1, 31), None),
    ("wrap-divisor", "divisor", (2400, 10, 24), (2402, 4, 19), None),
    ("wrap-seven", "seven", (2400, 10, 24), (2402, 4, 19), None),
    ("wrap-shifted", "seven-shifted", (2400, 10, 24), (2402, 4, 19), None),
    ("wrap-eleven", "eleven", (2400, 11, 2), (2403, 8, 28), None),
    ("count-before-view", "seven", (2002, 4, 1), (2005, 2, 3), 4),
    ("count-exhausted", "seven", (2003, 2, 1), (2005, 2, 3), 4),
    ("count-near-wrap", "eleven", (2400, 11, 2), (2403, 8, 28), 710),
)

def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()

def archive():
    p = Path(__file__).resolve().parent.parent / "p01/results/primary.json.xz.b64"
    raw = lzma.decompress(base64.b64decode(p.read_bytes()))
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("unverified proof")
    source = json.loads(raw)["results"]["learned-typed"]["cycle"]
    tables = {key: source[key] for key in RULES}
    for data in tables.values():
        if len(data) != PERIOD or not all(type(x) is int and 0 <= x < 2**31 for x in data):
            raise ValueError("unverified proof structure")
    return tables, len(raw), p.stat().st_size
