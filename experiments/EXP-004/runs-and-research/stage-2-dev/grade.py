"""Public dev evaluator. Accepts a frozen output record, no feedback to policy."""
import json
import sys

def truth(parts, x):
    a, b = 1, 0
    for scale, offset in parts:
        a, b = a * scale, b * scale + offset
    return (a*x+b) % 101

if __name__ == "__main__":
    for line in sys.stdin:
        row = json.loads(line)
        print(json.dumps([[
            "reject" if y is None else ("pass" if y == truth(parts, x) else "error")
            for x, y in zip(row["inputs"], ys, strict=True)
        ] for parts, ys in zip(row["reference"], row["answers"], strict=True)]))
