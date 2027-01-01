"""Measure a complete public calculation, with or without interpreter startup."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from shutil import copyfile
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from screen import ROOT, NAMES, examples, model, read
from speedups.rounded import _solve

METHODS = ("original", "selected")
GROUPS = ("established", "transfer", "fallback")
MODES = {"call": 15, "empty": 3, "prepared": 3}
CHILD = """import sys
sys.path.insert(0, sys.argv[1])
from speedups.rounded import rounded_query
source, *items = sys.stdin.buffer.read().decode("ascii").splitlines()
params = {}
for item in items:
    key, value = item.split()
    params[key] = int(value)
print(rounded_query(source, params))
"""


def inputs():
    for j, key in enumerate(NAMES):
        app = model.load("forms", key)
        params = app.generate(580321+j, 200000)
        source = app.SOURCE
        _, other, values = next(examples(key, 891003+j))
        for group, text, args in zip(GROUPS, (source, other, "("+source+")"), (params, values, params)):
            data = (text+"\n"+"".join(f"{k} {v}\n" for k, v in args.items())).encode("ascii")
            want = _solve(*read(text, args))
            tag = (group, key, sha256(data).hexdigest(), str(want))
            yield tag, (text, args, data, want)


def order(turn):
    rng = Random(8135781)
    items = list(inputs())
    for mode, count in MODES.items():
        shuffled = items[:]
        rng.shuffle(shuffled)
        jobs = []
        for tag, sample in shuffled:
            labels = []
            for _ in range(count):
                pair = list(METHODS)
                rng.shuffle(pair)
                labels.extend(pair)
            jobs.append(((mode, *tag), sample, labels))
        if turn == 2:
            jobs.reverse()
        for spec, sample, labels in jobs:
            yield spec, sample, labels if turn == 1 else labels[::-1]


def setup(folders, cache):
    # Prepare both paths for the original parser and for ordinary calls.
    for base in folders.values():
        for text in ("sum(x//2 for x in range(n))", "(sum(x//2 for x in range(n)))"):
            out = run([sys.executable, "-IS", "-bb", "-X", "pycache_prefix="+str(cache),
                       "-c", CHILD, str(base)], input=(text+"\nn 10\n").encode("ascii"),
                      check=True, stdout=PIPE, stderr=PIPE)
            assert out.stdout == b"20\n" and not out.stderr
    assert len(list(cache.rglob("rounded.*.pyc"))) == 2


def queries(folders):
    # Each callback owns a distinct set of module globals. Force both deferred
    # imports before timing. A relative import inside the public call must resolve
    # to that callback's own copy, so load each package under a distinct name.
    import importlib.util
    calls = {}
    for key, base in folders.items():
        path = base/"speedups"
        name = "bench_"+key
        spec = importlib.util.spec_from_file_location(name, path/"__init__.py")
        package = importlib.util.module_from_spec(spec)
        sys.modules[name] = package
        spec.loader.exec_module(package)
        fn = importlib.import_module(name+".rounded").rounded_query
        for text in ("sum(x//2 for x in range(n))", "(sum(x//2 for x in range(n)))"):
            assert fn(text, {"n": 10}) == 20
        calls[key] = fn
    return calls


def record(turn, original, selected, dest):
    assert sys.flags.dont_write_bytecode and __debug__
    with TemporaryDirectory() as root:
        work = Path(root)
        folders = {key: work/str(i) for i, key in enumerate(METHODS)}
        libraries = {}
        for label, src in zip(METHODS, (original, selected)):
            destdir = folders[label]/"speedups"
            destdir.mkdir(parents=True)
            hashes = {}
            for file in sorted((src/"speedups").glob("*.py")):
                copyfile(file, destdir/file.name)
                hashes[file.name] = sha256(file.read_bytes()).hexdigest()
            assert "rounded.py" in hashes
            libraries[label] = hashes
        caches = {k: work/k for k in ("empty", "prepared")}
        for cache in caches.values():
            cache.mkdir()
        setup(folders, caches["prepared"])
        calls = queries(folders)
        options = {mode: {k: [sys.executable, "-IBS", "-bb", "-X", "pycache_prefix="+str(prefix),
                        "-c", CHILD, str(folder)] for k, folder in folders.items()}
                   for mode, prefix in caches.items()}
        with dest.open("x", encoding="ascii") as f:
            print(json.dumps([turn, platform.python_version(), libraries]), file=f, flush=True)
            for tag, (text, params, data, want), labels in order(turn):
                times = []
                mode = tag[0]
                expected = (str(want)+"\n").encode("ascii")
                for label in labels:
                    if mode == "call":
                        calc = calls[label]
                        start = perf_counter_ns()
                        value = calc(text, params)
                        elapsed = perf_counter_ns()-start
                        assert value == want and type(value) is int
                    else:
                        command = options[mode][label]
                        start = perf_counter_ns()
                        result = run(command, input=data, stdout=PIPE, stderr=PIPE, check=True)
                        elapsed = perf_counter_ns()-start
                        assert result.stdout == expected and not result.stderr
                    times.append(elapsed)
                print(json.dumps([tag, labels, times], separators=(",", ":")), file=f, flush=True)
        assert not any(caches["empty"].iterdir())
    print("Verified all answers for pass", turn)


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--turn", choices=(1, 2), type=int, required=True)
    ap.add_argument("--original", type=Path, required=True)
    ap.add_argument("--selected", type=Path, default=ROOT)
    ap.add_argument("--dest", type=Path, required=True)
    opts = ap.parse_args()
    record(opts.turn, opts.original, opts.selected, opts.dest)
