"""Untimed real-answer checks and synthetic clock fixtures for the stress design."""
import argparse
from collections import Counter
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import protocol as p
import tables
import worker


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("invalid fixture accepted")


def data_checks():
    case = dict(title="unicode", prefix="\r", cycle="⚙", suffix="\n", reason="bytes", idea="check")
    text, k, n, _ = p.expand(p.wire(case))
    p.need((k, n, text) == (21846, 3, "\r" + "⚙"*21846 + "\n"), "UTF-8 sizing")
    for invalid in ("", "\0", "\x1f", "\ud800", 1):
        reject(p.expand, p.wire(dict(case, cycle=invalid)))
    reject(p.expand, b'{"title":"a",' + p.wire(case)[1:])
    p.need(not p.prefer_reference("~~" * 100) and p.prefer_reference("#" + "x"*63)
           and not p.prefer_reference("#" + "x"*64) and p.prefer_reference("~~~"*24+"#")
           and not p.prefer_reference("x"*4096+"#"*500), "fixed gate")
    for b in p.BUILDS:
        rows = list(p.schedule(b))
        p.need(len(rows) == 810, "scheduled calls")
        for start in range(0, 810, 18):
            orders = [tuple(arm for _, _, _, arm in rows[j:j+3]) for j in range(start, start+18, 3)]
            p.need(len(set(orders)) == 6 and all(set(Counter(c).values()) == {2}
                   for c in zip(*orders)), "positions")
            for a, z in combinations(p.ARMS, 2):
                p.need(sum(x.index(a) < x.index(z) for x in orders) == 3, "pair order")
    source = b"def headings(text): return ((1, text),)"
    for mode in p.MODES:
        state, ns, _, result = worker.once(source, "x", mode, iter((100, 103)).__next__)
        p.need((state, ns, result) == ("ok", 3, ((1, "x"),)), "synthetic clock")
    p.need(not worker.valid(((True, "x"),)) and not worker.valid([(1, "x")]), "strict shape")


def fixture(lock, probes, build, scenario):
    rt = dict(python="3." + build[1:] + ".0", os="Darwin", machine="arm64", gil=True)

    def call(code, mode, arm):
        info = lock["cases"][code]
        loaded = p.expects_re(mode, arm, info.get("route"))
        if scenario == "failure" and code == "DB" and arm == "DL" and mode == "Loaded":
            return "timeout", None, None, None
        ns = None
        if probes:
            # A severe cell exactly at 1/2, others exactly at the 10/11 gate floor.
            ns = {"DL": 100, "Reference": 100, "Gate": 110}[arm]
            if code == "DA" and scenario != "neutral":
                ns = {"DL": 200, "Reference": 100, "Gate": 101 if scenario == "loss" else 100}[arm]
        return "ok", ns, loaded, info["answer"]

    return driver.capture(lock, build, rt, probes, call)


def evidence(lock):
    probes = [fixture(lock, [], b, "probe") for b in p.BUILDS]
    for scenario, verdict in (("neutral", "unevaluated"), ("gain", "passed"),
                              ("loss", "failed"), ("failure", "inconclusive")):
        records = [fixture(lock, probes, b, scenario) for b in p.BUILDS]
        rows = list(p.cells(records))
        p.need(len(rows) == 90 and p.verdict(rows) == verdict, "wrong secondary conclusion")
        p.need(verdict in tables.report(lock, records), "missing verdict")
    p.need(sum(r["status"] == "stopped" for r in records[0]["rows"]) == 5, "fault isolation")
    for field, value in (("ns", False), ("answer", p.key("bad")), ("round", 3),
                         ("arm", "DL"), ("re_loaded", False), ("status", "stopped")):
        changed = deepcopy(records[0])
        changed["rows"][0][field] = value
        reject(p.validate, changed, lock, "313", probes)
    probes[0]["rows"][0]["status"] = "timeout"
    reject(p.header, lock, "313", records[0]["runtime"], probes)


def replay(lock, panels, sources, full):
    for probe in (True, False):
        for code, mode, n, arm in p.schedule("313", probe):
            if n or not full and code not in ("Probe", "DA", "DH"):
                continue
            expected = lock["cases"][code]
            resp = driver.invoke(sources[arm], panels[code], expected, mode, arm)
            p.need(resp[0] == "ok" and resp[1] is None,
                   f"untimed replay {code} {mode} {arm} {resp[0]}")
    bad = driver.invoke(b"def headings(text): return ()", panels["Probe"],
                        lock["cases"]["Probe"], "Probe", "DL")
    p.need(bad[0] == "wrong" and bad[1] is None, "false qualification")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, default=p.PRIOR)
    parser.add_argument("--full", action="store_true", help="all 135 case arms in separate children")
    args = parser.parse_args()
    p.PRIOR = args.previous.resolve()
    data_checks()
    snapshot = p.setup()
    evidence(snapshot[0])
    if sys.version_info >= (3, 11):
        replay(*snapshot, args.full)
    else:
        p.need(not args.full, "fresh children require Python 3.11+")
    print("Checked UTF-8 construction, oracle, pair order, exact thresholds, import state and failures.")
