"""Exact rational bounds for printed decimals. Output is private working data."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import re


def cell(text):
    if not isinstance(text, str) or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", text):
        raise ValueError("use quoted plain decimals preserving trailing zeros")
    value = Decimal(text)
    unit = Fraction(10) ** value.as_tuple().exponent
    return Fraction(value), unit / 2


def interval(value, radius):
    return value - radius, value + radius


def sides(bounds):
    return [str(x) for x in bounds]


def gap(a, b):
    return max(0, a[0] - b[1], b[0] - a[1])


def mean_check(row):
    cells = [cell(s) for s in row["cells"]]
    weights = [Fraction(v) for v in row.get("weights", ["1"] * len(cells))]
    if not cells or len(cells) != len(weights) or min(weights) <= 0:
        raise ValueError("need one positive exact weight per cell")
    def weighted(index):
        return sum(w * c[index] for w, c in zip(weights, cells)) / sum(weights)
    bounds = interval(weighted(0), weighted(1))
    printed = interval(*cell(row["mean"]))
    return dict(implied=sides(bounds), printed=sides(printed), gap=str(gap(bounds, printed)))


def paired(row):
    a, b = row["source"], row["observed"]
    if not a or len(a) != len(b) or len(row["keys"]) != len(a) or len(set(row["keys"])) != len(a):
        raise ValueError("align unique keys before comparison")
    if row["direction"] not in ("max", "min"):
        raise ValueError("metric direction")
    sign = 1 if row["direction"] == "max" else -1
    scale = Fraction(row.get("source_factor", "1"))
    if scale <= 0:
        raise ValueError("source_factor must be positive")
    ours = row.get("ours")
    if ours is not None and len(ours) != len(a):
        raise ValueError("incomplete competitor")
    result = []
    bands = []
    for i, (left, right) in enumerate(zip(a, b)):
        v, r = cell(left)
        x, ex = scale * v, scale * r
        y, ey = cell(right)
        band = interval(y - x, ex + ey)
        bands.append(band)
        item = dict(key=row["keys"][i], delta=str(y-x), possible=sides(band),
                    separated=gap(interval(x, ex), interval(y, ey)) > 0)
        if ours is not None:
            z, ez = cell(ours[i])
            item["strict_flip"] = sign * (x - z) > ex + ez and sign * (z - y) > ey + ez
        result.append(item)
    lo = max(b[0] for b in bands)
    hi = min(b[1] for b in bands)
    return dict(cells=result, compatible_offset=sides((lo, hi)) if lo <= hi else None)


def check(payload):
    return {"internal_only": True, "results": [
        {"id": row["id"], **{"mean": mean_check, "pair": paired}[row["op"]](row)}
        for row in payload]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = check(json.loads(args.input.read_text(encoding="utf-8")))
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
