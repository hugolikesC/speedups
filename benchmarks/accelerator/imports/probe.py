"""Compare two source revisions in fresh Python processes, no installed packages."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import py_compile
import re
from subprocess import PIPE, run
import sys
import sysconfig
import tarfile
from tempfile import TemporaryDirectory

OLD = "1e8057bac7ec49e118de3ab4432e325310bd142d"
TASKS = ("import", "map", "integers", "stats")
MODES = ("source", "bytecode")
HERE = Path(__file__).resolve()
WORKER = r"""
import sys
from time import perf_counter_ns

task, measure = sys.argv[1:]
tick = perf_counter_ns if measure == "measure" else lambda: 0
before = set(sys.modules)
assert "typing" not in before and "speedups" not in before
start = tick()
from speedups.accelerator import Accelerator
if task == "map" or task == "stats":
    op = Accelerator().map(abs)
    result = op((1, -2, 1))
    if task == "stats":
        stats = op.stats
elif task == "integers":
    result = Accelerator().first_integers(abs, abs, ((), (((), (1, -2, 1)),)))
elapsed = tick() - start
graph = sorted(set(sys.modules) - before)
if task == "integers":
    assert result == ((1, 2, 1),)
elif task in ("map", "stats"):
    assert result == (1, 2, 1)
    if task == "stats":
        from speedups.accelerator import BatchStats
        assert type(stats) is BatchStats and stats.inputs == 3
