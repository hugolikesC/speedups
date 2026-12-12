"""Measure paired fixed loops and the two unchanged automatic filters."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent))
import study
from review import audit

require = study.require
VERSIONS = ("3.10", "3.13", "3.15")
SEEDS = (431203, 913439)
ORDERS = tuple(study.FIXED)
METHODS = [style + order for style in "CN" for order in ORDERS] + ["A", "B"]
GROUPS = {
    "H/cases.py": ("h-rail", "h-rooms", "h-vans"),
    "O/cases.py": ("o-rover", "o-parcels", "o-spindle"),
    "source.py": ("s-signatures", "s-timings", "s-wordy"),
}
CASES = tuple(name for group in GROUPS.values() for name in group)
SPLITS = {"final": CASES[:6], "source": CASES[6:]}
PINS = {
    "implementations.json": "7d2c44c541d15e5ca28a1bc05d851ef891bc794dff790a60eb49ecd9cd805b92",
    "selected.json": "675d60fc44bf112209873b3b8a4e8f15c4e5193c0102bc97296194034e0b6af7",
    "review/audit.py": "92cc02dee09b676f73c62602b1079253e819c888334ca7b918ba15cbec3abecc",
}


def sources():
    impl = study.read("implementations.json")
    p = study.PLAN
    pins = {**PINS, **{k: impl[k] for k in ("study.py", "plan.json", "A/order.py", "B/order.py")},
            **{k: p["sources"][k] for k in ("contract.py", "controls.py", "source.py", "QA/extra.py")},
            **{k + "/cases.py": p["workloads"][k] for k in "HO"}}
    for path, expected in pins.items():
        require(study.digest(path) == expected, "changed source " + path)
    require(study.read("selected.json")["choice"] == "A", "primary changed")
    pins["matched/followup.py"] = sha256(Path(__file__).read_bytes()).hexdigest()
    return pins


def nested(i, j, k):
    # The innermost filter calls the first predicate. Bind all three inside timing.
    def apply(predicates, rows):
        first, second, third = predicates[i], predicates[j], predicates[k]
        return list(filter(third, filter(second, filter(first, rows))))
    return apply


def methods():
    result = {"C" + order: fn for order, fn in study.FIXED.items()}
    for order in ORDERS:
        result["N" + order] = nested(*(int(c) - 1 for c in order))
    for k in ("A", "B"):
        result[k] = study.module(k + "/order.py").run
    return result


def screen(roster):
    return {k: {"positions": study.screen(fn), "aliases": study.challenge(fn)}
            for k, fn in roster.items()}


def check_screen(records):
    require(set(records) == set(METHODS), "screen roster")
    for k, r in records.items():
        a = r["aliases"]
        require(r["positions"] == {"batches": 134, "positions": 53794}, "position screen")
        require([a["batches_per_view"], a["positions_per_view"], a["accepted_per_view"],
                 a["repeated_callable_batches"]] == [311, 38166, 14097, 21], "alias screen")
        for t in (a["alias_calls"], a["slot_calls"]):
            require(type(t) is int and 66360 <= t <= 114498, "alias calls")
            require(k in ("A", "B") or t == 81730, "fixed screen calls")


def fingerprint(rows):
    h = sha256()
    for row in rows:
        h.update(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                            allow_nan=False).encode("utf-8") + b"\n")
    return h.hexdigest()


def truth(predicates, rows):
    masks = bytearray()
    for row in rows:
        mask = 0
        for j, test in enumerate(predicates):
            value = test(row)
            require(type(value) is bool, "non-Boolean predicate")
            mask |= value << j
        masks.append(mask)
    return masks


def measure(case, roster, rng):
    _, predicates, rows = case
    before = fingerprint(rows)
    # The original runner checks position tokens, input identities, every warmup
    # and every timed result. The additional passes below are outside timing.
    result = study.measure(case, roster, rng)
    masks = truth(predicates, rows)
    expected = [row for row, mask in zip(rows, masks) if mask == 7]
    require(study.same(study.FIXED["123"](predicates, rows), expected), "truth mismatch")
    require(fingerprint(rows) == before, "changed row contents")
    result.update(input_sha256=before, truth_sha256=sha256(masks).hexdigest(),
                  truth_counts=[masks.count(i) for i in range(8)])
    return result


def check_calls(case):
    n, m, counts = case["size"], case["matches"], case["audit_calls"]
    hist = case["truth_counts"]
    require(type(n) is type(m) is int and n > 0 and len(hist) == 8 and
            all(type(x) is int and x >= 0 for x in hist) and sum(hist) == n and hist[7] == m,
            "truth counts")
    require(set(counts) == set(METHODS), "call roster")
    for v in counts.values():
        require(type(v) is list and len(v) == 3 and all(type(x) is int and m <= x <= n for x in v),
                "predicate calls")
    passed = [sum(x for mask, x in enumerate(hist) if mask & s == s) for s in range(8)]
    for order in ORDERS:
        expected = [0, 0, 0]
        prefix = 0
        for digit in order:
            j = int(digit) - 1
            expected[j] = passed[prefix]
            prefix |= 1 << j
        require(counts["C" + order] == counts["N" + order] == expected, "fixed prefix calls")
    # Rejects passing every slot outside S must have a false witness inside S.
    for k in ("A", "B"):
        for s in range(1, 8):
            capacity = sum(counts[k][j] - m for j in range(3) if s & (1 << j))
            require(capacity >= passed[7 ^ s] - m, "missing rejection witnesses")


def header(version, seed, pins):
    return dict(schema="matched-1", implementation="CPython", version=version, seed=seed,
                hash_seed=study.PLAN["hash_seed"], warmups=study.PLAN["warmups"],
                cycles=study.PLAN["cycles"], methods=METHODS, primary="A", sources=pins)


def verify(data):
    version, seed = data["version"], data["seed"]
    require(version in VERSIONS and seed in SEEDS, "version or seed")
    require(all(data[k] == v for k, v in header(version, seed, sources()).items()), "run metadata")
    require(all(type(data[k]) is str and data[k] for k in ("python", "os", "machine")) and
            data["python"].startswith(version + "."), "platform")
    check_screen(data["screens"])
    require(tuple(c["name"] for c in data["cases"]) == CASES, "case order")
    rng = Random(seed)
    for c in data["cases"]:
        for key in ("input_sha256", "truth_sha256"):
            require(re.fullmatch("[0-9a-f]{64}", c[key]), "input hash")
        check_calls(c)
        audit.check_rounds(c["rounds"], METHODS, rng, study.PLAN)
    return data


def load(path):
    return verify(audit.parse(path.read_bytes()))


def filename(version, seed):
    return f"cpython-{version}-{seed}.json"


def run(seed):
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    require(platform.python_implementation() == "CPython" and version in VERSIONS, "CPython version")
    require(not sys.flags.ignore_environment and os.environ.get("PYTHONHASHSEED") == "280173",
            "set PYTHONHASHSEED=280173 before starting the interpreter")
    data = header(version, seed, sources())
    roster = methods()
    checks = screen(roster)
    check_screen(checks)
    data.update(python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                screens=checks, cases=[])
    rng = Random(seed)
    for path, names in GROUPS.items():
        group = list(study.module(path).cases(seed))
        require(tuple(case[0] for case in group) == names, "case names")
        for case in group:
            print(case[0], file=sys.stderr, flush=True)
            data["cases"].append(measure(case, roster, rng))
        del group, case
    return verify(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--seed", choices=SEEDS, type=int)
    action.add_argument("--verify", type=Path)
    parser.add_argument("--output-dir", type=Path, help="write one new raw file instead of stdout")
    args = parser.parse_args()
    if args.verify:
        data = load(args.verify)
        print("Verified", data["python"], data["seed"], len(data["cases"]), "cases")
        return
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        path = args.output_dir / filename(version, args.seed)
        require(not path.exists(), "refusing to overwrite " + str(path))
    raw = json.dumps(run(args.seed), allow_nan=False, separators=(",", ":"))
    if args.output_dir:
        with path.open("x", encoding="utf-8") as f:
            f.write(raw + "\n")
        print(path, file=sys.stderr)
    else:
        print(raw)


if __name__ == "__main__":
    main()
