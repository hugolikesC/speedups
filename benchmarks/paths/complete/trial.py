"""Check complete Markdown page passes with four resolvers and two regex compilers."""
import argparse
import gc
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sys
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT)]
import controls
import fixtures as f
from fixtures import require

FORMAT = "complete-pages-1"
SEED = "280173"
CASES = tuple(f.HISTORY)
RESOLVERS = ("Normal", "Memo", "Prefix", "Index")
PATTERNS = ("Original", "Guarded")
METHODS = tuple(f"{r}/{p}" for r in RESOLVERS for p in PATTERNS)
SOURCES = ("PLAN.md", "check.py", "tables.py", "trial.py", "../fixtures.py", "../controls.py",
           "../../../speedups/pathindex.py", "../../../speedups/guarded.py",
           "../../../speedups/__init__.py")
ORIGINAL = r"(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)"
SUFFIX = r"([^#()\s]*)(?:#[^)]*)?\)"


def original():
    return re.compile(ORIGINAL)


def variants(guarded=None):
    from speedups.pathindex import PathIndex
    if guarded is None:
        from speedups.guarded import compile_guarded
        guarded = compile_guarded

    def guarded_pattern():
        return guarded("](", "!", SUFFIX)

    def index(root):
        return PathIndex(root).contains

    make = dict(Normal=controls.normal, Memo=controls.memo, Prefix=controls.prefix, Index=index)
    regex = dict(Original=original, Guarded=guarded_pattern)
    return {f"{r}/{p}": (make[r], regex[p]) for r in RESOLVERS for p in PATTERNS}


def schedule(case):
    def key(label, item):
        return f.digest([FORMAT, case, label, item])

    warm = sorted(METHODS, key=lambda name: key("warm", name))
    labels = sorted(METHODS, key=lambda name: key("names", name))
    rows = [[labels[(i+j) % 8] for j in (0, 1, 7, 2, 6, 3, 5, 4)] for i in range(8)]
    return [warm, *sorted(rows, key=lambda row: key("round", row))]


def pages(root_text, make, compile_pattern):
    """Timed task. Keep all page and answer identities live through the stop."""
    root = Path(root_text)
    resolve = make(root)
    regex = compile_pattern()
    pages_seen, targets = [], []
    for page in f.pages(root):
        pages_seen.append(page)
        text = page.read_text(encoding="utf-8")
        for label in regex.findall(text):
            if not label or ":" in label:
                continue
            base = page.parent
            decoded = unquote(label)
            targets.append((page, label, base, decoded, resolve(base, decoded)))
    return tuple(pages_seen), tuple(targets)


def compare(actual, expected):
    require(type(actual) is tuple and len(actual) == 2 and
            all(type(part) is tuple for part in actual), "page result structure")
    for row in actual[1]:
        require(type(row) is tuple and len(row) == 5 and type(row[1]) is type(row[3]) is str
                and type(row[4]) is bool, "label, target or Boolean type")
    require(actual == expected, "changed pages, labels, bases, decoded targets or answers")


def reference(case, root):
    """Use the enrolled extractor and canonical resolve/exists oracle outside the clock."""
    pairs, meta, answers = f.describe(case, root)
    require(f.digest(meta) == f.EXPECTED[case], "old tree, link or answer digest differs")
    all_pages = tuple(f.pages(root))
    targets = tuple((*request, found) for request, found in zip(f.links(root), answers, strict=True))
    require(len(all_pages) == meta["pages"] and tuple(r[2:4] for r in targets) == pairs
            and all(type(ok) is bool for ok in answers), "reference sequence disagreement")
    labels = sha256()
    for page, label, _, decoded, _ in targets:
        record = [page.relative_to(root).as_posix(), label, decoded]
        labels.update(json.dumps(record, ensure_ascii=True).encode("ascii") + b"\n")
    require(labels.hexdigest() == meta["labels"] and
            sha256(bytes(answers)).hexdigest() == meta["answers"], "link or answer order")
    if case in f.HISTORY:
        require(all(answers), "historical target missing")
    info = dict(metadata=meta, page_order=f.digest([p.relative_to(root).as_posix() for p in all_pages]))
    return info, (all_pages, targets)


def run(repo, methods, tick=None):
    require(tuple(methods) == METHODS, "unexpected methods")
    cases = {}
    for case in CASES:
        with f.fixture(case, repo) as root:
            info, expected = reference(case, root)
            root_text = str(root)
            rows = []
            gc.collect()
            orders = schedule(case)
            for order in orders if tick is not None else orders[:1]:
                row = []
                for name in order:
                    make, compile_pattern = methods[name]
                    gc.collect(0)
                    re.purge()
                    if tick is not None:
                        start = tick()
                    answer = pages(root_text, make, compile_pattern)
                    if tick is not None:
                        elapsed = tick() - start
                        require(type(elapsed) is int and 0 < elapsed < 2**63, "clock")
                        row.append([name, elapsed])
                    compare(answer, expected)
                    del answer
                if tick is not None:
                    rows.append(row)
            require(reference(case, root) == (info, expected), "fixture changed during trial")
            cases[case] = dict(**info, components=len(root.parts)-1,
                               root_bytes=len(os.fsencode(root)), rounds=rows)
    return cases


