"""Compare fresh versus stable shared objects and three query load paths."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
LENGTHS = (2, 256, 4096)
# Worker mode, sole package helper needed in addition to __init__, artifact mode.
METHODS = {
    "plain": ("plain", None, None),
    "checked": ("checked", "nested.py", None),
    "trusted": ("trusted", "nested.py", None),
    "original-copy": ("native", "fastqueries.py", "copy"),
    "original-stable": ("native", "fastqueries.py", "stable"),
    "prebuilt-copy": ("prebuilt", "prebuilt.py", "copy"),
    "prebuilt-stable": ("prebuilt", "prebuilt.py", "stable"),
    "direct-stable": ("direct", None, "stable"),
}
PINS = {
    "driver.py": "91d129d2008973f6fcca30f1d2e3ac6294df020a61ecc9b2ca530042cd60c1bd",
    "worker.py": "38aae1ba6ad2a8e40cde53c848dfa7966da3622472a664cd092e0ca9ba9df9fd",
}
ORIGINAL = b'''    elif method == "native":
        from speedups.fastqueries import load
        apply = load(library)(initial, TOTAL + 1, compute).apply
'''
LOADERS = b'''    elif method in ("native", "prebuilt", "direct"):
        if method == "native":
            from speedups.fastqueries import load
            factory = load(library)
        elif method == "prebuilt":
            from speedups.prebuilt import load_queries
            factory = load_queries(library)
        else:
            sys.path.insert(0, library.rsplit("/", 1)[0])
            from _fastqueries import make as factory
            if "speedups" in sys.modules:
                raise RuntimeError("unexpected package import")
        if factory.__self__.__file__ != library:
            raise RuntimeError("unexpected library origin")
        apply = factory(initial, TOTAL + 1, compute).apply
'''


def require(ok, why):
    if not ok:
        raise ValueError(why)


def parent(checkout):
    folder = checkout / "benchmarks/requests/native/startup" if checkout else HERE.parent
    for name, pin in PINS.items():
        require(sha256((folder / name).read_bytes()).hexdigest() == pin, "changed " + name)
    spec = importlib.util.spec_from_file_location("basket", folder / "driver.py")
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    return base


def study(base):
    files = {f: (HERE / f).read_bytes() for f in ("trial.py", "PLAN.md")}
    source = (base.HERE / "worker.py").read_bytes()
    require(source.count(ORIGINAL) == 1, "unknown loader block")
    files["staged.py"] = source.replace(ORIGINAL, LOADERS)
    return files


def sources(base, root, helper):
    files = study(base)
    files.update({f: (root / "speedups" / f).read_bytes() for f in base.PACKAGE})
    files["prebuilt.py"] = (helper or root / "speedups/prebuilt.py").read_bytes()
    return files


def schedule(j):
    names = list(METHODS)
    names = names[j:] + names[:j]
    yield names  # excluded
    for shift in range(8):
        yield [names[(i + shift) % 8] for i in (0, 1, 7, 2, 6, 3, 5, 4)]


def launch(base, files, folder, path, method, n, want, timed):
    mode, helper, _ = METHODS[method]
    folder.mkdir()
    (folder / "worker.py").write_bytes(files["staged.py"])
    if helper:
        package = folder / "speedups"
        package.mkdir()
        for filename in ("__init__.py", helper):
            (package / filename).write_bytes(files[filename])
    cmd = [sys.executable, *base.FLAGS, "worker.py", mode, str(n), str(path or "-")]
    args = dict(cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE)
    if timed:
        start = perf_counter_ns()
    child = subprocess.run(cmd, **args)
    ns = perf_counter_ns() - start if timed else None
    if child.returncode or child.stderr:
        raise RuntimeError((method, n, child.returncode, child.stderr[:2000]))
    require(child.stdout == want, ("wrong stream", method, n))
    return [method, ns, len(child.stdout), base.digest(child.stdout)]


def run(root, helper, library, timed):
    base = parent(root)
    files = sources(base, root, helper)
    name = library.name
    require(name == "_fastqueries" + sysconfig.get_config_var("EXT_SUFFIX"), "binary name")
    binary = library.read_bytes()
    record = dict(schema=1, python=platform.python_version(), platform=sys.platform,
                  machine=platform.machine(), flags=list(base.FLAGS), parent=PINS,
                  files=base.hashes(files), binary=dict(name=name, bytes=len(binary),
                                                       sha256=base.digest(binary)), cases=[])
    with TemporaryDirectory() as tmp:
        directory = Path(tmp).resolve()
        artifacts = []

        def stage():
            index = len(artifacts)
            target = directory / f"lib-{index:03}" / name
            target.parent.mkdir()
            target.write_bytes(binary)
            artifacts.append(target)
            return index

        stable = stage()
        serial = 0
        for j, n in enumerate(LENGTHS):
            want = base.expected(n)
            rounds = []
            for order in schedule(j):
                row = []
                for method in order:
                    kind = METHODS[method][2]
                    token = stage() if kind == "copy" else stable if kind else None
                    path = artifacts[token] if token is not None else None
                    work = directory / f"worker-{serial:03}"
                    serial += 1
                    row.append(launch(base, files, work, path, method, n, want, timed) + [token])
                rounds.append(row)
                if not timed:
                    break
            record["cases"].append(dict(length=n, warm=rounds[0], rounds=rounds[1:]))
        # Keep all artifacts live through the last child. Verify bytes only
        # after all trials, avoiding an extra prefetch before the first load.
        ids = set()
        for path in artifacts:
            require(path.read_bytes() == binary, "binary bytes changed")
            stat = path.stat()
            ids.add((stat.st_dev, stat.st_ino))
        require(len(ids) == len(artifacts), "shared inode in copy arm")
        record["artifacts"] = len(artifacts)
    return record


def verify(data, *, checkout=None, prebuilt=None, binary=None):
    base = parent(checkout)
    require(type(data["schema"]) is int and data["schema"] == 1, "schema")
    require(data["flags"] == list(base.FLAGS) and data["parent"] == PINS, "parent")
    require(data["platform"] in ("darwin", "linux") and data["machine"], "platform")
    version = data["python"].split(".")
    lib = data["binary"]
    require(len(version) == 3 and version[0] == "3" and int(version[1]) >= 10 and
            lib["name"].startswith("_fastqueries.cpython-3" + version[1] + "-") and
            lib["name"].endswith(".so") and type(lib["bytes"]) is int and lib["bytes"] > 0,
            "interpreter or artifact")
    files = study(base)
    require(set(data["files"]) == set(files) | set(base.PACKAGE) | {"prebuilt.py"}, "files")
    if checkout:
        files = sources(base, checkout, prebuilt)
    elif prebuilt:
        files["prebuilt.py"] = prebuilt.read_bytes()
    for key, h in base.hashes(files).items():
        require(data["files"][key] == h, "changed " + key)
    for h in [*data["files"].values(), lib["sha256"]]:
        require(len(h) == 64 and bytes.fromhex(h).hex() == h, "invalid SHA-256")
    if binary:
        blob = binary.read_bytes()
        require(lib == dict(name=binary.name, bytes=len(blob), sha256=base.digest(blob)), "binary")
    next_id = 1
    for j, (n, case) in enumerate(zip(LENGTHS, data["cases"], strict=True)):
        want = base.expected(n)
        require(type(case["length"]) is int and case["length"] == n, "length")
        for order, row in zip(schedule(j), [case["warm"], *case["rounds"]], strict=True):
            require([v[0] for v in row] == order, "wrong order")
            for m, ns, size, signature, token in row:
                require(type(ns) is int and ns > 0, "duration")
                require(type(size) is int and size == len(want) and
                        signature == base.digest(want), "output")
                kind = METHODS[m][2]
                expected = next_id if kind == "copy" else 0 if kind else None
                require(type(token) is type(expected) and token == expected, "artifact reuse")
                next_id += kind == "copy"
    require(type(data["artifacts"]) is int and data["artifacts"] == next_id == 55, "file count")
    return True


def report(data):
    print("CPython", data["python"], data["platform"], data["machine"])
    print("| Method | 2 updates (ms) | 256 updates (ms) | 4,096 updates (ms) |")
    print("|---|---:|---:|---:|")
    times = {}
    for m in METHODS:
        times[m] = [median(v[1] for r in c["rounds"] for v in r if v[0] == m)
                    for c in data["cases"]]
        print("|", m, "|", " | ".join(f"{t/1e6:.3f}" for t in times[m]), "|")
    print("\nMedian ratios by length")
    for x, y in (("original-stable", "prebuilt-stable"), ("original-copy", "original-stable"),
                 ("prebuilt-copy", "prebuilt-stable"), ("prebuilt-stable", "direct-stable"),
                 ("checked", "prebuilt-stable")):
        print(x, "/", y, *(f"{a/b:.3f}x" for a, b in zip(times[x], times[y])))
    print("\nAll native loads use the same bytes. Stable methods share one file.")
    print("Each copy has a fresh file identity. Staging and compilation are excluded.")
    print("OS caches may be warm. These results describe one host and one workload.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", type=Path, metavar="NEW.json")
    mode.add_argument("--check", action="store_true", help="24 untimed launches")
    mode.add_argument("--verify", type=Path, metavar="RECORD.json")
    mode.add_argument("--report", type=Path, metavar="RECORD.json")
    p.add_argument("--binary", type=Path, help="trusted prebuilt library")
    p.add_argument("--checkout", type=Path, help="trusted repository root")
    p.add_argument("--prebuilt", type=Path, help="trusted override for speedups/prebuilt.py")
    args = p.parse_args()
    if args.verify or args.report:
        data = json.loads((args.verify or args.report).read_bytes())
        verify(data, checkout=args.checkout, binary=args.binary, prebuilt=args.prebuilt)
        if args.report:
            report(data)
        else:
            print("Verified 216 records, the load schedule and all stream digests.")
        return
    root = (args.checkout or HERE.parents[4]).resolve()
    if args.check:
        with TemporaryDirectory() as folder:
            library = args.binary
            if not library:
                sys.path.insert(0, str(root))
                from speedups.fastqueries import build
                library = build(folder)
            data = run(root, args.prebuilt, library, False)
        require(data["artifacts"] == 7, "smoke file count")
        print("24 untimed launches passed with one stable library and six fresh copies.")
        return
    if not args.binary or args.measure.exists():
        p.error("--measure requires --binary and a new output path")
    data = run(root, args.prebuilt, args.binary, True)
    verify(data, checkout=root, prebuilt=args.prebuilt, binary=args.binary)
    with args.measure.open("x", encoding="ascii") as output:
        json.dump(data, output, indent=2, sort_keys=True)
        output.write("\n")


if __name__ == "__main__":
    main()
