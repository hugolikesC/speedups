"""Run and check the fixed five-command experiment without any external services."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import runpy
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "vault-launch"
PYTHON = ("Reference", "DL", "Native", "Lean")
ARMS = PYTHON + ("Command",)
TASKS = ("Folder", "Separate", "Zip", "Home")
ORDER = (0, 1, 4, 2, 3)
BUILDS = ("313", "315")
ROUNDS = 20
THRESHOLD = Fraction(6, 5)
FORMAT = "one-shot-1"
PLAN = "d711b258765b632715413a4433ff63720ea625a7dc06db884fbebf40a98cc3d8"
GOSOURCE = "8ac042bd7ba4176ef780f87d2c3b1f0276b7709ce7524d50a4961f3c0d24a207"
LEAN = "414628a1de87c0c35eb8c24179ff315a410411deca0ed3982465241d8bb6c968"
SOURCES = ("PLAN.md", "driver.py", "tables.py", "check.py", "qualify.py",
           "speedindex.go", "lean.py")
PREFIX = ("go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w -buildid=")
TARGET = dict(GOTOOLCHAIN="local", GOPROXY="off", CGO_ENABLED="0", GOOS="darwin",
              GOARCH="arm64", GOMAXPROCS="1", GOWORK="off", GOENV="off", GOFLAGS="")
CODES = tuple("D" + chr(65+i) for i in range(15))


def need(test, why):
    if not test:
        raise ValueError(why)


def digest(blob):
    return sha256(blob).hexdigest()


def raw(path):
    need(path.is_file() and not path.is_symlink(), "expected regular file " + path.name)
    return path.read_bytes()


def helper():
    source = PRIOR / "driver.py"
    need(digest(raw(source)) == "1736afa83640da472e9d20a52975ec822d9921cb931bde14528de9c6a131da62",
         "wrong parent driver")
    spec = spec_from_file_location("vault_launch", source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v = helper()
wire, key = v.wire, v.key


def put(name, data):
    with (ROOT / name).open("xb") as f:
        f.write(v.sealed(data))
    print(name, key(data))


def read(name):
    content = raw(ROOT / name)
    need(0 < len(content) <= 1_000_000, "bad record size")
    data = json.loads(content)["record"]
    need(content == v.sealed(data), "wrong seal on " + name)
    return data


def templates():
    pages, hashes = {}, {}
    for code in CODES:
        content = raw(ROOT / "inputs" / (code+".json"))
        need(len(content) < 5000, "template too long")
        hashes[code] = digest(content)
        item = json.loads(content)
        need(set(item) == {"title", "intro", "cycle", "end"} and
             all(type(x) is str for x in item.values()), "template shape")
        unit = item["cycle"]
        n = len(unit.encode())
        need(100 <= n <= 1400 and len(item["intro"].encode()) <= 500
             and len(item["end"].encode()) <= 500, "template size")
        repeats = (16384+n-1)//n
        block = "".join(unit.replace("%r", f"{i:04d}") for i in range(repeats))
        text = item["intro"] + block + item["end"]
        need("%p" in text, "page token")
        for number in range(10):
            pages[f"{code}/{number:02d}.md"] = text.replace("%p", f"{number:02d}").encode()
    return pages, hashes


def secondary(dest=None):
    pages, hashes = templates()
    lines = runpy.run_path(str(ROOT.parent / "headings" / "oracle.py"))["lines"]
    rows, manifest = [], {}
    for name, data in sorted(pages.items()):
        headings = lines(data.decode())
        need(headings, "missing heading " + name)
        rows.append([name, headings])
        manifest[name] = digest(data)
        if dest is not None:
            path = dest / name
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as f:
                f.write(data)
    expected = (json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    stats = dict(pages=len(rows), size=sum(map(len, pages.values())),
                 headings=sum(len(h) for _, h in rows), length=len(expected),
                 answer=digest(expected))
    return stats, hashes, expected, manifest


def lock():
    need(digest(raw(PRIOR / "registration.json")) ==
         "411b8ac0f1f91bae4dda4ee4c0b568f2b8639a67c7dccf6f99722bc619935da1",
         "wrong previous registration")
    earlier, _, _ = v.archive("register")
    files = {name: digest(raw(ROOT / name)) for name in SOURCES}
    need((files["PLAN.md"], files["speedindex.go"], files["lean.py"]) ==
         (PLAN, GOSOURCE, LEAN), "changed plan or candidate")
    stats, hashes, _, manifest = secondary()
    return dict(format=FORMAT, source=files, earlier=key(earlier), templates=hashes,
                inputs=key(manifest), tasks=dict(v.ANSWERS, Separate=stats),
                compiler=list(PREFIX), options=TARGET, versions={b: v.probe(b)["runtime"] for b in BUILDS})


def build_command(path, timed):
    need(not path.exists() and not path.is_symlink(), "use a new path for the executable")
    env = dict(os.environ, **TARGET)
    version = subprocess.check_output(["go", "version"], text=True, cwd=ROOT, env=env).strip()
    need(version == "go version go1.27.5 darwin/arm64", "use the pinned Go build")
    args = [*PREFIX, "-o", str(path), "speedindex.go"]
    start = perf_counter_ns() if timed else None
    subprocess.run(args, cwd=ROOT, env=env, check=True, timeout=240)
    cost = perf_counter_ns()-start if timed else None
    return dict(compiler=version, ns=cost, binary=digest(raw(path)), bytes=path.stat().st_size)


def schedule(build, dry=False):
    need(build in BUILDS, "wrong build")
    for r in range(1 if dry else ROUNDS):
        order = [ARMS[(i+r) % 5] for i in ORDER]
        if (r % 10 >= 5) != (build == "315"):
            order.reverse()
        k = r % len(TASKS)
        for task in TASKS[k:] + TASKS[:k]:
            for arm in order:
                yield r, task, arm


def command(arm, task, source, site, binary):
    mode = "Folder" if task == "Separate" else task
    prefix = [sys.executable, "-B", "-S", "-P", "-X", "utf8"]
    if arm == "Command":
        args = [str(binary)]
    elif arm == "Lean":
        args = [*prefix, str(ROOT / "lean.py")]
    else:
        args = [*prefix, str(PRIOR / "index.py"), arm, str(site)]
    return [*args, mode, str(source)]


def execute(args, expected, tick):
    kw = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
              env={"PYTHONHASHSEED": str(v.SEED), "GOMAXPROCS": "1"}, timeout=15)
    try:
        start = tick() if tick else None
        proc = subprocess.run(args, **kw)
        ns = tick()-start if tick else None
    except subprocess.TimeoutExpired:
        return "timeout", None, None
    except OSError:
        return "launch", None, None
    if proc.returncode:
        return "exit", ns, None
    if proc.stderr:
        return "stderr", ns, None
    if proc.stdout != expected:
        return "wrong", ns, digest(proc.stdout)
    return "ok", ns, digest(proc.stdout)

def collect(header, build, dry, fn):
    failed, rows = set(), []
    for r, task, arm in schedule(build, dry):
        if (task, arm) in failed:
            status, ns, answer = "skipped", None, None
        else:
            status, ns, answer = fn(task, arm)
            if status != "ok":
                failed.add((task, arm))
        rows.append(dict(round=r, task=task, arm=arm, status=status, ns=ns, answer=answer))
    return dict(header, rows=rows)


def check(record, header, reg, build, dry=False):
    rows = record["rows"]
    calls = list(schedule(build, dry))
    need(wire(record) == wire(dict(header, rows=rows)) and type(rows) is list
         and len(rows) == len(calls), "wrong header or row count")
    failed = set()
    for (r, task, arm), row in zip(calls, rows):
        outcome, ns, answer = (row[k] for k in ("status", "ns", "answer"))
        need(wire(row) == wire(dict(round=r, task=task, arm=arm, status=outcome,
                                     ns=ns, answer=answer)), "order or shape")
        need((outcome == "skipped") == ((task, arm) in failed), "illegal skip or retry")
        need(outcome in {"skipped", "timeout", "launch", "stderr", "exit", "wrong", "ok"},
             "invalid outcome")
        if dry or outcome in ("timeout", "launch", "skipped"):
            need(ns is None, "impossible duration")
        else:
            need(type(ns) is int and ns > 0, "invalid interval")
        expected = reg["tasks"][task]["answer"]
        if outcome == "ok":
            need(answer == expected, "answer mismatch")
        else:
            if outcome == "wrong":
                need(isinstance(answer, str) and re.fullmatch("[0-9a-f]{64}", answer)
                     and answer != expected, "bad wrong-answer signature")
            else:
                need(answer is None, "unexpected answer")
            failed.add((task, arm))
    return not failed


def meta(reg, info, build, probes):
    return dict(format=FORMAT, stage="run" if probes else "probe", build=build,
                runtime=v.probe(build)["runtime"], files=key(v.probe(build)["modules"]),
                registration=key(reg), compiler=key(info), probes=list(map(key, probes)))


def archive(stage="run"):
    reg = read("registration.json")
    need(wire(reg) == wire(lock()), "changed registration")
    saved = read("build.json")
    details = saved["details"]
    need(wire(saved) == wire(dict(registration=key(reg), details=details)) and
         set(details) == {"binary", "bytes", "compiler", "ns"} and
         re.fullmatch("[0-9a-f]{64}", details["binary"]) and
         details["compiler"] == "go version go1.27.5 darwin/arm64" and
         all(type(details[k]) is int and details[k] > 0 for k in ("bytes", "ns")), "build record")
    probes, runs = [], []
    if stage != "register":
        for build in BUILDS:
            rec = read("probe"+build+".json")
            need(check(rec, meta(reg, details, build, []), reg, build, True), "failed probe")
            probes.append(rec)
    if stage == "run":
        for build in BUILDS:
            rec = read("py"+build+".json")
            check(rec, meta(reg, details, build, probes), reg, build)
            runs.append(rec)
    return reg, details, probes, runs


def groups(record, task):
    times = {}
    for arm in ARMS:
        values = [r["ns"] for r in record["rows"] if r["arm"] == arm
                  and r["task"] == task and r["status"] == "ok"]
        times[arm] = values if len(values) == ROUNDS else []
    ratios = {a: [Fraction(c, t) for c, t in zip(times[a], times["Command"])] for a in PYTHON}
    return times, ratios


def passed(values):
    return len(values) == ROUNDS and median(values) >= THRESHOLD and sum(x > 1 for x in values) >= 16


def outcome(runs):
    need(len(runs) == 2, "two builds required")
    rows = [(d["build"], task, control, values) for d in runs for task in TASKS[:2]
            for control, values in groups(d, task)[1].items()]
    failed = [(b, t, arm) for b, t, arm, r in rows if not passed(r)]
    if any(not values for _, _, _, values in rows):
        return "inconclusive", failed
    return ("miss" if failed else "win"), failed


def verify_exe(binary, details):
    blob = raw(binary)
    need(len(blob) == details["bytes"] and digest(blob) == details["binary"], "executable mismatch")


def prepare_command(args):
    reg = lock()
    v.prepare(args.zip, None)
    need(not (ROOT / "registration.json").exists() and not (ROOT / "build.json").exists(),
         "output already present")
    details = build_command(args.binary.absolute(), True)
    put("registration.json", reg)
    put("build.json", dict(registration=key(reg), details=details))
    print("Separate", reg["tasks"]["Separate"])


def exercise(args):
    build = "%d%d" % sys.version_info[:2]
    need(build in BUILDS and args.modules is not None, "use the matching Python and --modules")
    dry = args.action in ("probe", "replay")
    stage = {"probe": "register", "run": "probe", "replay": "run"}[args.action]
    reg, details, probes, runs = archive(stage)
    site = args.modules.absolute()
    need(not site.is_symlink(), "linked site")
    site = site.resolve()
    binary = args.binary.absolute()
    if args.rebuild:
        build_command(binary, False)
    verify_exe(binary, details)
    v.setup(build, site, args.rebuild)
    name = ("probe" if dry else "py")+build+".json"
    need(args.action == "replay" or not (ROOT / name).exists(), "output already present")
    z = args.zip.absolute()
    if dry:
        subprocess.run([sys.executable, "-IBS", str(ROOT / "qualify.py"),
                        str(binary), str(ROOT / "lean.py")],
                       env={"PYTHONHASHSEED": str(v.SEED), "GOMAXPROCS": "1"}, check=True)
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        folder = base / "Speedups Galaxy"
        other = base / "Separate"
        expected, manifest = v.prepare(z, folder)
        stats, _, expected["Separate"], extra = secondary(other)
        need(stats == reg["tasks"]["Separate"] and key(extra) == reg["inputs"], "transfer drift")
        sources = dict(Folder=folder, Home=folder, Zip=z, Separate=other)
        def call(task, arm):
            cmd = command(arm, task, sources[task], site, binary)
            return execute(cmd, expected[task], None if dry else perf_counter_ns)
        def intact():
            v.inputs_ok(folder, manifest, z)
            need({p.relative_to(other).as_posix(): digest(raw(p))
                  for p in other.rglob("*.md")} == extra, "document changes")
        intact()
        header = meta(reg, details, build, [] if dry else probes)
        data = collect(header, build, dry, call)
        ok = check(data, header, reg, build, dry)
        intact()
    v.setup(build, site, False)
    verify_exe(binary, details)
    need(wire(archive(stage)) == wire((reg, details, probes, runs)), "source or record drift")
    if args.action != "replay":
        put(name, data)
    print(args.action, build, Counter(x["status"] for x in data["rows"]))
    if not ok:
        for r in data["rows"]:
            if r["status"] not in ("ok", "skipped"):
                print(r)
        need(not dry, "qualification failed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("register", "probe", "run", "verify", "replay"))
    p.add_argument("--modules", type=Path)
    p.add_argument("--zip", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--rebuild", action="store_true")
    p.add_argument("--through", choices=("register", "probe", "run"), default="run")
    a = p.parse_args()
    need(not a.rebuild or a.action == "replay", "rebuild during replay only")
    if a.action == "verify":
        recs = archive(a.through)[3]
        print("Verified", a.through, outcome(recs) if recs else "")
        return
    need(a.binary and a.zip, "give --binary and --zip")
    if a.action == "register":
        prepare_command(a)
    else:
        exercise(a)


if __name__ == "__main__":
    main()
