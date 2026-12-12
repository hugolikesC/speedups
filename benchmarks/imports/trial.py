"""Compare the current package initializer with its preserved eager predecessor."""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent.parent / "speedups"
INIT = "speedups/__init__.py"
EAGER = HERE / "eager.py"
PIN = "af9ecc487b05fef7290fd6e10f719f57fe417c8a8192d1bcfecdfa081502ae80"
FLAGS = ["-I", "-S", "-B"]
ARMS = ("eager", "current")
BLOCKS = 12


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def exports():
    """Derive the public contract from the frozen source without importing it."""
    source = EAGER.read_bytes()
    require(digest(source) == PIN, "unexpected eager.py")
    tree = ast.parse(source)
    owners = {name.name: "speedups." + node.module for node in tree.body
              if isinstance(node, ast.ImportFrom) for name in node.names}
    names = next(ast.literal_eval(node.value) for node in tree.body
                 if isinstance(node, ast.Assign) and node.targets[0].id == "__all__")
    return [(k, owners[k], k, "function" if k in ("race", "timed_race") else "type")
            for k in names]


# Only the individual snippet and a small common harness run in each child.
def cases():
    return {
        "plain": ('reply = "speedups"', "speedups"),
        "import": ("import speedups\nreply = speedups.__name__", "speedups"),
        "fixed": ('''
from speedups import FixedRows
reply = FixedRows(("waiting", "bay", "eta")).encode((4, "north", None))
''', b'[["bay","north"],["eta",null],["waiting",4]]\n'),
        "graph": ('''
from speedups import Graph
from operator import add, mul
graph = Graph()
price, quantity, shipping = graph.input(240), graph.input(3), graph.input(50)
subtotal = graph.call(mul, price, quantity)
plan = graph.compile(graph.call(add, subtotal, shipping), subtotal)
reply = (plan.apply({}), plan.apply({quantity: 4, shipping: 0}))
''', ((770, 720), (960, 960))),
        "adaptive": ('''
from speedups import AdaptiveMap
reply = AdaptiveMap(abs)((-3, 4, -3, 0))
''', [3, 4, 3, 0]),
        "flight": ('''
from speedups import SingleFlight
import asyncio
async def load(n):
    return n * n
async def run():
    async with SingleFlight(load) as pool:
        values = await pool.get_many((2, 3, 2, 5))
        return values, pool.stats.started, pool.stats.batch_duplicates
reply = asyncio.run(run())
''', ([4, 9, 4, 25], 3, 1)),
        "race": ('''
from speedups.race import RaceResult
from speedups import race
def finish():
    yield
    return 7
won = race({"one": finish})
assert type(won) is RaceResult and race is sys.modules["speedups.race"].race
reply = (won.winner, won.value, won.counts, won.total)
''', ("one", 7, (("one", 2),), 2)),
        "all": ('''
from speedups import *
import speedups
assert type(speedups.__all__) is list
def describe(name):
    item = globals()[name]
    assert item is getattr(speedups, name)
    assert item is getattr(sys.modules[item.__module__], name)
    return name, item.__module__, item.__qualname__, type(item).__name__
reply = [describe(name) for name in speedups.__all__]
''', exports()),
    }


def worker(case, code, expected):
    script = f'''
import sys
if not __debug__ or "speedups" in sys.modules:
    raise RuntimeError("need assertions and a fresh interpreter")
sys.path.insert(0, sys.argv[1])
{code}
assert {case == "plain"!r} == ("speedups" not in sys.modules)
if "speedups" in sys.modules:
    assert sys.modules["speedups"].__file__ == sys.argv[2]

def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) in (tuple, list):
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b

assert exact(reply, {expected!r})
sys.stdout.buffer.write(reply if type(reply) is bytes else (ascii(reply) + "\\n").encode("ascii"))
'''
    packet = expected if type(expected) is bytes else (ascii(expected) + "\n").encode("ascii")
    return script, packet


def jobs():
    return {name: worker(name, *args) for name, args in cases().items()}


def signatures(tasks):
    return {k: [digest(s.encode()), p.decode("ascii")] for k, (s, p) in tasks.items()}


def sources():
    files = {p.relative_to(PACKAGE.parent).as_posix(): p.read_bytes()
             for p in PACKAGE.rglob("*") if p.suffix in (".py", ".c") and p.is_file()}
    require(INIT in files, "missing checkout package")
    return files


def schedule(tasks, quick):
    names = tuple(tasks)
    for block in range(-1, 1 if quick else BLOCKS):
        for j in range(len(names)):
            i = (j + block + 1) % len(names)
            a, b = ARMS if (i + block) % 2 == 0 else ARMS[::-1]
            for slot, arm in enumerate((a, b, b, a)):
                yield block, names[i], slot, arm


def measure(tasks, quick):
    files = sources()
    rows = []
    with TemporaryDirectory() as temp:
        base = Path(temp).resolve()
        commands = {}
        for index, arm in enumerate(ARMS):
            root = base / str(index)
            for name, data in files.items():
                if name == INIT and arm == "eager":
                    data = EAGER.read_bytes()
                    require(digest(data) == PIN, "eager source changed")
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                require(path.read_bytes() == data, "staged source mismatch")
            for case, (script, _) in tasks.items():
                commands[arm, case] = [sys.executable, *FLAGS, "-c", script, str(root), str(root / INIT)]

        for block, case, slot, arm in schedule(tasks, quick):
            command = commands[arm, case]
            start = perf_counter_ns()
            child = subprocess.run(command, cwd=base, stdin=subprocess.DEVNULL, capture_output=True)
            elapsed = perf_counter_ns() - start
            if child.returncode or child.stderr or child.stdout != tasks[case][1]:
                raise RuntimeError(f"failed {arm} {case} with exit {child.returncode} "
                                   f"and output {child.stdout!r} {child.stderr!r}")
            rows.append([block, case, slot, arm, elapsed, digest(child.stdout)])

    return {
        "schema": "imports-v1", "quick": quick, "flags": FLAGS,
        "runtime": [sys.implementation.name, list(sys.version_info[:3]), sys.platform, platform.machine()],
        "trial": digest(Path(__file__).read_bytes()), "eager": PIN,
        "current": {k: digest(v) for k, v in files.items()},
        "jobs": signatures(tasks),
        "rows": rows,
    }


