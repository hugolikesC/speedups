"""Check both stages of a first batch from trusted sources or an installed wheel.

Use --installed in a fresh wheel environment. On a checkout, --native
explicitly builds a temporary extension. No elapsed times are collected.
"""
import argparse
from base64 import urlsafe_b64encode
from hashlib import sha256
from importlib import import_module, metadata
from importlib.machinery import EXTENSION_SUFFIXES
from importlib.util import find_spec
from itertools import product
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
from types import BuiltinFunctionType


def need(condition, message):
    if not condition:
        raise ValueError(message)


def installed():
    """Check wheel RECORD for package sources and the optional extension."""
    distribution = metadata.distribution("speedups-lab")
    folder = Path(distribution.locate_file("speedups")).resolve()
    names, binaries = set(), []
    for entry in distribution.files or ():
        if entry.parent.as_posix() != "speedups" or entry.suffix == ".pyc":
            continue
        path = Path(entry.locate()).resolve()
        need(path.parent == folder and entry.hash and entry.hash.mode == "sha256" and
             entry.name not in names, "unexpected installed file " + entry.name)
        data = path.read_bytes()
        key = urlsafe_b64encode(sha256(data).digest()).decode("ascii").rstrip("=")
        need(entry.hash.value == key and entry.size == len(data), "RECORD differs at " + entry.name)
        names.add(entry.name)
        if entry.name.startswith("_fused."):
            need(entry.name in {"_fused" + suffix for suffix in EXTENSION_SUFFIXES},
                 "unrecognized native engine filename")
            binaries.append(path)
    need({"__init__.py", "first.py", "accelerator.py", "fused.c"} <= names and len(binaries) <= 1,
         "install a regular speedups-lab wheel in a fresh environment")
    return folder, binaries[0] if binaries else None


def package(options, scratch):
    if options.installed:
        folder, binary = installed()
        need(not options.native or binary, "installed wheel has no bundled engine")
    else:
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root))
        folder, binary = root / "speedups", None
    import speedups
    from speedups import first
    from speedups.accelerator import Accelerator
    for name in ("speedups", "speedups.first", "speedups.accelerator"):
        need(Path(sys.modules[name].__file__).resolve().parent == folder, "wrong import " + name)
    need("speedups._fused" not in sys.modules, "expected a fresh process and lazy loading")
    if options.installed:
        spec = find_spec("speedups._fused")
        need((spec is None and binary is None) or
             (spec and spec.origin and Path(spec.origin).resolve() == binary),
             "installed extension differs from RECORD")
    if options.native and not options.installed:
        from speedups.fastprogram import build
        binary = build(scratch)
    core = None
    if binary:
        if not options.installed:
            speedups.__path__.insert(0, str(binary.parent))
        try:
            core = import_module("speedups._fused")
        finally:
            if not options.installed:
                speedups.__path__.pop(0)
        need(Path(core.__file__).resolve() == binary and
             all(type(getattr(core, n)) is BuiltinFunctionType for n in ("map_once", "map_stages", "first")),
             "unexpected native engine")
    return first, Accelerator, core


def forbidden(*args, **kwargs):
    raise AssertionError("unexpected callback or user value operation")


class Trap(type):
    __eq__ = __hash__ = forbidden


class Opaque(metaclass=Trap):
    __slots__ = ()
    __eq__ = __hash__ = __repr__ = __bool__ = forbidden


class Number(int):
    __eq__ = __hash__ = __int__ = __index__ = forbidden


class Text(str):
    __eq__ = __hash__ = __len__ = forbidden


class Binary(bytes):
    __eq__ = __hash__ = __len__ = forbidden


class Batch(tuple):
    __iter__ = __getitem__ = __len__ = forbidden


def same(a, b):
    if a is b:
        return True
    t = type(a)
    if t is not type(b):
        return False
    if t is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if t is float:
        return a.hex() == b.hex()
    return (t is int or t is str or t is bytes) and a == b


def identify(key):
    t = type(key)
    if t is int or t is bool or t is float or t is str or t is bytes:
        return (t.__name__, key)
    return t.__name__


