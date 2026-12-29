"""Check the decision, balanced orders, exact-output checks and failure behavior."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import permutations
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables


def schedules():
    for build in d.BUILDS:
        calls = list(d.schedule(build))
        d.need(len(calls) == len(set(calls)) == 400, "400 calls")
        for task in d.TASKS:
            orders = [[a for r, t, a in calls if r == i and t == task] for i in range(20)]
            for pos in range(5):
                d.need(Counter(row[pos] for row in orders) == Counter(d.ARMS*4), "positions")
            d.need(Counter(pair for row in orders for pair in zip(row, row[1:])) ==
                   Counter(list(permutations(d.ARMS, 2))*4), "unbalanced neighbors")
            for a, b in permutations(d.ARMS, 2):
                d.need(sum(row.index(a) < row.index(b) for row in orders) == 10, "pair order")


def boundary():
    class Child:
        stdout = b"exact"
        stderr = b""
        returncode = 0
    calls = []
    def launch(args, **kw):
        calls.append("launch")
        return Child()
    def tick():
        calls.append("clock")
        return len(calls)
    with patch.object(d.subprocess, "run", launch):
        s, ns, value = d.execute(["command"], b"exact", tick)
        d.need((s, ns, value) == ("ok", 2, d.digest(b"exact")) and
               calls == ["clock", "launch", "clock"], "clock position")
        calls.clear()
        d.need(d.execute([], b"exact\n", None)[0] == "wrong" and calls == ["launch"], "wrong bytes")
        Child.stderr = b"warning"
        d.need(d.execute([], b"exact", tick)[0] == "stderr", "stderr must fail")


def simulate(build, reg, control=120, fail=None):
    attempts = 0
    def call(task, arm):
        nonlocal attempts
        if (task, arm) == fail:
            attempts += 1
            return "timeout", None, None
        ns = 100 if arm == "Command" else control
        return "ok", ns, reg["tasks"][task]["answer"]
    hdr = dict(build=build, runtime=d.v.probe(build)["runtime"])
    rows = d.collect(hdr, build, False, call)
    d.need(d.check(rows, hdr, reg, build) == (fail is None) and
           attempts == int(fail is not None), "failure behavior")
    return rows


def tests():
    schedules()
    boundary()
    reg = d.lock()
    d.need(d.passed([Fraction(6,5)]*16 + [Fraction(1)]*4), "exact threshold")
    d.need(not d.passed([Fraction(2)]*15 + [Fraction(1)]*5), "too few wins")
    good = [simulate(b, reg) for b in d.BUILDS]
    d.need(d.outcome(good) == ("win", []), "primary decision")
    d.need(d.outcome([good[0], simulate("315", reg, 119)])[0] == "miss", "narrow miss")
    secondary = simulate("313", reg, fail=("Home", "Reference"))
    d.need(d.outcome([secondary, good[1]]) == ("win", []), "secondary cannot change decision")
    bad = simulate("313", reg, fail=("Folder", "Lean"))
    pair = [bad, good[1]]
    d.need(d.outcome(pair) == ("inconclusive", [("313", "Folder", "Lean")]), "failure")
    text = tables.render(reg, dict(compiler="test", ns=1, bytes=2), pair)
    d.need("timeout" in text and "inconclusive" in text and "800 measured" not in text, "errors")
    hdr = dict(build="313", runtime=d.v.probe("313")["runtime"])
    for k, val in (("ns", True), ("ns", 0), ("status", "skipped"), ("answer", "0"*64),
                   ("arm", "Lean"), ("task", "Zip"), ("round", 1)):
        edit = deepcopy(good[0])
        edit["rows"][0][k] = val
        try:
            d.check(edit, hdr, reg, "313")
        except ValueError:
            continue
        raise AssertionError("accepted altered " + k)
    print("Checked paired positions, neighbors, thresholds, omissions, errors and report decisions")


if __name__ == "__main__":
    tests()
