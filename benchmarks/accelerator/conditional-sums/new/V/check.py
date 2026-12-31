"""Validate the literal source, schema and independent monthly ledger."""

import ast
import builtins
from keyword import iskeyword
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and len(SOURCE) <= 1024 and len(SOURCE.splitlines()) == 1
    source = ast.parse(SOURCE, mode="eval").body
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="ascii"))
    fn = next(f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    assert ast.dump(fn.body[-1].value) == ast.dump(source)
    identifiers = {v.id for v in ast.walk(source) if isinstance(v, ast.Name)}
    fields = identifiers - {"sum", "range", "x"}
    assert all(k.isidentifier() and k[0].isalpha() and not iskeyword(k)
               and not hasattr(builtins, k) for k in fields)
    assert sum(isinstance(v, ast.IfExp) for v in ast.walk(source)) == 3
    return fields


def validate(seed, n, fields):
    p = generate(seed, n)
    assert type(p) is dict and set(p) == fields and p == generate(seed, n)
    assert p["n"] == n
    for key, value in p.items():
        limit = 10**15 if key == "n" else 10**30 if "_" in key else 10**6
        assert type(value) is int and abs(value) <= limit
    assert p["wear_a"] == p["growth"] > 0
    assert p["wear_b"] == 2*p["batches"] - p["growth"]
    assert p["wear_c"] < 0 and p["wear_c"] % 2 == 0
    assert (p["age_a"], p["age_b"]) == (0, 1)
    assert p["aid_a"] == 1 and p["heavy"] > p["light"] and p["full"] > p["backed"]
    return p


def dates(p):
    span = isqrt(p["aid_b"]**2 - 4*p["aid_c"])
    first = (-p["aid_b"] - span) // 2
    last = first + span
    assert first * last == p["aid_c"] and 0 < first < last
    return first, last


def ledger(p):
    first, last = dates(p)
    threshold = -p["wear_c"] // 2
    completed = total = 0
    volume = p["batches"]
    for month in range(p["n"]):
        rate = p["light"] if completed < threshold else p["heavy"]
        total += volume * rate
        total += p["full"] if month >= -p["age_c"] else p["backed"]
        if first <= month <= last:
            total -= p["credit"]
        completed += volume
        volume += p["growth"]
    return total


def main():
    fields = syntax()
    for i in range(320):
        p = validate(i-123, (i*37) % 161, fields)
        answer = direct(p)
        assert type(answer) is int and answer == ledger(p)
    # Put the wear threshold exactly at the opening of month 40.
    for n in (39, 40, 41, 42):
        p = validate(5, n, fields)
        p["wear_c"] = -2 * (40*p["batches"] + 780*p["growth"])
        assert direct(p) == ledger(p)
    for seed in range(24):
        p = validate(seed, 10**15, fields)
        first, last = dates(p)
        assert first < last < p["n"] and 0 < -p["age_c"] < p["n"]
        x = p["n"] - 1
        assert p["wear_a"]*x*x + p["wear_b"]*x + p["wear_c"] > 0
        assert p["aid_a"]*x*x + p["aid_b"]*x + p["aid_c"] > 0


if __name__ == "__main__":
    main()
