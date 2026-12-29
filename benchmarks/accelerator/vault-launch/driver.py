"""Validate an immutable vault ZIP, measure full launches and verify records offline."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import io
from itertools import permutations
import json
import os
from pathlib import Path, PurePosixPath
import runpy
import stat
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import unicodedata
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent / "native-headings"
PRIOR = {
    "headings/oracle.py": "bd9f12d633fecd6fd87fe20e583245910380cfa357e86515e7b832043d8fd793",
    "native-headings/registration.json": "1be49f89de9a6cfe2a01fec91c067bc07b85beae306e7a221a8315426c766299",
    "native-headings/probe313.json": "9760b189090fe3fa0c08cd40ead610d4436dea7dcb5a934c79b736ad642fe24c",
    "native-headings/probe315.json": "7a33e9f62a59ab9e0a2476657de0786bba05d4aa9bfbe80714cecda12c25b938",
}
BUILDS = ("313", "315")
TASKS = ("Folder", "Zip", "Home")
ARMS = ("Reference", "DL", "Native")
PERMS = tuple(permutations(ARMS))
EDITION = "4c6caaada2c266668017b288f118842322d5224615440f1b6594671f13fe736c"
PLAN = "5dc9703f53fdc1f9460d11ea0b90e26a29b455c3d17c3fefdeb5c1f83814ab1d"
INDEX = "ab6f6e3bc4276364dda7de90ef78477dbebb2db8f0348aab60a4dea1f1249b0e"
FULL = dict(pages=500, size=1926153, headings=1906, length=103220,
            answer="422c0fbaac85bc61ffd026d43133a06082bf1c442ee82d7bb1bb5af768a12d15")
HOME = dict(pages=1, size=1720, headings=2, length=78,
            answer="9b58fc648bb987f79aabb9148f2af245c696e0b5879e40c75929a455e7717afa")
ANSWERS = dict(Folder=FULL, Zip=FULL, Home=HOME)
SEED = 73109
FILES = ("driver.py", "PLAN.md", "index.py", "tables.py", "check.py")
FORMAT = "vault-launch-1"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def readfile(path):
    need(path.is_file() and not path.is_symlink(), "expected ordinary file " + path.name)
    return path.read_bytes()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def key(obj):
    return digest(wire(obj))


def sealed(record):
    return wire({"record": record, "sha256": key(record)}) + b"\n"


def load(name):
    data = readfile(HERE / name)
    need(0 < len(data) <= 500_000, "bad length")
    value = json.loads(data)["record"]
    need(sealed(value) == data, "bad canonical record " + name)
    return value


def save(name, obj):
    with (HERE / name).open("xb") as f:
        f.write(sealed(obj))
    print("Wrote", name, key(obj))


def lock():
    for name, expected in PRIOR.items():
        need(digest(readfile(HERE.parent / name)) == expected, "changed prior " + name)
    parent = json.loads((NATIVE / "registration.json").read_bytes())["record"]
    for name, expected in parent["files"].items():
        need(digest(readfile(NATIVE / name)) == expected, "changed native source " + name)
    files = {p: digest(readfile(HERE / p)) for p in FILES}
    need(files["PLAN.md"] == PLAN and files["index.py"] == INDEX, "plan or index changed")
    return dict(format=FORMAT, seed=SEED, archive=EDITION, files=files, prior=PRIOR, tasks=ANSWERS)


def probe(build):
    return json.loads((NATIVE / ("probe" + build + ".json")).read_bytes())["record"]


def setup(build, site, allow_build):
    # Reuse the installed-module checks and the fixed timestamp caches from the parent.
    native = runpy.run_path(str(NATIVE / "driver.py"))
    host, runtime = native["runtime"]()
    need(host == build and runtime == probe(build)["runtime"], "matching interpreter required")
    if allow_build:
        status, _, _ = native["install"](site, build)
        need(status == "ok", "local build failed")
    files = native["inventory"](site, build)
    need(files == probe(build)["modules"], "module byte mismatch")


def clean_path(raw):
    return unicodedata.normalize("NFC", raw)


def prepare(archive, dest):
    # No path from an unverified archive is extracted.
    need(archive.stat().st_size == 9429857, "wrong ZIP size")
    data = readfile(archive)
    need(digest(data) == EDITION, "wrong ZIP edition")
    pages, members = {}, set()
    with ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            path = PurePosixPath(info.filename)
            need(not path.is_absolute() and len(path.parts) >= 2 and path.parts[0] == "Speedups Galaxy"
                 and "\\" not in info.filename and ".." not in path.parts and str(path) == info.filename
                 and stat.S_ISREG(info.external_attr >> 16), "invalid member")
            name = clean_path("/".join(path.parts[1:]))
            need(name.casefold() not in members, "path collision")
            members.add(name.casefold())
            blob = z.read(info)
            if name.endswith(".md"):
                pages[name] = blob
            if dest is not None:
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as f:
                    f.write(blob)
    need(len(members) == 513, "member count")
    oracle = runpy.run_path(str(HERE.parent / "headings" / "oracle.py"))["lines"]
    expected = {}
    for task in ("Folder", "Home"):
        names = sorted(pages) if task == "Folder" else ["Start Here.md"]
        rows = [[name, oracle(pages[name].decode())] for name in names]
        out = (json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        evidence = dict(pages=len(rows), size=sum(len(pages[n]) for n in names),
                        headings=sum(len(headings) for _, headings in rows), length=len(out),
                        answer=digest(out))
        need(evidence == ANSWERS[task], "independent output mismatch " + task)
        expected[task] = out
    expected["Zip"] = expected["Folder"]
    return expected, {name: digest(blob) for name, blob in pages.items()}


def inputs_ok(vault, files, archive):
    got = {clean_path(p.relative_to(vault).as_posix()): digest(readfile(p))
           for p in vault.rglob("*.md")}
    need(got == files and digest(readfile(archive)) == EDITION, "input drift")


def schedule(build, probe_only=False):
    need(build in BUILDS, "unknown build")
    for r in range(1 if probe_only else 12):
        order = ARMS if probe_only else PERMS[r if r < 6 else 11-r]
        if build == "315":
            order = order[::-1]
        k = r % 3
        for task in TASKS[k:] + TASKS[:k]:
            for arm in order:
                yield r, task, arm


def execute(task, arm, site, vault, archive, expected, tick):
    path = archive if task == "Zip" else vault
    args = [sys.executable, "-B", "-S", "-P", "-X", "utf8", str(HERE / "index.py"),
            arm, str(site), task, str(path)]
    kw = dict(env={"PYTHONHASHSEED": str(SEED)}, stdout=subprocess.PIPE,
              stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, timeout=15)
    try:
        start = tick() if tick is not None else None
        result = subprocess.run(args, **kw)
        ns = tick() - start if tick is not None else None
    except subprocess.TimeoutExpired:
        return "timeout", None, None
    except OSError:
        return "launch", None, None
    if result.returncode:
        return "exit", ns, None
    if result.stderr:
        return "stderr", ns, None
    if result.stdout != expected:
        return "wrong", ns, digest(result.stdout)
    return "ok", ns, ANSWERS[task]["answer"]

def qualification(build, registration, modules):
    return dict(format=FORMAT, stage="probe", registration=key(registration), build=build,
                runtime=probe(build)["runtime"], modules=modules)


def main_header(build, registration, probes):
    return dict(format=FORMAT, stage="run", registration=key(registration), build=build,
                probes=[key(p) for p in probes], runtime=probe(build)["runtime"])


def collect(build, header, fn, probe_only=False):
    data = dict(header, rows=[])
    failures = set()
    for r, task, arm in schedule(build, probe_only):
        if (task, arm) in failures:
            status, ns, answer = "skipped", None, None
        else:
            status, ns, answer = fn(task, arm)
            if status != "ok":
                failures.add((task, arm))
        data["rows"].append(dict(round=r, task=task, arm=arm, status=status,
                                 ns=ns, answer=answer))
    check(data, header, build, probe_only)
    return data


def check(data, header, build, probe_only=False):
    rows = data["rows"]
    calls = list(schedule(build, probe_only))
    need(wire(dict(header, rows=rows)) == wire(data) and type(rows) is list
         and len(rows) == len(calls), "record header or count")
    failures = set()
    for (r, task, arm), row in zip(calls, rows):
        status, ns, answer = (row[k] for k in ("status", "ns", "answer"))
        expected = dict(round=r, task=task, arm=arm, status=status, ns=ns, answer=answer)
        need(wire(row) == wire(expected), "schedule or row shape")
        need((status == "skipped") == ((task, arm) in failures), "illegal omission or retry")
        need(status in ("ok", "exit", "stderr", "launch", "timeout", "wrong", "skipped"),
             "unknown outcome")
        if probe_only or status in ("skipped", "timeout", "launch"):
            need(ns is None, "unexpected duration")
        else:
            need(type(ns) is int and ns > 0, "missing elapsed time")
        if status == "ok":
            need(answer == ANSWERS[task]["answer"], "wrong output signature")
        else:
            failures.add((task, arm))
            if status == "wrong":
                need(type(answer) is str and len(answer) == 64 and
                     all(c in "0123456789abcdef" for c in answer)
                     and answer != ANSWERS[task]["answer"], "malformed output signature")
            else:
                need(answer is None, "unexpected output")
    return not failures


def archive(stage="run"):
    registration = load("registration.json")
    need(wire(registration) == wire(lock()), "changed registration")
    probes, runs = [], []
    if stage != "register":
        for build in BUILDS:
            entry = load("probe" + build + ".json")
            hdr = qualification(build, registration, probe(build)["modules"])
            need(check(entry, hdr, build, True), "failed probe, no timing allowed")
            probes.append(entry)
    if stage == "run":
        for build in BUILDS:
            rec = load("py" + build + ".json")
            check(rec, main_header(build, registration, probes), build)
            runs.append(rec)
    return registration, probes, runs


def cell(rows, task):
    times = {}
    for name in ARMS:
        group = [r["ns"] for r in rows
                 if r["task"] == task and r["arm"] == name and r["status"] == "ok"]
        times[name] = group if len(group) == 12 else []
    ratios = {}
    for arm in ARMS[:2]:
        ratios[arm] = [Fraction(c, n) for c, n in zip(times[arm], times["Native"])]
    return times, ratios


def decision(runs):
    need(len(runs) == 2, "two builds required")
    vals = [r for d in runs for r in cell(d["rows"], "Folder")[1].values()]
    if not all(vals):
        return "inconclusive"
    return "win" if all(median(r) > 1 for r in vals) else "miss"


def exercise(args):
    build = "%d%d" % sys.version_info[:2]
    need(build in BUILDS, "use the registered interpreters")
    dry = args.action in ("probe", "replay")
    stage = {"probe": "register", "run": "probe", "replay": "run"}[args.action]
    registration, probes, records = archive(stage)
    site = args.modules.absolute()
    need(not site.is_symlink(), "linked site")
    site = site.resolve()
    need(HERE not in site.parents and HERE != site, "use a separate module directory")
    setup(build, site, args.rebuild)
    probe_only = args.action != "run"
    name = ("probe" if probe_only else "py") + build + ".json"
    if args.action != "replay":
        need(not (HERE / name).exists(), "record already exists")
    src = args.zip.absolute()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "Speedups Galaxy"
        expected, manifest = prepare(src, folder)
        inputs_ok(folder, manifest, src)
        if probe_only:
            header = qualification(build, registration, probe(build)["modules"])
        else:
            header = main_header(build, registration, probes)
        def call(task, arm):
            return execute(task, arm, site, folder, src, expected[task],
                           None if dry else perf_counter_ns)
        data = collect(build, header, call, probe_only)
        inputs_ok(folder, manifest, src)
    setup(build, site, False)
    need(wire(archive(stage)) == wire((registration, probes, records)), "drift during operation")
    failures = [r for r in data["rows"] if r["status"] not in ("ok", "skipped")]
    if args.action != "replay":
        save(name, data)
    print(args.action, build, Counter(r["status"] for r in data["rows"]))
    if failures:
        print(failures)
        need(not dry, "failed untimed validation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "probe", "run", "replay", "verify"))
    parser.add_argument("--zip", type=Path, help="Pristine version 1.0.0 Speedups Galaxy archive")
    parser.add_argument("--modules", type=Path)
    parser.add_argument("--rebuild", action="store_true",
                        help="Rebuild exact modules in a fresh directory on probe or replay")
    parser.add_argument("--through", choices=("register", "probe", "run"), default="run")
    args = parser.parse_args()
    need(not args.rebuild or args.action in ("probe", "replay"), "invalid build request")
    if args.action == "verify":
        _, _, records = archive(args.through)
        print("Verified", args.through, decision(records) if records else "")
        return
    need(args.zip is not None, "give --zip")
    if args.action == "register":
        reg = lock()
        prepare(args.zip, None)
        save("registration.json", reg)
        return
    need(args.modules is not None, "give --modules")
    exercise(args)


if __name__ == "__main__":
    main()
