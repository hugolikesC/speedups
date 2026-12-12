"""Trace the live cost of three checked query engines on fixed synthetic inputs."""

import argparse
from array import array
from collections import Counter
import gc
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tracemalloc
import weakref


HERE = Path(__file__).resolve().parent
METHODS = ("direct", "masked", "python")
STAGES = ("baseline", "constructed", "first_with_reply", "first_live", "edit_only",
          "refreshed", "cleared", "rebuilt", "released", "after_gc")
CHECKPOINTS = ("constructed", "first_live", "cleared", "released")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def packed(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def sha(obj):
    return sha256(packed(obj)).hexdigest()


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def design(quick):
    return (512, (64, 1024)) if quick else (8192, (64, 256, 1024, 4096))


def case(width, count, sparse, owned):
    lanes = count // 4
    initial = tuple(range(1_000_000, 1_000_000 + width))
    changed = (5_000_000,) + initial[1:]
    edits = {0: changed[0]}
    step = lanes // 32 if sparse else 1
    # Vary the offset within bins. Fixed stride 64 would reuse the same
    # four input cells for every sparse root at the smallest full width.
    selected = tuple(i * step + i % step for i in range(lanes // step))
    roots = tuple(3 * lanes + i for i in selected)

    def compute(q, read, ask):
        layer, lane = divmod(q, lanes)
        local = read((37 * lane + 17 * layer) % width)
        if layer:
            local = max(local, ask(q - lanes))
        return local + 1 if owned else local

    def reference(values):
        # Level j contributes to the max after 4 - j additions in owned mode.
        return tuple(max(values[(37 * i + 17 * j) % width] + (4 - j if owned else 0)
                         for j in range(4)) for i in selected)

    return (initial, count, compute), roots, edits, reference(initial), reference(changed)


def preflight(make, init, roots, edit, before, after):
    engine = make(*init)
    marker = weakref.ref(engine)
    saved = engine.apply({}, roots)
    empty = engine.apply(edit, ())
    fresh = engine.apply({}, roots)
    engine.clear()
    rebuilt = engine.apply({}, roots)
    del engine
    require(marker() is None, "acyclic instance still alive")
    for actual, expected in ((saved, before), (empty, ()), (fresh, after), (rebuilt, after)):
        require(type(actual) is tuple and actual == expected
                and all(type(x) is int for x in actual), "wrong answers or types")


def measure(make, init, roots, edit, before, after):
    preflight(make, init, roots, edit, before, after)
    memory = tracemalloc.get_traced_memory
    current = array("q", [0]) * len(STAGES)
    peak = array("q", [0]) * len(STAGES)
    unchanged = {}
    gc.collect()
    tracemalloc.start(1)
    try:
        # Preallocated numeric arrays keep checkpoint records out of live totals.
        current[0], peak[0] = memory()
        engine = make(*init)
        current[1], peak[1] = memory()
        reply = engine.apply(unchanged, roots)
        current[2], peak[2] = memory()
        require(reply == before, "initial output")
        del reply
        current[3], peak[3] = memory()
        require(engine.apply(edit, ()) == (), "empty output")
        current[4], peak[4] = memory()
        require(engine.apply(unchanged, roots) == after, "refresh output")
        current[5], peak[5] = memory()
        engine.clear()
        current[6], peak[6] = memory()
        require(engine.apply(unchanged, roots) == after, "rebuilt output")
        current[7], peak[7] = memory()
        del engine
        current[8], peak[8] = memory()
        gc.collect()
        current[9], peak[9] = memory()
    finally:
        tracemalloc.stop()
    return dict(current_bytes=dict(zip(STAGES, current)), peak_first_bytes=peak[2],
                peak_through_release_bytes=peak[8], answers_sha256=sha([before, after]),
                reply_sizeof=sys.getsizeof(before), acyclic_release=True)


def expected_blocks(method, width, count):
    ptr, index = struct.calcsize("P"), struct.calcsize("n")
    if method == "direct":
        return dict(inputs=width * ptr, memo=count * ptr, live=count * index, heights=count)
    if method == "masked":
        words = min(16, (width + 63) // 64)
        stride = struct.calcsize("@PPQI0Q") + words * 8
        return dict(inputs=width * ptr, table=count * stride, last=words * 64 * 8)
    return dict(inputs=width * ptr, answers=count * ptr, masks=count * ptr,
                owner=count * ptr,
                height_storage=sys.getsizeof(bytearray(count)) - sys.getsizeof(bytearray()))


def block_probe(make, method, width, count, nested):
    """Independent sparse runs. No snapshot objects enter the main trace."""
    init, roots, _, _, _ = case(width, count, True, False)
    sizes = expected_blocks(method, width, count)
    source = str(nested if method == "python" else Path(__file__).resolve())
    observed = {}
    for stage in CHECKPOINTS:
        gc.collect()
        tracemalloc.start(1)
        try:
            engine = make(*init)
            if stage != "constructed":
                engine.apply({}, roots)
            if stage == "cleared":
                engine.clear()
            if stage == "released":
                del engine
            snapshot = tracemalloc.take_snapshot()
        finally:
            tracemalloc.stop()
        if stage != "released":
            del engine
        hist = Counter(t.size for t in snapshot.traces
                       if t.domain == 0 and t.traceback[0].filename == source)
        observed[stage] = {str(n): hist[n] for n in set(sizes.values())}
        del snapshot
    return dict(width=width, requested_bytes=sizes, observed_blocks=observed)


def load_factory(method, root, path):
    if method == "python":
        sys.path.insert(0, str(root))
        from speedups import nested
        require(Path(nested.__file__).resolve() == root / "speedups/nested.py", "wrong module")
        return nested.NestedQueries
    spec = spec_from_file_location("_fastqueries", path)
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    require(Path(module.__file__).resolve() == path, "wrong native module")
    return module.make


def worker(method, root, binary, quick):
    make = load_factory(method, root, binary)
    count, widths = design(quick)
    require(not tracemalloc.is_tracing(), "start in an untraced interpreter")
    gc.disable()
    trials, blocks = [], []
    for width in widths:
        for sparse in (True, False):
            for owned in (False, True):
                fixture = case(width, count, sparse, owned)
                result = measure(make, *fixture)
                trials.append(dict(width=width, roots=len(fixture[1]),
                                   payload="computed" if owned else "borrowed", **result))
                del fixture
        blocks.append(block_probe(make, method, width, count, root / "speedups/nested.py"))
    return dict(trials=trials, blocks=blocks)


def collect(root, direct, masked, quick):
    require(sys.implementation.name == "cpython", "requires CPython")
    sources = {
        "python": root / "speedups/nested.py",
        "direct": root / "benchmarks/requests/native/direct/queries.c",
        "masked": root / "benchmarks/requests/native/masked/queries.c",
        "probe": Path(__file__).resolve(),
    }
    binaries = {"direct": file_hash(direct), "masked": file_hash(masked)}
    require(binaries["direct"] != binaries["masked"], "supply distinct native builds")
    count, widths = design(quick)
    record = dict(schema="nested-memory-v1", mode="quick" if quick else "full",
                  python=platform.python_version(), system=platform.system(),
                  machine=platform.machine(), pointer_bytes=struct.calcsize("P"),
                  index_bytes=struct.calcsize("n"), cell_header_bytes=struct.calcsize("@PPQI0Q"),
                  count=count, widths=list(widths), binaries=binaries,
                  sources={k: file_hash(p) for k, p in sources.items()}, methods={})
    for method in METHODS:
        cmd = [sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()),
               "--root", str(root), "--direct", str(direct), "--masked", str(masked),
               "--worker", method]
        if quick:
            cmd.append("--quick")
        record["methods"][method] = json.loads(subprocess.check_output(cmd))
    record["sha256"] = sha(record)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--direct", required=True, type=Path, help="trusted direct _fastqueries file")
    parser.add_argument("--masked", required=True, type=Path, help="trusted masked _fastqueries file")
    parser.add_argument("--root", type=Path, help="repository root")
    parser.add_argument("--quick", action="store_true", help="smaller smoke run only")
    parser.add_argument("--worker", choices=METHODS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    repo = (args.root or HERE / "../../../..").resolve(strict=True)
    direct = args.direct.resolve(strict=True)
    masked = args.masked.resolve(strict=True)
    if args.worker:
        binary = {"direct": direct, "masked": masked, "python": None}[args.worker]
        report = worker(args.worker, repo, binary, args.quick)
    else:
        report = collect(repo, direct, masked, args.quick)
    print(packed(report).decode("ascii"))
