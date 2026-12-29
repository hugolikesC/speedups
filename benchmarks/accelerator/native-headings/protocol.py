"""Source locks, balanced schedules and no-clock archival verification."""
from fractions import Fraction
import json
import re
from statistics import median

import dataset as ds
from dataset import ROOT, PANELS, blob, digest, key, need, wire

PLAN = "6f4fad56b08bce6ae58120d1f1f2321cfc77dc711fc793dbf4ef2eea2145eb99"
CORNER_LOCK = "a5f4de7871bcf4d6671e94cc6e9efdc8135825e7683677de51b69dbec5bc9460"
FILES = ("PLAN.md", "dataset.py", "driver.py", "protocol.py", "worker.py", "tables.py", "check.py",
         "build.py", "fastheadings.c", "check_native.py", "native-method.md")
FORMAT = "native-headings-1"
SEED = 419627
BUILDS = ("313", "315")
MODES = ("First", "Prepared")
MODULES = {"Reference": "_refheadings", "DL": "_dlheadings", "Native": "_fastheadings"}
ARMS = tuple(MODULES)
SOURCES = {"Reference": "headings/reference.py", "DL": "headings/entries/DL/candidate.py"}
MISSING = ("worker", "timeout", "raised", "stopped")
FAULTS = ("shape", "wrong", "origin", "imports", "scalar")


def save(name, data):
    raw = wire(dict(record=data, sha256=key(data))) + b"\n"
    need(len(raw) < 1_000_000, "oversized record")
    with (ROOT / name).open("xb") as f:
        f.write(raw)
    print(name, key(data), len(raw), "bytes")


def read(name):
    raw = blob(ROOT / name)
    need(len(raw) < 1_000_000, "oversized record")
    data = json.loads(raw)["record"]
    need(raw == wire(dict(record=data, sha256=key(data))) + b"\n", "changed seal or encoding " + name)
    return data


def registration(sources=None):
    files = {name: digest(blob(ROOT / name)) for name in FILES}
    info, corners, jobs = ds.prepare(sources)
    need(files["PLAN.md"] == PLAN and key(corners) == CORNER_LOCK, "plan or case files changed")
    return (dict(format=FORMAT, seed=SEED, files=files, previous=ds.PRIOR, cases=corners,
                 panels=info, modules=MODULES), jobs)


def module_names(build):
    return {MODULES["Native"] + f".cpython-{build}-darwin.so"} | {
        name for arm in SOURCES for name in (MODULES[arm] + ".py",
        f"__pycache__/{MODULES[arm]}.cpython-{build}.pyc")}


def check_modules(files, build):
    need(set(files) == module_names(build) and
         all(re.fullmatch("[0-9a-f]{64}", value) for value in files.values()), "module inventory")
    for arm, rel in SOURCES.items():
        need(files[MODULES[arm]+".py"] == ds.PRIOR[rel], "wrong Python control")


def header(lock, build, runtime, probes=()):
    need(build in BUILDS and re.fullmatch(r"3\." + build[1:] + r"\.[0-9]+", runtime["python"]),
         "expected release CPython")
    expected = dict(python=runtime["python"], os="Darwin", machine="arm64", gil=True,
                    tag="cpython-"+build)
    need(wire(expected) == wire(runtime), "wrong runtime")
    if probes:
        need(len(probes) == 2 and all(qualified(x) for x in probes), "failed qualification")
        need(probes[BUILDS.index(build)]["runtime"] == runtime, "interpreter changed")
    return dict(format=FORMAT, stage="run" if probes else "probe", source=key(lock), build=build,
                runtime=expected, probes=list(map(key, probes)))


def schedule(build):
    for n in range(6):
        arms = ARMS[n//2:] + ARMS[:n//2]
        if (build == "315") != bool(n % 2):
            arms = arms[::-1]
        for panel in PANELS[n:] + PANELS[:n]:
            for mode in MODES[::-1] if n % 2 else MODES:
                for arm in arms:
                    yield n, panel, mode, arm


def check_call(row, lock, arm, panel, prefix, stopped=False):
    status, ns, answer, loaded = (row[k] for k in ("status", "ns", "answer", "re_loaded"))
    expected = dict(prefix, arm=arm, status=status, ns=ns, answer=answer, re_loaded=loaded)
    need(wire(row) == wire(expected) and (status == "stopped") == stopped, "arm order or omission")
    if status in MISSING:
        need(ns is None and loaded is None and answer is None, "incomplete call fields")
        return
    need(status in ("ok", *FAULTS), "unexpected call outcome")
    need(ns is None if panel == "Probe" else type(ns) is int and ns > 0, "invalid duration")
    need(type(loaded) is bool and (status == "imports") == (loaded != (arm == "Reference")),
         "unexpected re import state")
    correct = lock["panels"][panel]["answer"]
    if status == "ok":
        need(answer == correct, "answer fingerprint")
    elif status == "wrong":
        need(re.fullmatch("[0-9a-f]{64}", answer) and answer != correct, "wrong answer")
    else:
        need(answer is None and (status != "scalar" or (arm == "Native" and panel == "Probe")),
             "failure metadata")


def qualified(record):
    return record["setup"] == "ok" and all(r["status"] == "ok" for r in record["rows"])


def validate_probe(data, lock, build):
    base = header(lock, build, data["runtime"])
    setup, ns, site, rows = (data[k] for k in ("setup", "build_ns", "modules", "rows"))
    need(wire(data) == wire(dict(base, setup=setup, build_ns=ns, modules=site, rows=rows))
         and type(ns) is int and ns > 0, "probe or one-off build record")
    if setup != "ok":
        need(setup in ("build", "deadline", "installation") and site == {} and rows == [], "setup error")
    else:
        check_modules(site, build)
        need(len(rows) == 3, "probe count")
        for row, arm in zip(rows, ARMS):
            check_call(row, lock, arm, "Probe", {})
    return data


def validate_run(data, lock, build, probes):
    base = header(lock, build, data["runtime"], probes)
    rows = data["rows"]
    need(wire(data) == wire(dict(base, rows=rows)) and len(rows) == 216, "run header or count")
    failed = set()
    for row, (n, panel, mode, arm) in zip(rows, schedule(build)):
        uid = panel, mode, arm
        check_call(row, lock, arm, panel, dict(round=n, panel=panel, mode=mode), uid in failed)
        if row["status"] != "ok":
            failed.add(uid)
    return data


def archive(through="run", sources=None):
    lock, jobs = registration(sources)
    need(wire(read("registration.json")) == wire(lock), "registration drift")
    probes, runs = [], []
    if through != "register":
        probes = [validate_probe(read("probe"+b+".json"), lock, b) for b in BUILDS]
    if through == "run":
        runs = [validate_run(read("py"+b+".json"), lock, b, probes) for b in BUILDS]
    return lock, jobs, probes, runs


def cell(data, panel, mode):
    times = {arm: [] for arm in ARMS}
    for row in data["rows"]:
        if row["panel"] == panel and row["mode"] == mode and row["status"] == "ok":
            times[row["arm"]].append(row["ns"])
    native = times["Native"]
    paired = {arm: [Fraction(x, y) for x, y in zip(times[arm], native)]
              if len(times[arm]) == len(native) == 6 else [] for arm in SOURCES}
    return times, paired


def decision(records):
    contrasts = [ratios for r in records for ratios in cell(r, "Transfer", "First")[1].values()]
    if len(contrasts) != 4 or not all(contrasts):
        return "inconclusive"
    return "win" if all(median(x) > 1 for x in contrasts) else "criterion missed"
