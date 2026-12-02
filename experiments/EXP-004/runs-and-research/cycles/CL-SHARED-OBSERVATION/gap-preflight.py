"""Source-only integrity and deterministic subject split. Does not generate labels."""
import base64
import collections
import csv
import decimal
import gzip
import hashlib
import io
import json
from pathlib import Path
from itertools import combinations

HERE = Path(__file__).resolve().parent
STEPS = list(range(1952, 2008, 5))
FIELDS = ["country", "continent", "year", "lifeExp", "pop", "gdpPercap"]
SHA = "f74275b4a2f4a7c8e3a09a752f9d6e43d1759d78d5cbfdebaaa3e1a6efc68f78"

def source():
    files = sorted((HERE/"gap-data").glob("gapminder.tsv.gz.b64.part*"))
    raw = gzip.decompress(base64.b64decode(b"".join(p.read_bytes() for p in files)))
    assert hashlib.sha256(raw).hexdigest() == SHA
    reader = csv.DictReader(io.StringIO(raw.decode()),delimiter="\t")
    assert reader.fieldnames == FIELDS
    return list(reader)

def partition(rows):
    ids = {r["country"] for r in rows}
    def choose(s):
        b = hashlib.sha256(("M02-20261130-GAP-v1:"+s).encode()).digest()
        return int.from_bytes(b[:4],"big") % 3
    return [[c for c in sorted(ids) if choose(c)==part] for part in range(3)]

def main():
    rows = source()
    pairs = {(r["country"], int(r["year"])) for r in rows}
    parts = partition(rows)
    assert len(rows) == len(pairs) == 1704 and sum(map(len,parts)) == 142
    assert pairs == {(c,y) for part in parts for c in part for y in STEPS}
    assigned = collections.defaultdict(set)
    for r in rows:
        assigned[r["country"]].add(r["continent"])
        assert all(decimal.Decimal(r[f])>0 for f in FIELDS[3:])
    assert all(len(c)==1 for c in assigned.values())
    summary = {"source_sha256":SHA,"rows":len(rows),"years":STEPS,
               "split_names":["cold-schema-witness","paid-development","embargoed-terminal"],
               "subjects_per_split":list(map(len,parts)),
               "pair_counts_before_sampling":[len(list(combinations(p,2))) for p in parts],
               "subject_manifest_sha256":hashlib.sha256(json.dumps(parts,separators=(",",":")).encode()).hexdigest(),
               "development_label_generation_calls":0,"terminal_oracle_calls":0,"learning_runs":0}
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    main()
