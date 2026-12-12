"""Single-batch guarded reuse with displaced probes and a direct fallback."""
from __future__ import annotations

from itertools import islice, repeat
from operator import is_, itemgetter
from random import Random
from time import perf_counter_ns as now
from typing import NamedTuple


class Plan(NamedTuple):
    strategy: str
    inputs: int
    evaluations: int
    probes: int


class Memo(dict):
    __slots__ = ("fn",)

    def __missing__(self, key):
        self[key] = value = self.fn(key)
        return value


_rng = Random()
_MAX_BITS = 16384
_MAX_LEN = 65536
_COMPLETE = 1024
_WAVE = 2048
_MAX_DISTINCT = 4096


def _check(values, n):
    if len(values) != n:
        raise RuntimeError("a callback raised StopIteration or inputs changed")


def _eligible(block, family):
    """No user hash or equality method can run during this inspection."""
    if not all(map(is_, map(type, block), repeat(family))):
        return False
    if family is int:
        return max(map(int.bit_length, block), default=0) <= _MAX_BITS
    if family is bytes or family is str:
        return max(map(len, block), default=0) <= _MAX_LEN
    if family is tuple:
        for key in block:
            if len(key) > 8:
                return False
            for atom in key:
                kind = type(atom)
                if kind is int:
                    if atom.bit_length() > _MAX_BITS:
                        return False
                elif kind is str or kind is bytes:
                    if len(atom) > _MAX_LEN:
                        return False
                elif kind is not bool and kind is not float and atom is not None:
                    return False
        return True
    return family is float or family is bool or family is type(None)