def verify(body, tasks, local=False):
    require(set(body) == {"schema", "flags", "quick", "runtime", "trial", "eager", "current",
                          "jobs", "rows"}, "unexpected fields")
    require(body["schema"] == "imports-v1" and body["flags"] == FLAGS, "protocol mismatch")
    require(body["trial"] == digest(Path(__file__).read_bytes()) and body["eager"] == PIN,
            "benchmark digest mismatch")
    quick = body["quick"]
    require(type(quick) is bool, "invalid mode")
    impl, version, system, machine = body["runtime"]
    require(all(isinstance(x, str) and x for x in (impl, system, machine))
            and len(version) == 3 and all(type(n) is int and n >= 0 for n in version)
            and version >= [3, 10, 0], "invalid runtime")
    files = body["current"]
    owners = {module.replace(".", "/") + ".py" for _, module, _, _ in exports()}
    require(isinstance(files, dict) and (owners | {INIT}) <= files.keys(), "incomplete manifest")
    for name, h in files.items():
        require(name.startswith("speedups/") and name.endswith((".py", ".c"))
                and ".." not in name.split("/"), "unexpected source name")
        require(type(h) is str and len(h) == 64 and all(c in "0123456789abcdef" for c in h),
                "invalid source digest")
    if local:
        require(files == {k: digest(v) for k, v in sources().items()}, "checkout source drift")
    require(body["jobs"] == signatures(tasks), "worker or reply mismatch")
    for row, target in zip(body["rows"], schedule(tasks, quick), strict=True):
        require(canonical(row[:4]) == canonical(target), "unbalanced or reordered measurements")
        _, case, _, _, ns, reply = row
        require(type(ns) is int and ns > 0 and reply == digest(tasks[case][1]), "invalid observation")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def load(file, tasks, local=False):
    doc = json.loads(file.read_bytes(), object_pairs_hook=unique)
    checksum = doc.pop("sha256")
    require(checksum == digest(canonical(doc)), "record checksum mismatch")
    verify(doc, tasks, local)
    return doc


def report(runs, tasks):
    runs.sort(key=lambda r: r["runtime"][1])
    first = runs[0]
    quick = first["quick"]
    for other in runs[1:]:
        a, b = first["runtime"], other["runtime"]
        require(a[1][:2] != b[1][:2] and a[0] == b[0] and a[2:] == b[2:], "incompatible runtimes")
        require(other["current"] == first["current"] and other["quick"] == quick, "different trials")
    print("# Fresh Python processes\n")
    if quick:
        print("Smoke run only. Do not infer performance from these samples.\n")
    if first["current"][INIT] == PIN:
        print("Both initializers have identical source bytes.\n")
    print(f"{2 if quick else BLOCKS * 2} measured launches per arm and case after two warmups.")
    print("Times are medians through process exit. Ratios and savings are medians of paired")
    print("block comparisons. Positive savings favor current. MAD measures the typical absolute")
    print("deviation from median savings. The plain control measures startup noise.\n")
    print("| Python | Case | Eager ms | Current ms | Eager/current | Saved ms | MAD ms | Current wins |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for body in runs:
        version = ".".join(map(str, body["runtime"][1]))
        for case in tasks:
            eager, current = [[ns for block, key, _, arm, ns, _ in body["rows"]
                               if block >= 0 and key == case and arm == variant] for variant in ARMS]
            # Pair the two launches of each arm within the same four-launch block.
            pairs = [(sum(eager[i:i + 2]), sum(current[i:i + 2])) for i in range(0, len(eager), 2)]
            ratio = median(a / b for a, b in pairs)
            savings = [(a - b) / 2e6 for a, b in pairs]
            saved = median(savings)
            mad = median(abs(x - saved) for x in savings)
            wins = sum(x > 0 for x in savings)
            print(f"| {version} | {case} | {median(eager)/1e6:.3f} | {median(current)/1e6:.3f} "
                  f"| {ratio:.3f} | {saved:+.3f} | {mad:.3f} | {wins}/{len(pairs)} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--quick", action="store_true", help="one smoke block after warmup")
    modes.add_argument("--verify", type=Path, metavar="FILE", help="check a record against this checkout")
    modes.add_argument("--report", nargs=2, type=Path, metavar="FILE", help="compare two Python versions offline")
    parser.add_argument("--out", type=Path, metavar="FILE", help="write all raw observations as JSON")
    args = parser.parse_args()
    if args.out and (args.report or args.verify):
        parser.error("--out is for raw measurements only")
    tasks = jobs()
    if args.verify:
        load(args.verify, tasks, local=True)
        print("Verified source hashes, protocol, schedule, time fields and replies.")
    elif args.report:
        report([load(file, tasks) for file in args.report], tasks)
    else:
        if not args.quick and not args.out:
            parser.error("provide --out FILE for a full run or use --quick")
        body = measure(tasks, args.quick)
        verify(body, tasks, local=True)
        if args.out:
            doc = dict(body, sha256=digest(canonical(body)))
            args.out.write_bytes(canonical(doc) + b"\n")
        report([body], tasks)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, RuntimeError) as exc:
        raise SystemExit(f"Import trial failed. {exc}") from None
