"""Small synthetic checks. No archived input, run files or Git history needed."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import product
from math import isclose
from pathlib import Path
from random import Random
from unittest.mock import patch

import followup as f
import report


def reject(action, fragment):
    try:
        action()
    except (AssertionError, ValueError) as exc:
        if fragment not in str(exc):
            raise AssertionError(f"unexpected error {exc}") from exc
    else:
        raise AssertionError("undetected " + fragment)


def rows_of(n):
    pool = [list(bits) for bits in product((False, True), repeat=3)]
    return [pool[i % 8] for i in range(n)]


TESTS = tuple(lambda row, j=j: row[j] for j in range(3))


def trace(fn, order, rows):
    expected = []
    for row in rows:
        for slot in order:
            j = int(slot) - 1
            expected.append((id(row), j))
            if not row[j]:
                break
    seen = []

    def wrapper(j):
        def test(row):
            seen.append((id(row), j))
            return row[j]
        return test

    answer = fn(tuple(map(wrapper, range(3))), rows)
    f.require(f.study.same(answer, [r for r in rows if all(r)]), "output")
    f.require(seen == expected, "call trace")


def controls(roster):
    for n in (0, 1, 7, 8, 15, 16, 97, 224, 512, 1535, 1536, 1537, 4097):
        rows = rows_of(n)
        expected = [r for r in rows if all(r)]
        for k, fn in roster.items():
            if k in ("A", "B"):
                f.require(f.study.same(fn(TESTS, rows), expected), "automatic output")
                f.study.audit(fn, TESTS, rows)
            else:
                trace(fn, k[1:], rows)
    shared = [True]*3
    # Swapping slots 2 and 3 here leaves all aggregate call counts unchanged.
    reject(lambda: trace(roster["N132"], "123", [shared, [False]*3, shared]), "call trace")

    def out_of_order(tests, rows):
        return roster["C123"](tests, rows)[::-1]

    def double(tests, rows):
        tests[0](rows[0])
        return roster["C123"](tests, rows)

    def mutate(tests, rows):
        if isinstance(rows[0], list):
            rows[0].append(0)
        return roster["C123"](tests, rows)

    reject(lambda: f.study.audit(out_of_order, TESTS, rows_of(16)), "identity")
    reject(lambda: f.study.audit(double, TESTS, rows_of(8)), "twice")
    reject(lambda: f.measure(("mutated", TESTS, rows_of(8)), {"m": mutate}, Random(5)),
           "changed row contents")


def synthetic(version, seed, sample):
    data = f.header(version, seed, f.sources())
    entry = dict(positions=dict(batches=134, positions=53794),
                 aliases=dict(batches_per_view=311, positions_per_view=38166, accepted_per_view=14097,
                              repeated_callable_batches=21, alias_calls=81730, slot_calls=81730))
    data.update(python=version + ".0", os="test", machine="synthetic",
                screens={k: deepcopy(entry) for k in f.METHODS}, cases=[])
    rng = Random(seed)
    # A beats every comprehension, yet changing only the loop at 123 beats A.
    costs = dict.fromkeys(f.METHODS, 120)
    costs.update(C123=100, C213=60, N123=50, N213=80, A=54, B=70)
    for name in f.CASES:
        case = deepcopy(sample)
        rounds = []
        for timed, order in f.study.orders(f.METHODS, rng):
            if timed:
                rounds.append(dict(order=order, ns={k: costs[k] for k in order}))
        case.update(name=name, rounds=rounds)
        data["cases"].append(case)
    return f.verify(data)


def invalid(data):
    def change(path, value, reason):
        bad = node = deepcopy(data)
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        reject(lambda: f.verify(bad), reason)

    change(["primary"], "B", "metadata")
    change(["sources", "matched/followup.py"], "0"*64, "metadata")
    change(["screens", "N123", "aliases", "slot_calls"], 81731, "fixed screen")
    change(["cases", 0, "truth_counts", 7], 4, "truth counts")
    change(["cases", 0, "audit_calls", "N123"], [24, 13, 6], "fixed prefix")
    change(["cases", 0, "audit_calls", "A"], [3, 24, 24], "witnesses")
    change(["cases", 0, "audit_calls", "B"], [6, 6, 24], "witnesses")
    change(["cases", 0, "rounds", 0, "ns", "B"], True, "nanoseconds")
    rows = data["cases"][0]["rounds"]
    change(["cases", 0, "rounds", 0], rows[1], "position balance")
    change(["cases", 0, "rounds"], [rows[1], rows[0], *rows[2:]], "seeded order")
    reject(lambda: f.audit.parse('{"x":1,"x":2}'), "duplicate")


def summaries(sample):
    files = {f.filename(v, s): synthetic(v, s, sample) for v, s in product(f.VERSIONS, f.SEEDS)}
    with patch.object(f, "load", side_effect=lambda path: files[path.name]):
        data = report.matrix(Path("."))
        invalid(data[0])
        groups = list(report.sections(data))
        f.require(len(groups) == 12, "split count")
        f.require(report.retained(groups[0][3]) == "0/6", "lost wins")
        totals = report.summary(groups[0][3])
        f.require(all(isclose(a, b) for a, b in zip(totals, (100/54, 2, 50/54, 1, 50/54, 100/70, 60/70))),
                  "loop-only effect")
        with redirect_stdout(StringIO()) as output:
            report.describe(groups)
        f.require(output.getvalue().count("[Raw JSON]") == 12, "missing report group")
        data[-1]["cases"][0]["truth_sha256"] = "0"*64
        reject(lambda: report.matrix(Path(".")), "input or answer drift")
    half = deepcopy(sample)
    for i, row in enumerate(half["rounds"]):
        row["ns"]["A"] = 2**55 + (i >= 14)
    f.require(report.timings(half)["A"] == 2**56 + 1, "half nanosecond")


def main():
    roster = f.methods()
    f.require(list(roster) == f.METHODS, "roster order")
    controls(roster)
    sample = f.measure(("tiny", TESTS, rows_of(24)), roster, Random(f.SEEDS[0]))
    f.check_calls(sample)
    f.audit.check_rounds(sample["rounds"], f.METHODS, Random(f.SEEDS[0]), f.study.PLAN)
    summaries(sample)
    print("OK. 14 methods, two balanced cycles, synthetic six-file report and negative controls.")


if __name__ == "__main__":
    main()