def batches():
    rng = Random(51443983)
    conversions = (int, str, lambda x: str(x).encode("ascii"))
    for raw_type, mid_type in product(conversions, repeat=2):
        for n in (0, 1, 16, 65, 1025, 4097):
            numbers = list(range(n))
            rng.shuffle(numbers)
            items = tuple(map(raw_type, numbers))
            for classes in (max(1, n), max(1, n // 16)):
                def prepare(x, make=mid_type, count=classes):
                    return make(int(x) % count)

                yield prepare, lambda x: (int(x) * 37 - 4, x), items

    atoms = (1, True, -0.0, 0.0, "same", b"same", Number(1), Opaque())
    for triple in product(atoms, repeat=3):
        row = triple * 24
        yield lambda x: x, identify, row
        yield row.__getitem__, identify, tuple(range(len(row)))

    p = sys.hash_info.modulus
    keys = (-1, -2, 0, p, 3*p, -p, 1 << 5010, "\0\ud801", b"\0", "plain", b"plain",
            Text("plain"), Binary(b"plain"), (), (Opaque(),), None, Opaque())
    yield lambda x: x, identify, keys * 128
    yield lambda i: keys[i % len(keys)], identify, tuple(range(8193))
    yield lambda x: x, identify, (1,)*4096 + keys + (1,)*4096
    yield lambda x: x, lambda x: -x, (1, 1) + tuple(range(9000)) + tuple(range(300))
    yield lambda x: x % 5 if x >= 2048 else x, str, tuple(range(6144))
    answers = (Opaque(), None, False, (), 0, float("nan"), Ellipsis, NotImplemented)
    yield lambda x: x % len(answers), answers.__getitem__, tuple(range(4113))


def differential(call):
    jobs = positions = 0
    for prepare, finish, items in batches():
        expected = tuple(map(finish, map(prepare, items)))
        result = call(prepare, finish, items)
        need(same(result, expected), f"reply type, value or order in job {jobs}")
        jobs += 1
        positions += len(items)
    return jobs, positions


def sharing(call):
    """A hit may save work. Misses and eviction need not follow a specific schedule."""
    events = []

    def prepare(x):
        events.append(("p", x))
        return x % 4

    def finish(x):
        events.append(("f", x))
        return 100 + x

    counts = []
    for items in (tuple(range(2048)), tuple(range(16))*128):
        raw = set(items)
        for _ in range(2):
            events.clear()
            result = call(prepare=prepare, finish=finish, items=items)
            need(same(result, tuple(100 + x % 4 for x in items)), "stale job")
            seen, done = set(), set()
            p = f = 0
            for index, (phase, key) in enumerate(events):
                if phase == "p":
                    seen.add(key)
                    p += 1
                    if key % 4 not in done:
                        need(events[index+1:index+2] == [("f", key % 4)], "missing first finish")
                else:
                    need(index > 0 and events[index-1][0] == "p" and
                         events[index-1][1] % 4 == key, "finish without its prepare")
                    done.add(key)
                    f += 1
            need(seen == raw and done == set(range(4)) and f < p <= len(items), "stage reuse")
            if len(raw) == len(items):
                need([x for method, x in events if method == "p"] == list(items), "prepare order")
            else:
                need(p < len(items), "no reuse on repeating inputs")
            counts.append((p, f))
        need(same(call(prepare, str, items), tuple(str(i % 4) for i in items)), "stale callback")
    return counts


def raises(expected, call, *args):
    try:
        call(*args)
    except BaseException as exc:
        need(type(exc) is expected or (expected is ImportError and isinstance(exc, ImportError)),
             f"expected {expected.__name__}, got {type(exc).__name__}")
        if expected is ModuleNotFoundError:
            need(exc.name == "speedups._fused" and str(exc) == "callback dependency",
                 "callback import error was hidden")
        return
    raise ValueError("expected " + expected.__name__)


def errors(call):
    class End(StopIteration):
        pass

    for args in ((None, str, ()), (int, None, ()), (int, str, []), (int, str, Batch((1,)))):
        raises(TypeError, call, *args)
    need(call(forbidden, forbidden, ()) == (), "empty batch")
    count = 0
    for phase, exc, stop in product(("p", "f"), (StopIteration, End, ValueError, KeyboardInterrupt,
                                                ModuleNotFoundError), (0, 65, 4096)):
        steps = []

        def visit(kind, value):
            steps.append((kind, value))
            if kind == phase and value == stop:
                if exc is ModuleNotFoundError:
                    raise exc("callback dependency", name="speedups._fused")
                raise exc()
            return value

        expected = RuntimeError if issubclass(exc, StopIteration) else exc
        raises(expected, call, lambda x: visit("p", x), lambda x: visit("f", x), tuple(range(stop+2)))
        before = [(step, key) for key in range(stop) for step in ("p", "f")]
        before.append(("p", stop))
        if phase == "f":
            before.append(("f", stop))
        need(steps == before, "callback lookahead or skipped error")
        need(same(call(abs, str, (-3, -2)), ("3", "2")), "failure recovery")
        count += 1
    return count


def previous(unary, engine):
    items = ("abc", "xy", "abc") * 1400
    need(same(unary(len, items), (3, 2, 3)*1400), "one-stage reply")

    def stop(_):
        raise StopIteration

    raises(RuntimeError, unary, stop, (1,))
    job = ((("delta", 2),), (((), (2, 1, 2)), ((("delta", -3),), (2, 1, 2))))

    def score(x, read):
        return x + read("delta")

    need(same(engine.first_integers(score, abs, job), ((4, 3, 4), (1, 2, 1))), "integer reply")
    need(same(engine.first_integers(score, abs, job, k=2), ((0, 2), (1, 0))), "integer ranking")


def dispatch(call, core):
    """Check that the explicit native path actually enters the extension."""
    calls = []

    def observe(frame, event, obj):
        if event == "c_call" and obj is core.map_stages:
            calls.append(True)

    old = sys.getprofile()
    try:
        sys.setprofile(observe)
        answer = call(abs, str, (-1, 2))
    finally:
        sys.setprofile(old)
    need(same(answer, ("1", "2")) and calls == [True], "expected one native stage call")


def run(name, call, unary, engine):
    jobs, positions = differential(call)
    counts = sharing(call)
    failures = errors(call)
    previous(unary, engine)
    print(name, jobs, "direct comparisons,", positions, "positions,", failures, "callback failures")
    print("Prepare and finish counts on two distinct-input and two repeating jobs", counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--installed", action="store_true",
                        help="use a trusted installed wheel, checking any bundled engine")
    parser.add_argument("--native", action="store_true",
                        help="build in a source checkout or require the installed wheel's engine")
    options = parser.parse_args()
    with TemporaryDirectory() as directory:
        first, accelerator, core = package(options, Path(directory))
        run("Portable", first.map_stages, first.map_once, accelerator())
        if core is not None:
            dispatch(first.map_stages_bundled, core)
            run("Bundled", first.map_stages_bundled, first.map_bundled, accelerator.from_bundled())
        elif options.installed:
            raises(ImportError, first.map_stages_bundled, int, int, ())
            raises(ImportError, first.map_bundled, int, ())
            raises(ImportError, accelerator.from_bundled)
        print("Stage checks passed without timings")


if __name__ == "__main__":
    main()
