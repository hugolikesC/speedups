"""Exercise the decision, clock boundary and rejection paths with synthetic observations."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver as d
import tables


def boundary():
    events = []
    class Child:
        returncode = 0
        stderr = b""
        stdout = b"index"

    def launch(*a, **kw):
        events.append("launch")
        return Child()

    def tick():
        events.append("tick")
        return len(events)

    with patch.object(d.subprocess, "run", launch):
        status, ns, _ = d.execute("Folder", "DL", "site", "vault", "zip", b"index", tick)
        d.need((status, ns) == ("ok", 2) and events == ["tick", "launch", "tick"], "bad clock")
        events.clear()
        d.need(d.execute("Zip", "Native", "site", "vault", "zip", b"wrong", None)[0] == "wrong"
               and events == ["launch"], "wrong bytes or extra probe clock")
        Child.stderr = b"warning"
        d.need(d.execute("Home", "DL", "site", "vault", "zip", b"index", tick)[0] == "stderr",
               "unexpected stderr")


def fixture(build, value, fault=False):
    i = 0
    def fn(task, arm):
        nonlocal i
        if fault and task == "Folder" and arm == "DL":
            i += 1
            return "timeout", None, None
        return "ok", (100 if arm == "Native" else value), d.ANSWERS[task]["answer"]
    data = d.collect(build, {"runtime": {"python": build}}, fn)
    d.need(i == int(fault), "retry")
    return data


def reject(data):
    try:
        d.check(data, {"runtime": {"python": "313"}}, "313")
    except ValueError:
        return
    raise ValueError("accepted tampered fixture")


def check():
    d.lock()
    boundary()
    for build in d.BUILDS:
        calls = list(d.schedule(build))
        d.need(len(calls) == 108 and len(set(calls)) == 108, "schedule")
        for name in d.TASKS:
            orders = [tuple(a for r, t, a in calls if t == name and r == i) for i in range(12)]
            d.need(Counter(orders) == Counter(d.PERMS * 2), "unbalanced arms")
    both = [fixture(b, 101) for b in d.BUILDS]
    d.need(d.decision(both) == "win" and "216 launches" in tables.render(both), "wrong winner")
    for n in (99, 100):
        d.need(d.decision([fixture("313", n), both[1]]) == "miss", "wrong tie or loss")
    failed = fixture("313", 101, True)
    d.need(d.decision([failed, both[1]]) == "inconclusive"
           and "timeout" in tables.render([failed, both[1]]), "unreported failure")
    changed = deepcopy(failed)
    changed["rows"][1]["status"] = "skipped"
    reject(changed)
    for key, value in (("ns", True), ("ns", 0), ("answer", "0"*64), ("round", 9),
                       ("status", "skipped"), ("task", "Home"), ("arm", "DL")):
        changed = deepcopy(both[0])
        changed["rows"][0][key] = value
        reject(changed)
    changed = deepcopy(both[0])
    changed["rows"].pop()
    reject(changed)
    print("Checked clock boundary, balance, byte comparisons, decisions, omissions and malformed rows")


if __name__ == "__main__":
    check()
