"""Hash pins, module loading, tamper checks and timing order for the transfer trial."""
from hashlib import sha256
from pathlib import Path
from string import ascii_uppercase
from types import ModuleType
import json
import os
import platform
import re
import sys

from samples import require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

CODES = tuple(ascii_uppercase) + tuple(a + b for a in "ABC" for b in ascii_uppercase)[:73]
ENTRIES, STREAMS = CODES[:33], CODES[33:]
BASE = ("Direct", "Split", "Package")
HISTORY = "../../histories/histories.py"
PINS = ("PLAN.md", "trial.py", "records.py", "samples.py", "tables.py", "check.py",
        "../controls.py", "../incremental.py", HISTORY, "../../../splices/project/history.jsonl",
        "../../../../speedups/__init__.py", "../../../../speedups/ranking.py",
        "../../../../speedups/revisions.py")
HASHSEED = "280173"
FIXED = {
    "benchmarks/general/wordcounts/incremental.py":
        "93747467d845cb8b27ecd2f331e6024a60c7b1f3ca6c2bcfa127043a8662f51d",
    "benchmarks/general/wordcounts/controls.py":
        "4debe8fa3c8410517180500c51ebf8f031027a1d3e913e227f5535e158c43dec",
    "benchmarks/splices/project/history.jsonl":
        "f23f5d56bdc229297d3d842d4b306e3a0088b73ba7d3797e28def1f7bb667b8a",
}


def encode(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, separators=(",", ":"),
                      sort_keys=True).encode("ascii")


def digest(obj):
    return sha256(encode(obj)).hexdigest()


def save(path, obj):
    data = encode({"body": obj, "sha256": digest(obj)}) + b"\n"
    with path.open("xb") as out:
        out.write(data)
    print(path.name, digest(obj))


def load(path):
    raw = path.read_bytes()
    doc = json.loads(raw)
    obj = doc["body"]
    require(raw == encode({"body": obj, "sha256": digest(obj)}) + b"\n",
            f"damaged record {path.name}")
    return obj


def filehash(path):
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def common():
    pins = {(HERE / p).resolve().relative_to(ROOT).as_posix(): filehash(HERE / p)
            for p in PINS}
    require(all(pins.values()), "missing common source")
    require(FIXED.items() <= pins.items(), "frozen reference changed")
    return pins


def slot(args, code):
    if code in ENTRIES:
        return args.entries / code / "candidate.py"
    return args.streams / code / "workload.py"


def freeze(args):
    failed = json.loads(args.failures.read_bytes()) if args.failures else {}
    require(type(failed) is dict and failed.keys() <= set(CODES)
            and all(type(s) is str and s.strip() for s in failed.values()), "failure reasons")
    # No application import. Read the entry and stream modules as opaque bytes.
    slots = {code: filehash(slot(args, code)) for code in CODES}
    return dict(kind="sources", common=common(), slots=slots, excluded=failed)


def verify_sources(args, sources, test=False):
    require(sources["kind"] == "sources" and sources["common"] == common()
            and set(sources["slots"]) == set(CODES)
            and sources["excluded"].keys() <= set(CODES), "source manifest")
    for code in CODES if test else ENTRIES:
        require(filehash(slot(args, code)) == sources["slots"][code], "source drift " + code)


def absent(sources, codes):
    return {c: sources["excluded"].get(c, "missing source") for c in codes
            if c in sources["excluded"] or sources["slots"][c] is None}


def module(path, name):
    # Trusted self-contained modules. Compile exactly the source on disk, bypassing pyc.
    name = "_word_transfer_" + name
    mod = ModuleType(name)
    mod.__file__ = str(path.resolve())
    sys.modules[name] = mod
    exec(compile(path.read_bytes(), mod.__file__, "exec"), mod.__dict__)
    return mod


def runtime():
    py = list(sys.version_info[:3])
    require(sys.implementation.name == "cpython" and py[:2] in ([3, 13], [3, 15])
            and os.environ.get("PYTHONHASHSEED") == HASHSEED and sys.dont_write_bytecode
            and not sys.flags.ignore_environment and sys.flags.no_site
            and not sys.flags.optimize, "use PYTHONHASHSEED=280173 python3.13 or 3.15 -B -S")
    return dict(python=py, os=platform.system(), arch=platform.machine(), hashseed=HASHSEED)


def orders(group, key, methods):
    """First order is the warm pass. Each row then indexes one complete pass."""
    def permute(tag):
        return sorted(methods, key=lambda m: digest([key, tag, m]))

    warm = permute("warm")
    if group == "development":
        a, b = permute("first"), permute("second")
        return [warm, a, a[::-1], b, b[::-1]]
    names = permute("test")
    n = len(names)
    require(3 <= n <= 5, "transfer method count")
    offsets = [(j + 1) // 2 if j % 2 else -j // 2 for j in range(n)]
    rows = [[names[(i + j) % n] for j in offsets] for i in range(n)]
    return [warm] + rows + [r[::-1] for r in rows]


def median2(xs):
    require(xs and len(xs) % 2 == 0, "even trial count")
    v = sorted(xs)
    return v[len(v) // 2 - 1] + v[len(v) // 2]


def applications(part):
    require(type(part) is int and 0 <= part <= 6, "part must be 1..6 or 0 for full")
    return STREAMS[(part - 1) * 11:part * 11] if part else STREAMS


def hash_text(s):
    return type(s) is str and re.fullmatch("[0-9a-f]{64}", s) is not None
