"""Seal, run and audit the end-to-end ranking trials using the Python standard library."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import sysconfig
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_inputs
import reference

VERSIONS = ("313", "315")
GENERAL = ("Pairs", "Scan", "Buckets", "Inline", "Portable", "Native")
METHODS = GENERAL + ("File", "EagerCLI", "Sortfile")
MANIFEST = "jobs.json"


def sha(data):
    return sha256(data).hexdigest()


def identity(obj):
    return sha(json.dumps(obj, separators=(",", ":"), allow_nan=False, sort_keys=True).encode())


def save(name, obj):
    with (HERE / name).open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, allow_nan=False)
        f.write("\n")


def read(name):
    return json.loads((HERE / name).read_bytes())


def checksum(path):
    return sha((HERE / path).read_bytes())


def files():
    paths = ["PLAN.md", "driver.py", "tables.py", "check.py", "rank.py", "reference.py", "make_inputs.py",
             "../ties/cases/confirmation/Z.py", "../../../speedups/order.py",
             "../../../speedups/__init__.py", "../../../speedups/rankbuckets.c"]
    for folder in ("inputs", "scan", "executable"):
        paths += sorted(str(f.relative_to(HERE)) for f in (HERE / folder).iterdir()
                        if f.suffix in (".py", ".rs", ".cc", ".cpp", ".h", ".hpp", ".c", ".json"))
    for v in VERSIONS:
        paths += [f"binaries{v}.json", f"../native-ties/modules{v}.json"]
    return {path: checksum(path) for path in paths}


def version():
    v = "%d%d" % sys.version_info[:2]
    if v not in VERSIONS or sys.implementation.name != "cpython":
        raise SystemExit("Use a matching CPython 3.13 or 3.15 wheel environment")
    return v


def binaries(folder):
    from importlib.metadata import version as installed
    import speedups
    from speedups import order, _rankbuckets
    v = version()
    previous = read(f"../native-ties/modules{v}.json")
    assert installed("speedups-lab") == "0.22.0"
    assert checksum(speedups.__file__) == checksum("../../../speedups/__init__.py")
    assert checksum(order.__file__) == checksum("../../../speedups/order.py")
    assert platform.python_version() == previous["python"]
    assert checksum(_rankbuckets.__file__) == previous["modules"]["Chains"]
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    return dict(python=platform.python_version(), release=installed("speedups-lab"),
                system=platform.system(), cpu=platform.machine(), interpreter=checksum(sys.executable),
                order=checksum(order.__file__), engine=checksum(_rankbuckets.__file__),
                scanner=checksum(folder / ("rankfile" + suffix)), executable=checksum(folder / "sortfile"))


def schedule(j, kind):
    names = list(METHODS if kind == "labels" else GENERAL)
    random.Random(150310 + j).shuffle(names)
    result = []
    for seq in (names, names[::-1]):
        for i in range(len(names)):
            result.append(seq[i:] + seq[:i])
    return result


def prepare(job):
    data = make_inputs.make(job)
    assert data.count(b"\n") == job["count"]
    oracle = reference.reference if job["kind"] == "labels" else make_inputs.room_answer
    answer = oracle(data, job["limit"])
    assert answer.count(b"\n") == (job["count"] if job["limit"] is None else job["limit"])
    stats = dict(input_bytes=len(data), input_sha=sha(data), output_bytes=len(answer), output_sha=sha(answer))
    return data, answer, stats


def freeze():
    reference.self_test()
    cases = []
    for j, job in enumerate(make_inputs.jobs()):
        _, _, stats = prepare(job)
        cases.append(dict(**job, **stats, rounds=schedule(j, job["kind"])))
    return dict(sources=files(), cases=cases)


def locked():
    plan = read(MANIFEST)
    assert plan["sources"] == files(), "source change"
    items = list(make_inputs.jobs())
    assert len(plan["cases"]) == len(items) == 18
    for i, (job, case) in enumerate(zip(items, plan["cases"])):
        assert all(case[k] == v for k, v in job.items())
        assert case["rounds"] == schedule(i, job["kind"])
    return plan


def command(folder, method, job, path):
    k = "all" if job["limit"] is None else str(job["limit"])
    if method in ("EagerCLI", "Sortfile"):
        flags = ["--eager"] if method == "EagerCLI" else []
        return [str(folder / "sortfile"), *flags, k, str(path)]
    extra = [str(folder)] if method == "File" else []
    return [sys.executable, "-IB", str(HERE / "rank.py"), method, job["kind"], k, str(path), *extra]


def run(folder, timed):
    v = version()
    target = f"py{v}.json"
    if timed and (HERE / target).exists():
        raise SystemExit("Refusing to overwrite " + target)
    plan, seal = locked(), checksum(MANIFEST)
    info = binaries(folder)
    assert info == read(f"binaries{v}.json")
    records = []
    calls = 0
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "input.tsv"
        for job in plan["cases"]:
            data, expected, stats = prepare(job)
            assert all(job[k] == value for k, value in stats.items()), job["code"]
            path.write_bytes(data)
            matrix = []
            orders = job["rounds"] if timed else job["rounds"][:1]
            for order in orders:
                row = []
                for method in order:
                    cmd = command(folder, method, job, path)
                    start = perf_counter_ns() if timed else 0
                    result = subprocess.run(cmd, capture_output=True)
                    elapsed = perf_counter_ns() - start if timed else 0
                    where = job["code"], method, len(matrix)
                    if result.returncode or result.stderr:
                        raise RuntimeError(where, result.returncode, result.stderr[:200])
                    assert result.stdout == expected, where
                    del result
                    calls += 1
                    row.append(elapsed)
                matrix.append(row)
            assert sha(path.read_bytes()) == job["input_sha"]
            records.append([job["code"], job["output_sha"], matrix])
            print(v, job["code"], calls, "launches checked", flush=True)
    assert locked() == plan and checksum(MANIFEST) == seal and binaries(folder) == info
    if timed:
        record = dict(manifest=seal, environment=info, launches=calls, data=records,
                      nice=os.nice(0) if hasattr(os, "nice") else None)
        save(target, dict(record, digest=identity(record)))


def verify(rebuild=False):
    plan = locked()
    if rebuild:
        assert freeze() == plan, "jobs or expected output changed"
    builds = {}
    for v in VERSIONS:
        data = read(f"py{v}.json")
        assert data.pop("digest") == identity(data)
        assert data["manifest"] == checksum(MANIFEST)
        assert data["environment"] == read(f"binaries{v}.json")
        assert len(data["data"]) == len(plan["cases"])
        builds[v] = {}
        launches = 0
        for job, (code, digest, matrix) in zip(plan["cases"], data["data"]):
            assert job["code"] == code and digest == job["output_sha"]
            assert len(matrix) == len(job["rounds"])
            times = {m: [] for m in job["rounds"][0]}
            for order, row in zip(job["rounds"], matrix):
                assert len(row) == len(order)
                for method, ns in zip(order, row):
                    assert type(ns) is int and ns > 0
                    launches += 1
                    times[method].append(ns)
            builds[v][code] = times
        assert launches == data["launches"] == 2646
    return plan, builds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "freeze", "rehearse", "trial", "verify"))
    parser.add_argument("--bin", type=Path)
    args = parser.parse_args()
    if args.action in ("register", "rehearse", "trial"):
        if not args.bin:
            parser.error("use --bin with your interpreter-specific build directory")
        folder = args.bin.resolve()
        if args.action == "register":
            save(f"binaries{version()}.json", binaries(folder))
            print("Registered", version())
        else:
            run(folder, args.action == "trial")
    elif args.action == "freeze":
        plan = freeze()
        save(MANIFEST, plan)
        print("Locked", len(plan["cases"]), "jobs", checksum(MANIFEST))
    else:
        verify(rebuild=True)
        print("Verified 5,292 child processes and all scheduled input and answer hashes")


if not __debug__:
    raise SystemExit("Enable assertions")

if __name__ == "__main__":
    main()
