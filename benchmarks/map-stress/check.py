"""Check the six runners with the public contract audit and stress fixtures."""

import argparse
from collections import Counter
import json
from random import Random
import runpy
from sys import hash_info

from bench import rotation
from runners import METHODS, PUBLIC, reference, validate
from workloads import cases


def verify(case):
    expected, distinct = reference(case)
    reports = {}
    for name, run in METHODS.items():
        items = case.make()
        calls = []
        keys = 0

        def observe(x):
            calls.append(x)
            return case.fn(x)

        def project(x):
            nonlocal keys
            keys += 1
            return case.key(x)

        values, reported = run(observe, items, project if case.key else None)
        validate(name, values, reported, expected, distinct)
        # The trace must be an increasing subsequence containing each first key.
        pos = 0
        seen = set()
        for x in items:
            k = x if case.key is None else case.key(x)
            if pos < len(calls) and calls[pos] is x:
                pos += 1
            elif k not in seen:
                raise AssertionError((case.name, name, "missed first representative"))
            seen.add(k)
        if pos != len(calls) or reported != pos:
            raise AssertionError((case.name, name, "order or count mismatch"))
        reports[name] = dict(calls=reported, projections=keys)
    return reports


def controls(seed):
    for r in range(30):
        rows = rotation(Random(seed + r))
        pairs = Counter(pair for row in rows for pair in zip(row, row[1:]))
        if any(set(col) != set(METHODS) for col in zip(*rows)):
            raise AssertionError("Position imbalance")
        if len(pairs) != 30 or set(pairs.values()) != {1}:
            raise AssertionError("Predecessor imbalance")
    inputs = {c.name: c.make for c in cases(seed)}
    for a, b in [("period_257", "shuffled_257"), ("hidden", "same_shuffled")]:
        if sorted(inputs[a]()) != sorted(inputs[b]()):
            raise AssertionError("Mismatched multiset")
    for a, b, size in [("runs_plain", "runs_collide", 384),
                       ("isolated_plain", "isolated_third", 512)]:
        baseline, crowded = inputs[a]()[16:], inputs[b]()[16:]
        if len(set(map(hash, baseline))) != len(set(baseline)):
            raise AssertionError("Unexpected collision in the plain case")
        if max(Counter(map(hash, set(crowded))).values()) != size:
            raise AssertionError("Wrong number of distinct keys sharing a hash")
        if list(map(int.bit_length, baseline)) != list(map(int.bit_length, crowded)):
            raise AssertionError("The bit lengths changed")
    for n in (768, 1536, 3072):
        xs = inputs[f"third_{n}"]()
        if len(set(xs)) != n or max(Counter(map(hash, xs)).values()) != n // 3:
            raise AssertionError(f"Incorrect collision class for modulus {hash_info.modulus}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42613)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    controls(args.seed)
    audit = runpy.run_path(str(PUBLIC / "S" / "check.py"))["audit"]
    contract = {name: audit(run) for name, run in METHODS.items()}
    traces = {case.name: verify(case) for case in cases(args.seed)}
    if args.json:
        print(json.dumps(dict(seed=args.seed, contract=contract, traces=traces)))
    else:
        print(f"Passed {len(traces)} workloads and the contract audit on {len(METHODS)} methods")
        print("Observed calls and projections are available with --json")


if __name__ == "__main__":
    main()