def manifest():
    pins = {}
    for name in SOURCES:
        path = (HERE / name).resolve()
        pins[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return dict(format=FORMAT, sources=pins, seed=SEED, methods=list(METHODS),
                cases={name: f.EXPECTED[name] for name in CASES})


def encode(body):
    return (json.dumps(dict(body=body, sha256=f.digest(body)), separators=(",", ":"),
                       sort_keys=True, allow_nan=False) + "\n").encode("ascii")


def read(path):
    raw = path.read_bytes()
    body = json.loads(raw)["body"]
    require(raw == encode(body), "changed record, duplicate key or checksum")
    return body


def save(path, body):
    with path.open("xb") as stream:
        stream.write(encode(body))
    print(path.name, f.digest(body))


def lock():
    frozen = read(HERE / "sources.json")
    require(encode(frozen) == encode(manifest()), "changed source or fixture enrollment")
    return f.digest(frozen)


def runtime():
    require(sys.implementation.name == "cpython" and sys.dont_write_bytecode and
            sys.flags.no_site and not sys.flags.ignore_environment and gc.isenabled() and
            os.environ.get("PYTHONHASHSEED") == SEED and
            getattr(sys, "_is_gil_enabled", lambda: True)(),
            "use regular CPython with GC and PYTHONHASHSEED=280173, -B and -S")
    return dict(python=platform.python_version(), os=platform.system(), arch=platform.machine(),
                hashseed=SEED)


def version(env):
    require(type(env) is dict and set(env) == {"python", "os", "arch", "hashseed"}
            and re.fullmatch(r"3\.(13|15)\.\d+", env["python"]) and env["hashseed"] == SEED
            and all(type(v) is str and re.fullmatch("[A-Za-z0-9_.-]+", v) for v in env.values()),
            "runtime metadata")
    return env["python"].rsplit(".", 1)[0]


def verify(data, frozen):
    require(set(data) == {"format", "lock", "runtime", "cases"} and data["format"] == FORMAT
            and data["lock"] == frozen and set(data["cases"]) == set(CASES), "header")
    version(data["runtime"])
    for name in CASES:
        row = data["cases"][name]
        require(set(row) == {"metadata", "page_order", "components", "root_bytes", "rounds"}
                and f.digest(row["metadata"]) == f.EXPECTED[name]
                and re.fullmatch("[a-f0-9]{64}", row["page_order"])
                and all(type(row[x]) is int and row[x] > 0 for x in ("components", "root_bytes")),
                "input record " + name)
        for planned, observed in zip(schedule(name), row["rounds"], strict=True):
            for method, value in zip(planned, observed, strict=True):
                require(type(value) is list and len(value) == 2 and value[0] == method and
                        type(value[1]) is int and 0 < value[1] < 2**63, "method order or duration")
    return data


def replay(data, observed):
    for name in CASES:
        for key in ("metadata", "page_order"):
            require(observed[name][key] == data["cases"][name][key], "replay " + name)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = p.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "check", "measure"):
        mode.add_argument("--" + name, action="store_true")
    for name in ("verify", "replay"):
        mode.add_argument("--" + name, type=Path, nargs="+")
    p.add_argument("--out", type=Path)
    p.add_argument("--repo", type=Path, default=ROOT)
    args = p.parse_args()
    if not __debug__ or bool(args.out) != args.measure:
        p.error("enable checks, --out only for --measure")
    if args.freeze:
        save(HERE / "sources.json", manifest())
        return
    frozen = lock()
    if args.measure:
        from time import perf_counter_ns
        require(not args.out.exists() and not args.out.is_symlink() and args.out.parent.is_dir(),
                "choose a new output in an existing directory")
        env = runtime()
        version(env)
        data = dict(format=FORMAT, lock=frozen, runtime=env,
                    cases=run(args.repo, variants(), perf_counter_ns))
        require(lock() == frozen, "changed inputs")
        save(args.out, verify(data, frozen))
    elif args.check:
        for name, item in run(args.repo, variants()).items():
            meta = item["metadata"]
            print(name, meta["pages"], "pages", meta["links"], "links", f.digest(meta))
    else:
        observed = run(args.repo, variants()) if args.replay else None
        for path in args.verify or args.replay:
            body = verify(read(path), frozen)
            if observed is None:
                observed = body["cases"]
            else:
                replay(body, observed)
            print(path.name, "verified", f.digest(body))
    require(lock() == frozen, "changed inputs")


if __name__ == "__main__":
    main()
