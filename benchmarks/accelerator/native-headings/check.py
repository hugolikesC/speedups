"""No compiler, live timer, Git or extension needed for these synthetic integrity checks."""
from collections import Counter
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import driver
import protocol as p
import tables
import worker


def reject(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("accepted a broken fixture")


def boundary():
    p.need(not worker.valid((((True, "x"),),), 1) and not worker.valid(([],), 1), "exact types")
    for mode in p.MODES:
        events = []
        def load(name, native):
            events.append("load")
            return None, lambda page: events.append("call") or ((1, page),)
        def tick():
            events.append("clock")
            return len(events)
        with patch.object(worker, "load", load), patch.object(worker, "origin", return_value=True):
            status, _, _, result = worker.once("", "_refheadings", mode, ("a", "b"), tick)
        prefix = ["clock", "load"] if mode == "First" else ["load", "clock"]
        p.need(events == prefix + ["call", "call", "clock"] and status == "ok" and
               result == (((1, "a"),), ((1, "b"),)), "wrong operation boundary")


def orders(build):
    calls = list(p.schedule(build))
    p.need(len(calls) == 216, "wrong count")
    for panel in p.PANELS:
        for mode in p.MODES:
            rows = [tuple(a for r, x, y, a in calls if (r, x, y) == (n, panel, mode)) for n in range(6)]
            p.need(len(set(rows)) == 6 and all(Counter(x) == dict.fromkeys(p.ARMS, 2)
                   for x in zip(*rows)), "position balance")
            for a, b in combinations(p.ARMS, 2):
                p.need(sum(row.index(a) < row.index(b) for row in rows) == 3, "pair balance")


def fake_probe(lock, b):
    rt = dict(python=f"3.{b[1:]}.0", machine="arm64", os="Darwin", gil=True, tag="cpython-"+b)
    files = {name: p.key(name) for name in p.module_names(b)}
    for a, path in p.SOURCES.items():
        files[p.MODULES[a]+".py"] = p.ds.PRIOR[path]
    rows = [driver.result(a, ("ok", None, a == "Reference", lock["panels"]["Probe"]["answer"]))
            for a in p.ARMS]
    probe = dict(p.header(lock, b, rt), rows=rows, setup="ok", modules=files, build_ns=20)
    return p.validate_probe(probe, lock, b)


def fixture(lock, probes, b, scenario):
    def call(panel, mode, arm):
        t = {"Reference": 120, "DL": 110, "Native": 100}[arm]
        if (panel, mode, arm, b) == ("Transfer", "First", "DL", "315"):
            if scenario == "failure":
                return "timeout", None, None, None
            if scenario == "tie":
                t = 100
        if mode == "Prepared" and arm == "Native":
            t = 200
        return "ok", t, arm == "Reference", lock["panels"][panel]["answer"]
    return driver.capture(lock, b, probes[p.BUILDS.index(b)]["runtime"], probes, call)


def main():
    boundary()
    for b in p.BUILDS:
        orders(b)
    lock, jobs = p.registration()
    p.need(len(jobs["Probe"][0]) == 2348 and len(jobs["Corners"][0]) == 95, "panel setup")
    probes = [fake_probe(lock, b) for b in p.BUILDS]
    for scenario, expected in (("win", "win"), ("tie", "criterion missed"), ("failure", "inconclusive")):
        records = [fixture(lock, probes, b, scenario) for b in p.BUILDS]
        p.need(p.decision(records) == expected, "primary rule")
        text = tables.report(lock, probes, records)
        p.need("0/0/6" in text and text.count("### ") == 4, "loss or table omitted")
    p.need("timeout" in text and sum(r["status"] == "stopped" for r in records[1]["rows"]) == 5,
           "missing failure or omissions")
    for field, value in (("round", 4), ("ns", True), ("answer", p.key("bad")),
                         ("arm", "DL"), ("re_loaded", False), ("status", "stopped")):
        changed = deepcopy(records[0])
        changed["rows"][0][field] = value
        reject(p.validate_run, changed, lock, "313", probes)
    wrong = deepcopy(probes[0])
    wrong["modules"]["_refheadings.py"] = p.key("other")
    reject(p.validate_probe, wrong, lock, "313")
    wrong = deepcopy(probes)
    wrong[0]["rows"][0]["status"] = "raised"
    reject(p.header, lock, "313", probes[0]["runtime"], wrong)
    print("Checked source panels, clock boundaries, balance, primary decision, losses and tampering.")


if __name__ == "__main__":
    main()