import json
print(json.dumps([elapsed, graph]))
"""


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def wire(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def mark(data):
    return sha256(wire(data)).hexdigest()


def export(repo, revision):
    need(re.fullmatch("[0-9a-f]{40}", revision), "use the complete commit ID")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_NO_REPLACE_OBJECTS="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    args = ["git", "archive", "--format=tar", revision, "--", ":(glob)speedups/*.py"]
    data = run(args, env=env, cwd=repo, check=True, stdout=PIPE).stdout
    with tarfile.open(fileobj=BytesIO(data), mode="r:") as archive:
        need(archive.pax_headers.get("comment") == revision, "package revision")
        return {Path(e.name).name: archive.extractfile(e).read() for e in archive
                if e.isfile() and re.fullmatch(r"speedups/\w+\.py", e.name)}


def schedule(n):
    for mode in MODES:
        for i in range(n):
            for j in range(len(TASKS)):
                task = TASKS[(i+j) % len(TASKS)]
                order = "ON" if (i + TASKS.index(task)) % 2 == 0 else "NO"
                yield mode, task, order


def collect(packages, measure):
    env = dict(PATH=os.defpath, LC_ALL="C", PYTHONHASHSEED="624713")
    args = [sys.executable, "-s", "-S", "-B", "-X", "utf8", "-c", WORKER]
    graphs, raw = {}, []
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for arm, source in packages.items():
            for mode in MODES:
                directory = tmp/mode/arm/"speedups"
                directory.mkdir(parents=True)
                for name, content in source.items():
                    path = directory/name
                    path.write_bytes(content)
                    if mode == "bytecode":
                        py_compile.compile(str(path), doraise=True, optimize=0,
                                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        for mode, task, order in schedule(8 if measure else 1):
            ns = {}
            for arm in order:
                command = [*args, task, "measure" if measure else "graph"]
                result = run(command, env=env, cwd=tmp/mode/arm, stdout=PIPE, timeout=60, check=True)
                elapsed, graph = json.loads(result.stdout)
                need(graphs.setdefault(arm+task, graph) == graph, "inconsistent module graph")
                ns[arm] = elapsed
            raw.append([mode, task, order, ns])
    return graphs, raw


def verify(record):
    need(set(record) == {"source", "revisions", "packages", "python", "os", "machine", "graph", "raw"}
         and record["source"] == sha256(HERE.read_bytes()).hexdigest()
         and re.fullmatch(r"3\.(13|15)\.[0-9]+", record["python"])
         and record["os"] in ("Darwin", "Linux")
         and re.fullmatch(r"[\w.-]{1,40}", record["machine"]), "runtime")
    revisions, packages = record["revisions"], record["packages"]
    need(set(revisions) == set(packages) == {"O", "N"} and revisions["O"] == OLD
         and re.fullmatch("[0-9a-f]{40}", revisions["N"]) and revisions["N"] != OLD
         and all(re.fullmatch("[0-9a-f]{64}", v) for v in packages.values())
         and packages["O"] != packages["N"], "revisions")
    graph = record["graph"]
    need(set(graph) == {a + t for a in "ON" for t in TASKS}, "coverage")
    for key, names in graph.items():
        need(names == sorted(set(names)) and "speedups.accelerator" in names
             and ("typing" in names) == (key[0] == "O" or key[1:] == "stats"), "graph")
    expected = list(schedule(8))
    need(len(record["raw"]) == len(expected), "missing trial")
    for planned, obs in zip(expected, record["raw"]):
        need(len(obs) == 4 and tuple(obs[:3]) == planned and set(obs[3]) == {"N", "O"}
             and all(type(n) is int and 0 < n < 2**63 for n in obs[3].values()), "observation")


def display(records):
    need([r["python"].rsplit(".", 1)[0] for r in records] == ["3.13", "3.15"], "version order")
    need(all(records[0][k] == records[1][k] for k in ("revisions", "packages", "os", "machine")),
         "mismatched pair")
    print("# Import and first call in new interpreters\n")
    print("Times in milliseconds include importing Accelerator. Each process starts before the timer. "
          "The stats case also reads the first named counters. See [method](README.md).\n")
    print("| Python | Code | Task | Modules old/new | Old ms | New ms | Old/new | New wins |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for rec in records:
        for mode in MODES:
            for task in TASKS:
                pairs = [ns for m,t,_,ns in rec["raw"] if mode == m and task == t]
                old, new = (sum(sorted(d[a] for d in pairs)[3:5]) for a in "ON")
                wins = sum(d["N"] < d["O"] for d in pairs)
                graph = "/".join(str(len(rec["graph"][a + task])) for a in "ON")
                print(f"| {rec['python']} | {mode} | {task} | {graph} | {old/2e6:.5f} | "
                      f"{new/2e6:.5f} | {old/new:.3f} | {wins}/8 |")


def load(path):
    data = path.read_bytes()
    record = json.loads(data)["data"]
    need(data == wire(dict(data=record, sha256=mark(record)))+b"\n", "file changed")
    verify(record)
    return record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", action="store_true")
    action.add_argument("--graphs", action="store_true")
    action.add_argument("--verify", nargs="+", type=Path)
    action.add_argument("--tables", nargs=2, type=Path)
    cli.add_argument("--after")
    cli.add_argument("--repo", type=Path, default=Path.cwd())
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.verify or args.tables:
        records = [load(f) for f in args.verify or args.tables]
        if args.tables:
            display(records)
        else:
            print("Verified", len(records), "recordings")
        return
    if not args.after or bool(args.out) != args.measure or (args.out and args.out.exists()):
        cli.error("supply --after FULL_COMMIT and, for measurement, --out NEW")
    if args.measure:
        need(sys.implementation.name == "cpython" and sys.version_info[:2] in ((3, 13), (3, 15))
             and getattr(sys, "_is_gil_enabled", lambda: True)() and
             sysconfig.get_config_var("Py_GIL_DISABLED") not in (1, "1"), "ordinary GIL CPython")
    revisions = {"O": OLD, "N": args.after}
    src = {k: export(args.repo, rev) for k, rev in revisions.items()}
    hashes = {k: mark({f: sha256(b).hexdigest() for f, b in pkg.items()}) for k, pkg in src.items()}
    graph, raw = collect(src, args.measure)
    if args.graphs:
        print(json.dumps(graph, indent=2))
        return
    record = dict(source=sha256(HERE.read_bytes()).hexdigest(), revisions=revisions, packages=hashes,
                  python=platform.python_version(), os=platform.system(), machine=platform.machine(),
                  graph=graph, raw=raw)
    verify(record)
    with args.out.open("xb") as output:
        output.write(wire(dict(data=record, sha256=mark(record))) + b"\n")
    print(args.out.name, mark(record))


if __name__ == "__main__":
    main()
