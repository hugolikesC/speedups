"""Check the frozen ordered-batch selector on generated fixtures, Python 3.10+."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain, count
from pathlib import Path
from unittest.mock import patch
import sys

from witness import FoldedLines

DIGEST = "9f20ce93d3b2f0a3183d5c3b0fda954ca3ba31385d399e98fec6bb25189f9b50"


def load(source=None):
    path = Path(source) if source else Path(__file__).resolve().parents[2] / "K" / "candidate.py"
    if sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected the locked candidate.py")
    spec = spec_from_file_location("frozen_k", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(condition, label):
    if not condition:
        raise AssertionError(label)


class Truth:
    def __init__(self, value):
        self.value = value

    def __bool__(self):
        return self.value


class Token:
    """Immutable in these tests. Equality is truth-valued, hashes deliberately collide."""
    def __init__(self, number):
        self.number = number

    def __hash__(self):
        return self.number % 5

    def __eq__(self, other):
        if type(self) is not type(other):
            return NotImplemented
        return Truth(self.number == other.number)

    def __ne__(self, other):
        raise AssertionError("unexpected inequality")


class Separate(Token):
    def __eq__(self, other):
        if type(self) is type(other) and hash(self) != hash(other):
            raise TypeError("incomparable buckets")
        return super().__eq__(other)

    __hash__ = Token.__hash__


class Projection:
    """Equal-looking unhashable records can have distinct keys."""
    __hash__ = None

    def __init__(self, rows, keys):
        self.table = {id(x): k for x, k in zip(rows, keys, strict=True)}

    def __bool__(self):
        raise AssertionError("unexpected truth test on projection")

    def __call__(self, x):
        return self.table[id(x)]


def clock(mode):
    if mode == "warm":
        return chain((0, 1, 2, 5602), count(5702, 100)).__next__
    if mode == "identity":
        return chain((0, 1200, 1300), count(100000, 100)).__next__
    return count(0, mode).__next__


def audit(module):
    counts = Counter()
    original_copy, original_cycle = module._copy, module._cycle

    def copy(rows, out, lag):
        before = len(out)
        original_copy(rows, out, lag)
        counts["raw copy attempts"] += 1
        counts["raw extensions"] += len(out) > before

    def cycle(fn, rows, key, out, memo):
        before = len(out)
        result = original_cycle(fn, rows, key, out, memo)
        if result is None:
            require(len(out) == before, "rejected period changed prefix")
            counts["period rejects"] += 1
        else:
            counts["period accepts"] += 1
            counts["identity periods"] += key is id
        return result

    def trial(values, mode, projected=False, fault=None, aliases=0, paid=None):
        if projected:
            pool = [[] for _ in range(aliases or len(values))]
            rows = [pool[i % len(pool)] for i in range(len(values))]
            key = Projection(rows, values)
        else:
            rows, key = values, None
        original = tuple(rows)
        first = {}
        positions = [first.setdefault(k, i) for i, k in enumerate(values)]
        owners = {id(x): pos for x, pos in zip(rows, positions, strict=True)}
        require(all(owners[id(x)] == pos for x, pos in zip(rows, positions)), "invalid aliases")
        special = (None, False, 0, (), b"", "", 1, True, frozenset(), StopIteration("value"))
        answers = {i: special[i] if i < len(special) else ("answer", i) for i in first.values()}
        victim, error = fault if fault else (-1, None)
        require(victim == -1 or positions[victim] == victim, "fault needs a first key")
        trace = []

        def fn(x):
            trace.append(x)
            pos = owners[id(x)]
            if pos == victim:
                raise error
            return answers[pos]

        with patch.object(module, "clock", clock(mode)):
            try:
                result = module.run(fn, rows, key=key)
            except Exception as exc:
                if error is None or not (exc is error or
                        (isinstance(error, StopIteration) and isinstance(exc, RuntimeError))):
                    raise
                require(trace and trace[-1] is original[victim], "failure cutoff")
                counts["callbacks raising"] += 1
            else:
                require(error is None, "lost callback error")
                require(type(result) is tuple and len(result) == 2, "return pair")
                out, calls = result
                require(type(out) is list and len(out) == len(original), "ordered list")
                require(all(x is answers[i] for x, i in zip(out, positions)), "answer changed")
                require(type(calls) is int and calls == len(trace), "reported calls")
                require(paid is None or calls == paid, ("planned calls", calls, paid))
        require(len(rows) == len(original) and all(a is b for a, b in zip(rows, original)),
                "input identity")
        if projected:
            require(all(len(x) == 0 for x in rows), "record mutation")
        # Bit j means the first j observed calls have a legal assignment so far.
        matches = Counter()
        for j, x in enumerate(trace):
            matches[id(x)] |= 1 << j
        possible = 1
        stop = len(rows) if error is None else victim + 1
        for i in range(stop):
            take = (possible & matches[id(original[i])]) << 1
            possible = take if positions[i] == i else possible | take
        require(possible & (1 << len(trace)), "missing first key or unordered calls")
        counts["built-in list trials"] += 1

    with patch.object(module, "_copy", copy), patch.object(module, "_cycle", cycle):
        for n in (0, 1, 7, 8, 17, 127, 128, 129, 257, 1025):
            trial([None]*n, 1)
            trial([2]*n, 1000, True)
            trial([i % 7 for i in range(n)], 1)
        # The 17 paid positions end partway through a period of three.
        # The planned copy endpoints are 47, 167, 647, 2567 and 2581.
        base = [i % 3 for i in range(2581)]
        trial(base, 1, paid=17)
        for end in (17, 47, 167, 647, 2567, 2581):
            for i in range(end-1, min(end+2, len(base))):
                broken = base.copy()
                broken[i] = 99
                trial(broken, 1)
                trial(broken, 1, fault=(i, StopIteration("new key")))
                trial(broken, 1, fault=(i, KeyError("new key")))
        # A second copy entry follows memoized blocks, with a non-periodic prefix.
        mixed = list(range(24)) + [100 + i % 11 for i in range(1561)]
        trial(mixed, 1000)
        for i in (113, 135, 512, 1584):
            broken = mixed.copy()
            broken[i] = -1
            trial(broken, 1000, fault=(i, ValueError("phase change")))
        # Different NaN identities are distinct. Reusing one identity must work.
        a, b = float("nan"), float("nan")
        original = [a, b, (a,), (b,), 1, 0, Fraction(3), b"x", None, *range(10, 17)]
        alternate = [a, b, (a,), (b,), True, False, 3.0, memoryview(b"x"), None, *range(10, 17)]
        keys = (original + alternate) * 8 + [a]
        for mode, projected in ((1, False), (1000, False), (1000, True)):
            trial(keys, mode, projected)
            broken = keys.copy()
            broken[-1] = float("nan")
            trial(broken, mode, projected)
            trial(broken, mode, projected, (len(keys)-1, StopIteration("distinct NaN")))
        for cls in (Token, Separate):
            for projected in (False, True):
                rows = [cls(i % 17) for i in range(273)]
                for mode in (1, 1000, "warm"):
                    trial(rows, mode, projected)
        for p in (16, 17, 43, 129, 1024, 1025):
            keys = list(range(p)) * (8 if p < 128 else 2) + [0]
            for mode in (1000, "warm"):
                trial(keys, mode, True)
                trial(keys, mode, True, (p-1, StopIteration("first period")))
                for pos in (p, len(keys)-2, len(keys)-1):
                    broken = keys.copy()
                    broken[pos] = -1
                    trial(broken, mode, True)
                    trial(broken, mode, True, (pos, IndexError("disrupted schedule")))
        trial([i % 32 % 3 for i in range(257)], "identity", True, aliases=32, paid=32)
        trial([i % 32 for i in range(257)], "identity", True, aliases=32, paid=32)
        for cls in (str, bytes):
            rows = ["p"*550 + str(i % 9) + "q"*530 for i in range(145)]
            if cls is bytes:
                rows = [s.encode() for s in rows]
            trial(rows, 1000)
            rows[-1] = rows[-1][:-1] + rows[0][:1]
            trial(rows, 1000, fault=(144, KeyError("fragment collision")))
        # Exercise each suffix implementation regardless of the host interpreter.
        for version in ((3, 10), (3, 12)):
            with patch.object(module, "version_info", version):
                for i in (0, 1, 16, 17, 127):
                    for exc in (StopIteration("cutoff"), RuntimeError("ordinary")):
                        trial(list(range(128)), 1, fault=(i, exc))
    for field in ("raw extensions", "period accepts", "period rejects", "identity periods"):
        require(counts[field] > 0, field)
    return dict(counts)


class SlicedLines(FoldedLines):
    def __getitem__(self, i):
        result = super().__getitem__(i)
        return type(self)(result) if isinstance(i, slice) else result


def boundary(module):
    # The first case relies only on Python's reflected comparison dispatch.
    short = FoldedLines(["a"] * 8)
    short[2] = "A"
    long = SlicedLines(["a", "b"] * 64)
    long[17] = "B"
    for rows, i, paid in ((short, 2, 1), (long, 17, 17)):
        with patch.object(module, "clock", clock(1)):
            out, calls = module.run(ord, rows)
            plain, _ = module.run(ord, list(rows))
        direct = list(map(ord, rows))
        require(plain == direct, "built-in list control")
        require(type(calls) is int and calls == paid, "subtype count changed")
        require([j for j, (a, b) in enumerate(zip(out, direct, strict=True)) if a != b] == [i],
                "subtype witness changed")
        for error in (StopIteration("uppercase"), ValueError("uppercase")):
            trace = []

            def fail_upper(x):
                trace.append(x)
                if x.isupper():
                    raise error
                return ord(x)

            with patch.object(module, "clock", clock(1)):
                require(module.run(fail_upper, rows) == (out, calls), "subtype error changed")
                require(trace == list(rows)[:paid], "subtype paid trace")
            trace.clear()
            with patch.object(module, "clock", clock(1)):
                try:
                    module.run(fail_upper, list(rows))
                except Exception as exc:
                    require(exc is error or (isinstance(error, StopIteration)
                                             and isinstance(exc, RuntimeError)), "wrong error")
                else:
                    raise AssertionError("built-in list suppressed a required error")
            require(trace and trace[-1] is rows[i], "built-in list failure cutoff")
        print(f"{type(rows).__name__} at {i} returned {out[i]}, expected {direct[i]}, "
              f"calls {calls}, skipped two required error cases")


if __name__ == "__main__":
    target = load(sys.argv[1] if len(sys.argv) > 1 else None)
    print(audit(target))
    boundary(target)