class GuardedMap:
    """Use stable keys and pure functions with interchangeable immutable results.

    strict=True verifies key type and size before hashing every region.
    strict=False trusts homogeneous strings, bytes and simple tuples beyond
    the pilot and probes. Other families still receive full validation.
    """
    _validate = staticmethod(_eligible)

    @staticmethod
    def _known_text(memo, chunk):
        # Use an ordinary dictionary so misses cannot call the job.
        try:
            return itemgetter(*chunk)(dict(memo))
        except KeyError:
            return None

    def __init__(self, fn, *, key=None, strict=True, rng=None):
        self.fn = fn
        self.key = key
        self.strict = strict
        self.rng = _rng if rng is None else rng
        self.last = Plan("empty", 0, 0, 0)

    def __call__(self, items):
        try:
            return self._evaluate(items)
        except StopIteration as exc:
            raise RuntimeError("a callback raised StopIteration") from exc

    def _oversized(self, seq, keys, family):
        # Measure useful work before constructing a table. Signatures are
        # bounded hints only. An exact comparison is mandatory before reuse.
        def tag(x):
            if family is int:
                return x.bit_length(), (x & ((1 << 64) - 1)) if x >= 0 else None
            return len(x), x[:8], x[-8:]

        fn, n = self.fn, len(seq)
        t = now()
        out = [fn(seq[0])]
        elapsed = now() - t
        distinct = 1
        mode = "bypass"
        if elapsed >= 1500:
            table = {tag(keys[0]): 0}
            for i in range(1, n):
                k = keys[i]
                if type(k) is not family:
                    break
                label = tag(k)
                prev = table.get(label)
                if prev is None:
                    if len(table) >= _MAX_DISTINCT:
                        break
                    table[label] = i
                    out.append(fn(seq[i]))
                elif keys[prev] == k:
                    out.append(out[prev])
                else:
                    break
            distinct = len(table)
            mode = "signature" if len(out) == n else "fallback"
        done = len(out)
        if done < n:
            out.extend(map(fn, seq[done:]))
            _check(out, n)
        self.last = Plan(mode, n, distinct + n - done, 0)
        return out

    def _identity(self, seq, keys):
        # Keep the source and any computed keys alive through the entire call.
        # Objects that merely compare equal need not be combined.
        first = {}
        n = len(seq)
        for k, value in zip(keys, seq):
            first.setdefault(id(k), value)
            if len(first) >= _MAX_DISTINCT:
                break
        d = len(first)
        if d == n or d == _MAX_DISTINCT:
            d = n
            out = list(map(self.fn, seq))
            _check(out, n)
            mode = "bypass"
        else:
            for tag, value in first.items():
                first[tag] = self.fn(value)
            out = [first[id(k)] for k in keys]
            mode = "identity"
        self.last = Plan(mode, n, d, 0)
        return out

    def _evaluate(self, items):
        seq = items if type(items) is list or type(items) is tuple else tuple(items)
        n = len(seq)
        fn, key = self.fn, self.key
        if n < 2:
            out = [fn(x) for x in seq]
            self.last = Plan("direct", n, n, 0)
            return out

        keys = seq if key is None else [key(x) for x in seq]
        family = type(keys[0])
        if ((family is int and keys[0].bit_length() > _MAX_BITS) or
                ((family is bytes or family is str) and len(keys[0]) > _MAX_LEN)):
            return self._oversized(seq, keys, family)
        check = self._validate
        m = min(n, 32)
        if key is None:
            remaining = iter(seq)
            head = list(islice(remaining, m))
        else:
            remaining = islice(seq, m, None)
            head = keys[:m]
        if not check(head, family):
            return self._identity(seq, keys)
        if family is int and head[0].bit_length() > 4096:
            if 8 * len(set(map(id, head))) <= 7 * m:
                return self._identity(seq, keys)
        if n <= m and key is None:
            memo = Memo()
            memo.fn = fn
            out = list(map(memo.__getitem__, seq))
            _check(out, n)
            self.last = Plan("sample", n, len(memo), 0)
            return out

        t = now()
        if key is None:
            reps = list(dict.fromkeys(head))
            args = reps
        else:
            first = {}
            for k, x in zip(head, seq):
                first.setdefault(k, x)
            reps, args = list(first), list(first.values())
        t1 = now()
        results = list(map(fn, args))
        duration = now() - t1
        d = len(reps)
        _check(results, d)
        memo = Memo(zip(reps, results))
        memo.fn = fn
        out = [memo[k] for k in head]

        cost = max(0, duration - 200) / d
        lookup = max(55, (t1 - t) / m)
        rem = n - m
        probes = 0
        use_cache = complete = False
        if rem and cost >= 1.25 * lookup:
            # A repetitive pilot needs less confirmation. Avoid comparing
            # every byte of a long equal payload twice. Keep full coverage
            # for short tails with a largely distinct pilot.
            if rem <= 64 or (rem <= _COMPLETE and 4*d > 3*m):
                block = keys[m:]
                complete = True
            elif 4*d <= 3*m:
                start = self.rng.randrange(m, n - 31)
                block = keys[start:start+32]
            else:
                block = []
                for j in range(6):
                    left, right = m + rem*j//6, m + rem*(j+1)//6
                    start = self.rng.randrange(left, right-23)
                    block.extend(keys[start:start+24])
            probes = len(block)
            if check(block, family):
                seen = set(reps)
                seen.update(block)
                hits = probes - (len(seen) - d)
                use_cache = cost * hits >= 1.25 * lookup * probes

        start = m
        if use_cache:
            missing = object()
            validate = self.strict or (family is not str and family is not bytes
                                       and family is not tuple)
            if key is None and (complete or (not validate and rem <= _WAVE)):
                out.extend(map(memo.__getitem__, remaining))
                _check(out, n)
                start = n
            else:
                for start in range(m, n, _WAVE):
                    stop = min(n, start + _WAVE)
                    chunk = block if complete else keys[start:stop]
                    if validate and not complete and not check(chunk, family):
                        break
                    t = now()
                    if key is None:
                        if family is str and len(chunk) >= 128 and len(memo) <= 128:
                            values = self._known_text(memo, chunk)
                            if values is None:
                                values = map(memo.__getitem__, chunk)
                            out.extend(values)
                        else:
                            out.extend(map(memo.__getitem__, chunk))
                    else:
                        for pos, k in enumerate(chunk, start):
                            result = memo.get(k, missing)
                            if result is missing:
                                memo[k] = result = fn(seq[pos])
                            out.append(result)
                    elapsed = now() - t
                    _check(out, stop)
                    start = stop
                    # Bound the table and stop when the observed rate drops.
                    if len(memo) >= _MAX_DISTINCT or elapsed > max(80_000, 1.75 * cost * len(chunk)):
                        break
        if start < n:
            out.extend(map(fn, remaining if start == m else seq[start:]))
            _check(out, n)
        mode = ("sample" if m == n else "direct" if start == m else
                "reuse" if start == n else "fallback")
        self.last = Plan(mode, n, len(memo) + n - start, probes)
        return out
