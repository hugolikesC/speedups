"""Independent checks for a checked nested query engine. Python 3.10+."""

import argparse
import gc
import importlib.machinery
import importlib.util
from pathlib import Path
import sys
import weakref


LIMIT = 10**18
HUGE = 2**1024


def compare(label, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((label, "expected plain tuple", len(expected)))
    for i, (a, b) in enumerate(zip(actual, expected)):
        if type(a) is not type(b) or a != b:
            raise AssertionError((label, i, "got", ascii(a)[:80], "wanted", ascii(b)[:80]))


class Checks:
    def __init__(self, make):
        self.make = make
        self.frames = self.answers = self.errors = 0

    def ok(self, label, engine, edits, requests, expected):
        previous = tuple(edits.items())
        actual = engine.apply(edits, requests)
        compare(label, actual, expected)
        if len(edits) != len(previous) or any(
                k is not a or v is not b
                for (k, v), (a, b) in zip(edits.items(), previous)):
            raise AssertionError((label, "edits mutated"))
        self.frames += 1
        self.answers += len(actual)
        return actual

    def reject(self, label, error, operation, *args):
        try:
            operation(*args)
        except error:
            self.errors += 1
            return
        except BaseException as exc:
            raise AssertionError((label, "expected", error, "got", type(exc))) from exc
        raise AssertionError((label, "missing", error))


class Cancel(BaseException):
    pass


def validation(c):
    class Number(int):
        pass

    class Row(tuple):
        pass

    class Edits(dict):
        pass

    def plain(q, read, ask):
        return read(q)

    initial = (0, -LIMIT, None, LIMIT)
    all_ids = tuple(range(4))
    c.ok("empty", c.make((), 0, plain), {}, (), ())
    e = c.make(initial, 4, plain)
    c.ok("extremes", e, {}, all_ids, initial)
    c.ok("pending", e, {0: b'pending'}, (), ())
    committed = (b'pending', *initial[1:])

    # A valid replacement precedes the bad item. It must never take effect.
    def invalid(label, edits, requests, error=TypeError):
        c.reject(label, error, e.apply, edits, requests)
        c.ok(label, e, {}, all_ids, committed)

    for args in [([], 0, plain), (Row(), 0, plain), ((), False, plain),
                 ((), Number(1), plain), ((), 0, None)]:
        c.reject("constructor", TypeError, c.make, *args)
    for n in (-1, -HUGE):
        c.reject("negative count", ValueError, c.make, (), n, plain)
    invalid("edits", Edits({2: 42}), ())
    invalid("edits", [], ())
    invalid("requests", {2: 42}, Row((0,)))
    invalid("requests", {2: 42}, [0])

    # Failures inside q=1 must propagate even though q=3 ignores its answer.
    def callback(label, action, error):
        def compute(q, read, ask):
            if q == 1:
                return action(read, ask) if read(2) else ask(0)
            if q == 3:
                ask(1)
                return read(1)
            return read(q)

        obj = c.make(initial, 4, compute)
        c.ok(label, obj, {}, (2, 3), (None, -LIMIT))
        c.reject(label, error, obj.apply, {0: b'new', 2: 1}, (0, 2, 3))
        c.ok(label, obj, {}, (2, 0), (1, b'new'))
        c.ok(label, obj, {2: 0}, (3, 1), (-LIMIT, b'new'))

    for value in (False, Number(2), 1.0, [], (), bytearray(b'x'), ...,
                  type("Text", (str,), {})(), type("Blob", (bytes,), {})(),
                  -LIMIT - 1, LIMIT + 1, HUGE, -HUGE):
        error = ValueError if type(value) is int else TypeError
        label = "scalar", ascii(value)[:40]
        c.reject(label, error, c.make, (1, value), 2, plain)
        invalid(label, {2: 42, 0: value}, (), error)
        callback(label, lambda r, a: value, error)
    for key in (False, Number(0), 0.0, '0', b'0', None, -1, 4, HUGE, -HUGE):
        error = IndexError if type(key) is int else TypeError
        label = "index", ascii(key)[:40]
        invalid(label, {2: 42, key: 7}, (), error)
        invalid(label, {2: 42}, (1, 0, key), error)
        callback(("read", label), lambda r, a: r(key), error)
        callback(("ask", label), lambda r, a: a(key), error)
    for key in (1, 2):
        callback(("child order", key), lambda r, a: a(key), ValueError)


def depth(c):
    # q=23 spans 24 levels. q=24 adds one too many unless the shortcut is live.
    # q=25 and q=27 have two children. Only one determines the actual height.
    def chain(q, read, ask):
        if q == 0:
            return read(0)
        if q <= 24:
            return ask(0 if q == 11 and read(1) else q - 1)
        if q == 25:
            ask(22)
            return ask(0)
        if q == 27:
            ask(0)
            return ask(22)
        if q in (26, 28):
            return ask(q - 1)
        return read(q - 27)

    fillers = tuple(range(29, 45))
    for anchor in range(24):
        for broad in (False, True):
            label = "depth", anchor, broad
            e = c.make((0,) * 18, 45, chain)
            c.ok(label, e, {}, fillers + (anchor,), (0,) * 17)
            if broad:
                c.ok(label, e, dict.fromkeys(range(2, 18), 1), fillers, (1,) * 16)
            c.reject(label, ValueError, e.apply, {}, (24,))
            if anchor == 23:
                c.ok(label, e, {1: 1}, (24, 23, 24), (0, 0, 0))
                c.ok(label, e, {1: 0}, (), ())
                c.reject(label, ValueError, e.apply, {}, (23, 24))
    for q in (24, 26, 28):
        e = c.make((0,) * 18, 45, chain)
        c.reject(("cold", q), ValueError, e.apply, {}, (q,))
        c.ok(("tall", q), e, {}, (q - 1,), (0,))
        c.reject(("cached", q), ValueError, e.apply, {}, (q,))


def failures(c):
    # The fault can follow several completed answers and partial nested work.
    # The dormant question 19 must see the newly selected input on retry.
    owner = []

    def compute(q, read, ask):
        if q < 16:
            return read(q)
        if q == 16:
            return ask(read(16))
        if q == 17:
            answer = ask(16)
            mode = read(17)
            if mode == 1:
                raise Cancel
            if mode == 2:
                owner[0].clear()
            if mode == 3:
                owner[0].apply({}, ())
            return answer
        return ask(17) if q == 18 else ask(16)

    for mode in (1, 2, 3):
        error = Cancel if mode == 1 else RuntimeError
        for width in (0, 14):
            for position in (0, 2, 4):
                label = "recovery", mode, width, position
                e = c.make((0,) * 18, 20, compute)
                owner[:] = [e]
                c.ok(label, e, {}, tuple(range(20)), (0,) * 20)
                c.ok(label, e, {16: 1}, (), ())
                edits = {q: q for q in range(2, width + 2)}
                edits.update({1: 'new', 17: mode})
                roots = (0, 16, 2, 1)
                roots = roots[:position] + (18,) + roots[position:]
                c.reject(label, error, e.apply, edits, roots)
                c.reject(label, error, e.apply, {}, (18,))
                c.ok(label, e, {}, (19, 2), ('new', 2 if width else 0))
                c.ok(label, e, {17: 0, 1: b'new'}, (18, 19), (b'new', b'new'))
                e.clear()
                e.clear()
                c.ok(label, e, {16: 0}, (19, 18, 16), (0, 0, 0))
                owner.clear()


def large_ids(c):
    # Questions and inputs have independent ranges. These question IDs
    # also extend past the usual cached-integer range.
    def compute(q, read, ask):
        if type(q) is not int:
            raise AssertionError("expected plain integer question")
        return ask(read(2)) if q == 2048 else read(q % 2)

    e = c.make((None, b'x', 0), 2049, compute)
    for key in (255, 256, 257, 1023, 1024, 1025, 2047):
        value = b'x' if key % 2 else None
        c.ok(("id", key), e, {2: key}, (2048, key, 2048), (value,) * 3)
    c.reject("input bound", IndexError, e.apply, {3: 1}, ())
    c.reject("child bound", IndexError, e.apply, {2: 2049}, (2048,))
    c.ok("restore driver", e, {2: 257}, (2048,), (b'x',))


def changes(c):
    # Direct table projection is the oracle. The engine sees only read and ask.
    slots = (0, 1024, 2048, 3072, 4096, 1, 1025, 4097, *range(2, 34),
             63, 64, 65, 127, 128, 255, 256, 511, 512, 1023, 2047)
    n, driver = len(slots), 1022
    full = (*range(n + 4), n + 3, 0, n + 2)
    focus = (n + 3, n + 1, n + 2, n + 3)

    def compute(q, read, ask):
        if q < n:
            return read(slots[q])
        if q == n:
            return read(driver)
        if q == n + 1:
            return ask(ask(n))
        if q == n + 2:
            first = ask(n + 1)
            return ask((ask(n) + (2 if type(first) is bytes else 1)) % n)
        return ask(n + 1) if ask(n + 2) is None else ask(n + 2)

    state = [None] * (max(slots) + 1)
    state[driver] = 0
    e = c.make(tuple(state), n + 4, compute)
    edits, held = {}, []

    def step(changes, requests):
        label = "mixed", len(held)
        edits.update(changes)
        for i, v in edits.items():
            state[i] = v
        raw = tuple(state[i] for i in slots)
        k = state[driver]
        first = raw[k]
        second = raw[(k + (2 if type(first) is bytes else 1)) % n]
        table = (*raw, k, first, second, first if second is None else second)
        expected = tuple(table[i] for i in requests)
        answer = c.ok(label, e, edits, requests, expected)
        edits.clear()
        held.append((label, answer, expected))

    blob = bytes(range(256)) * 257
    text = '\0\ud800\U00010400\u0301' * 8193
    values = (None, b'', '', 'x', b'x', -1, -LIMIT, LIMIT, blob, text)
    step({}, full)
    step(dict.fromkeys(slots[8:], 9), full)
    step({1024: blob, driver: 1}, ())
    step({3072: text, 2048: 'x'}, focus)
    step({1024: bytes(bytearray(blob)), 3072: text[:-1] + 'z'}, full)
    step({1024: blob[:-1] + b'x', 1: b'x'}, focus)
    for t in range(56):
        batch = {i: values[(j + t) % len(values)] for j, i in enumerate(slots)}
        batch[driver] = (7 * t) % n
        step(batch, () if t % 7 == 0 else full)
    for t in range(40):
        step({slots[t]: values[t % len(values)]}, (0,) if t % 2 else ())
    for k in range(n):
        step({driver: k}, focus)
        step({slots[k]: values[(k + 3) % len(values)]}, focus)
    step({}, full)
    del e
    for saved in held:
        compare(*saved)


class Probe:
    __hash__ = None
    calls = 0

    def __bool__(self):
        return False

    def __call__(self, q, read, ask):
        self.calls += 1
        if q < 8:
            return read(q)
        value = ask(0)
        if ask(7) == -1:
            raise Cancel
        return value


def lifetimes(c):
    # Dropping an engine must release an acyclic callable. No engine weakref
    # support is needed. Hold an old reply independently across destruction.
    enabled = gc.isenabled()
    gc.disable()
    markers = []
    prompt = balanced = 0
    try:
        for j in range(32):
            probe = Probe()
            marker = weakref.ref(probe)
            markers.append(marker)
            payload = bytes([j]) * 16384
            before = sys.getrefcount(payload)
            e = c.make((payload,) + (0,) * 7, 9, probe)
            del probe
            label = "release", j
            saved = c.ok(label, e, {}, (8, 0), (payload, payload))
            if j % 4:
                c.ok(label, e, dict.fromkeys(range(1, 8), 1), (8,), (payload,))
            if j % 4 == 2:
                e.clear()
                calls = marker().calls
                c.ok(label, e, {}, (8,), (payload,))
                if marker().calls == calls:
                    raise AssertionError((label, "cache survived clear"))
            if j % 4 == 3:
                c.reject(label, Cancel, e.apply, {7: -1}, (8,))
            if marker() is None:
                raise AssertionError((label, "lost callable while engine is live"))
            del e
            prompt += marker() is None
            compare(label, saved, (payload, payload))
            del saved
            balanced += sys.getrefcount(payload) == before
        if prompt < len(markers):
            gc.collect()
        retained = sum(m() is not None for m in markers)
    finally:
        if enabled:
            gc.enable()
    if retained:
        raise AssertionError(("callbacks retained after collection", retained))
    return prompt, balanced, len(markers)


def check(make):
    c = Checks(make)
    validation(c)
    depth(c)
    failures(c)
    large_ids(c)
    changes(c)
    release = lifetimes(c)
    return c.frames, c.answers, c.errors, *release


def load(path, reference):
    name = "_audit_nested" if reference else "_fastqueries"
    path = path.resolve(strict=True)
    if reference:
        if path.suffix != ".py":
            raise ValueError("expected the trusted nested.py source")
    elif not path.name.endswith(tuple(importlib.machinery.EXTENSION_SUFFIXES)):
        raise ValueError("expected a trusted _fastqueries extension for this Python")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("cannot load the specified module")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod.NestedQueries if reference else mod.make


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--module", type=Path, help="trusted _fastqueries extension path")
    group.add_argument("--reference", type=Path, nargs="?", metavar="FILE",
                       const=Path(__file__).resolve().parent / "../../../../speedups/nested.py",
                       help="checked Python package source, optionally at FILE")
    args = parser.parse_args()
    make = load(args.reference or args.module, args.reference is not None)
    frames, answers, errors, prompt, balanced, total = check(make)
    print(f"{frames} frames, {answers} scalar answers, {errors} expected exceptions.")
    print(f"{prompt}/{total} callbacks released before cyclic collection, none retained.")
    print(f"{balanced}/{total} payload reference counts immediately back to baseline.")


if __name__ == "__main__":
    main()
