"""Check both backends in an isolated copy with the release regression tests."""
from __future__ import annotations

import argparse
from functools import partial
from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from pathlib import Path
from random import Random
from shutil import copyfile
from struct import pack, unpack
import sys
from tempfile import TemporaryDirectory
import unittest


def typed(v):
    kind = type(v)
    if kind is tuple:
        return kind, tuple(typed(x) for x in v)
    if kind is float:
        return kind, pack("<d", v)
    if kind is complex:
        return kind, pack("<dd", v.real, v.imag)
    return kind, v


def expect(error, fn, *args):
    try:
        fn(*args)
    except error as e:
        if error is RuntimeError and isinstance(e.__cause__, StopIteration):
            assert str(e) == "callback raised StopIteration"
    else:
        raise AssertionError((error, fn, args[:2]))


def numeric(make):
    def real(u):
        return unpack("<d", u.to_bytes(8, "little"))[0]

    specials = (0, 1, 1 << 63, (1 << 63) + 1, 0x7ff0000000000000,
                0xfff0000000000000, 0x7ff0000000000001, 0x7ff8000000000002,
                0xfff8000000000002, 0x7ff8000000000003)
    forms = tuple(real(u) for u in specials)
    values = ((None, 0, False, 1, True, 1 << 700, -(1 << 850), "q", b"q", "\ud812", ())
              + forms + tuple(complex(x, y) for x in forms for y in forms[:3]))
    values += tuple((x, (0, True, -0.0)) for x in values)
    engine = make(lambda x: (x,), add, (), capacity=512)
    rows = values * 3
    old = engine.apply(rows)
    assert typed(old) == typed(rows)
    assert engine.stats.projected == len(values)
    for i, x in enumerate(values):
        rows = rows[:i] + (values[-1 - i],) + rows[i + 1:]
        if i % 2:
            out = engine.edit(i, i + 1, (values[-1 - i],))
        else:
            out = engine.apply(rows)
        assert typed(out) == typed(rows)
    assert engine.stats.projected == len(values)
    engine.clear()
    assert typed(old) == typed(values * 3)


def hazards(make):
    def trap(*args):
        raise AssertionError("invalid object method invoked")

    class Trap(int):
        __eq__ = __ne__ = __hash__ = __bool__ = trap

    class Fake(type):
        __eq__ = __hash__ = trap

    class Unsupported(metaclass=Fake):
        __eq__ = __ne__ = __hash__ = __bool__ = trap

    rows = tuple((i, "item") for i in range(2048))
    calls = []
    e = make(lambda row: calls.append(row) or row[0], add, 0)
    e.apply(rows)
    before = e.stats
    calls.clear()
    for index in (0, 1, 34, 1001, 2047):
        for bad in (Trap(index), Unsupported(), [0]):
            item = ((bad, "item"),)
            corrupted = rows[:index] + item + rows[index + 1:]
            expect(TypeError, e.apply, corrupted)
            expect(TypeError, e.batch, ((0, 1, ((5, "new"),)),
                                        (index, index + 1, item),
                                        (index, index + 1, (rows[index],))))
            assert not calls and e.stats == before
    # Match all proposed shift probes while corrupting a hidden interior item.
    shifted = rows[11:] + rows[:11]
    expect(TypeError, e.apply, shifted[:217] + ((Trap(228), "item"),) + shifted[218:])
    assert not calls and e.stats == before
    assert e.apply(shifted[:217] + ((123456, "item"),) + shifted[218:]) == sum(range(2048)) + 123456 - 228


def failures(make):
    for limit in (0, 1, 32, 256):
        for failure in ("bad_project", "stop_project", "bad_merge", "stop_merge", "reenter"):
            log = []

            def project(item):
                log.append(item)
                if item == 999:
                    if failure == "bad_project":
                        return ([],)
                    if failure == "stop_project":
                        raise StopIteration
                    if failure == "reenter":
                        engine.clear()
                return item

            def merge(x, y):
                if y == 999 and failure == "bad_merge":
                    return []
                if y == 999 and failure == "stop_merge":
                    raise StopIteration
                return x + y

            engine = make(project, merge, 0, capacity=limit)
            original = tuple(range(96))
            answer = engine.apply(original)
            stats = engine.stats
            cache = tuple(engine._cache.items())
            log.clear()
            bad = tuple(range(500, 596))
            bad = bad[:45] + (999,) + bad[46:]
            error = TypeError if failure.startswith("bad") else RuntimeError
            expect(error, engine.apply, bad)
            assert engine.stats == stats and tuple(engine._cache.items()) == cache
            assert log and (failure.endswith("merge") or log[-1] == 999)
            assert engine.batch(()) == answer
            assert engine.edit(0, 1, (500,)) == answer + 500
            assert engine.stats.projected == stats.projected + 1


def windows(make):
    n = 8192
    rows = tuple((i, f"record-{i}") for i in range(n))
    engine = make(lambda r: r[0], add, 0, capacity=0)
    initial = engine.apply(rows)
    for k in (1, 3, 7, 33, 139, 255):
        before = engine.stats
        left = rows[k:] + rows[:k] + ((-1, "addition"),)
        if k > 100:
            left = tuple((int(str(a)), b.encode().decode()) for a, b in left)
        assert engine.apply(left) == initial - 1
        assert engine.apply(rows) == initial
        assert engine.stats.projected - before.projected == 2 * k + 1
    old = engine.stats
    sparse = list(rows)
    for i in range(20):
        sparse[405 * i] = (-i, "change")
    assert engine.apply(tuple(sparse)) == sum(a for a, _ in sparse)
    assert engine.stats.projected - old.projected == 20
    assert engine.stats.merges - old.merges < 20 * 50
    print("two-way shifted windows and sparse updates", engine.stats)


def released(make):
    # Track a unique mutable owner indirectly by references to its immutable payload.
    token = bytes(bytearray(range(251))) * 7
    initial = sys.getrefcount(token)
    e = make(lambda b: b, add, b"", capacity=64)
    for _ in range(20):
        assert e.apply((token,) * 63) == token * 63
        assert e.edit(0, 63, ()) == b""
        e.clear()
    assert initial == sys.getrefcount(token)


def invariant(root):
    if root is None:
        return ()
    result = []

    def visit(node):
        assert node.prior is None
        if node.height == 1:
            assert 1 <= node.size <= 32 and (node.size >= 16 or node is root)
            assert node.size == len(node.items) == len(node.values)
            result.extend(node.items)
            return
        assert node.size == node.left.size + node.right.size
        assert node.height == max(node.left.height, node.right.height) + 1
        assert abs(node.left.height - node.right.height) <= 1
        visit(node.left)
        visit(node.right)

    visit(root)
    return tuple(result)


def differential(backends, rounds):
    modulus = 1000003

    def project(row):
        a, b = row
        return 1 + a % 9, b % modulus

    def merge(f, g):
        return f[0] * g[0] % modulus, (f[1] * g[0] + g[1]) % modulus

    def oracle(data):
        x, y = 0, 1
        for a, b in data:
            x = (x * (1 + a % 9) + b) % modulus
            y = (y * (1 + a % 9) + b) % modulus
        return (y - x) % modulus, x

    rng = Random(527041)
    sizes = (0, 1, 15, 16, 17, 31, 32, 33, 63, 64, 65, 97, 154)

    def draw(n):
        limit = rng.choice((3, 16, 1 << 20))
        return tuple((rng.randrange(limit), rng.randrange(limit) - 3) for _ in range(n))

    for mode, limit, verify in (("auto", 0, False), ("auto", 33, False), ("auto", 512, False),
                                ("reuse", 7, False), ("reuse", 128, True)):
        engines = [make(project, merge, (1, 0), strategy=mode, capacity=limit, verify=verify)
                   for make in backends]
        rows = draw(160)
        for e in engines:
            assert e.apply(rows) == oracle(rows)
        for i in range(rounds):
            frame = []
            for _ in range(rng.randrange(5)):
                a = rng.choice((0, len(rows), rng.randrange(len(rows) + 1)))
                b = min(a + rng.choice(sizes), len(rows))
                incoming = draw(rng.choice(sizes))
                if len(rows) > 900:
                    a, b = 49, len(rows) - 33
                frame.append((a, b, incoming))
                rows = rows[:a] + incoming + rows[b:]
            if i % 13 == 0:
                rows = tuple((a, b) for a, b in rows)
            answer = oracle(rows)
            for e in engines:
                if i % 13 == 0 or i % 3 == 1:
                    result = e.apply(rows)
                elif len(frame) == 1:
                    result = e.edit(*frame[0])
                else:
                    result = e.batch(tuple(frame))
                assert result == answer
                assert invariant(e._current[0].root) == rows
                s = e.stats
                assert s.length == len(rows) and s.entries <= limit
                assert s.direct_items == s.projected + s.hits + s.reused
            assert engines[0].stats == engines[-1].stats
            assert tuple(engines[0]._cache.items()) == tuple(engines[-1]._cache.items())
        print("random transactions", rounds, mode, limit, verify)


def release_tests(root, api, factory):
    spec = spec_from_file_location("release_tests", root / "tests/test_accelerated_edits.py")
    tests = module_from_spec(spec)
    original = api.Edited
    try:
        api.Edited = factory
        spec.loader.exec_module(tests)
    finally:
        api.Edited = original
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromModule(tests).run(result)
    if not result.wasSuccessful() or not result.testsRun:
        raise AssertionError(result.failures + result.errors)
    print("release tests", result.testsRun)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True, help="trusted speedups repository root")
    parser.add_argument("--pure", action="store_true", help="skip native compilation")
    parser.add_argument("--rounds", type=int, default=250, help="random transactions per setting")
    args = parser.parse_args()
    if not __debug__ or args.rounds < 1:
        parser.error("enable assertions and choose positive rounds")
    with TemporaryDirectory() as work:
        dst = Path(work) / "speedups"
        dst.mkdir()
        for name in ("__init__.py", "_native_build.py", "accelerator.py"):
            copyfile(args.checkout / "speedups" / name, dst / name)
        for name in ("_edited.py", "fastedits.py", "editops.c"):
            copyfile(Path(__file__).resolve().parent / "speedups" / name, dst / name)
        sys.path.insert(0, work)
        from speedups import _edited, fastedits
        assert Path(_edited.__file__).resolve() == (dst / "_edited.py").resolve()
        backends = [_edited.Edited]
        if not args.pure:
            binary = fastedits.build(Path(work) / "native")
            backends.append(partial(_edited.Edited, native=fastedits.load(binary)))
        for make in backends:
            release_tests(args.checkout, _edited, make)
            for test in (numeric, hazards, failures, windows, released):
                test(make)
        differential(backends, args.rounds)
        print("all checks passed")


if __name__ == "__main__":
    main()
