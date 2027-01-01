"""Compose deterministic batch calculations with exact, bounded reuse.

The program only observes values. Callbacks must be pure, total on valid
inputs and independent of object identity. See docs/accelerator.md for
the supported values, state and failure contract.
"""
from __future__ import annotations

from itertools import repeat
from struct import pack
from sys import maxsize, modules as _modules

__all__ = ("Accelerator", "BatchStats", "Program")


def __dir__():
    return sorted(globals().keys() | set(__all__) | {"NamedTuple"})


def __getattr__(name):
    if name not in ("BatchStats", "NamedTuple"):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from typing import NamedTuple
    if name == "NamedTuple":
        return NamedTuple

    class BatchStats(NamedTuple):
        """Work in the last successful batch. Excludes independent verification."""

        inputs: int = 0
        evaluations: int = 0
        downstream: int = 0
        strategy: str = "empty"
        changed: int = 0
        invalidated: int = 0
        entries: int = 0
        dependencies: int = 0

        # Keep the original import path for repr and pickle.
        __qualname__ = "BatchStats"

    # Concurrent first readers must agree on the same exported type.
    return globals().setdefault(name, BatchStats)


def _stamp(obj):
    # Separate bool from int and use the representation of a float, so
    # functions can safely distinguish signed zero and NaN payloads.
    kind = type(obj)
    if kind is int or kind is str or obj is None:
        return obj
    if kind is bool or kind is bytes:
        # The bytes tag also avoids a str/bytes comparison under -bb.
        return (kind, obj)
    if kind is float:
        return (float, pack(">d", obj))
    if kind is complex:
        return (complex, pack(">dd", obj.real, obj.imag))
    if kind is tuple:
        return (tuple, *map(_stamp, obj))
    raise TypeError("use plain immutable values or supply a pure key function")


def _function(func):
    if not callable(func):
        raise TypeError("expected a callable")
    return func


def _stage(func, key):
    return _function(func), None if key is None else _function(key)


def _keys(items, key):
    if key is not None:
        projection = tuple(map(key, items))
        if len(projection) != len(items):
            raise RuntimeError("key raised StopIteration")
        items = projection
    for item in items:
        if type(item) is not int and type(item) is not str and item is not None:
            return tuple(map(_stamp, items))
    return items


_MISS = object()


def _fields(values):
    if type(values) is not dict:
        raise TypeError("expected a plain dictionary of fields")
    for name, value in values.items():
        if type(name) is not str:
            raise TypeError("field names must be plain strings")
        _stamp(value)
    return values.copy()


def _update(fields, changes):
    if changes is None:
        return fields, ()
    if fields is None:
        raise TypeError("map programs do not take field changes")
    if type(changes) is not dict:
        raise TypeError("changes must be a plain dictionary")
    changed = {}
    for name, new in changes.items():
        if type(name) is not str:
            raise TypeError("field names must be plain strings")
        old = fields.get(name, _MISS)
        if old is not _MISS and old is new:
            continue
        tag = _stamp(new)
        if old is _MISS or tag != _stamp(old):
            changed[name] = new
    return (fields | changed, changed) if changed else (fields, ())


def _fresh(scores, k):
    if k is None:
        return scores
    for score in scores:
        if type(score) is not int:
            raise TypeError("top needs plain integer scores")
    if k == 1:
        return (scores.index(max(scores)),)
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    return tuple(order[:k])


def _direct(first, steps, items, fields):
    if fields is None:
        values = map(first, items)
    else:
        values = map(first, items, repeat(fields.__getitem__))
    for post, _ in steps:
        values = map(post, values)
    scores = tuple(values)
    # map() can turn a callback's StopIteration into silent truncation.
    if len(scores) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return scores


def _lookup(values, keys):
    # For an exactly repeating sequence only gather one block. Guessing
    # the period is harmless because the entire sequence must compare equal.
    n = len(keys)
    if n >= 128 and 4 * len(values) <= n:
        p = keys.index(keys[0], 1) if keys[0] in keys[1:65] else 0
        if p and n % p == 0:
            block = keys[:p]
            if block * (n // p) == keys:
                return tuple(map(values.__getitem__, block)) * (n // p)
    return tuple(map(values.__getitem__, keys))


class Program:
    """An independent stream. Build with Accelerator.map or Accelerator.watch."""

    def __init__(self, engine, first, initial, steps=(), k=None, output=None):
        self._engine = engine
        self._first, self._key = first
        self._initial = self._fields = initial
        self._steps = steps
        self._k = k
        self._output = output
        self._busy = False
        self._stats = ()
        self._discard()

    @property
    def stats(self) -> _modules[__name__].BatchStats:
        # Only callers asking for diagnostics need typing and the record class.
        if type(self._stats) is tuple:
            self._stats = _modules[__name__].BatchStats(*self._stats)
        return self._stats

    @property
    def fields(self):
        """A copy of the last committed fields, or None for a map."""
        return None if self._fields is None else self._fields.copy()

    def _derive(self, steps, k=None):
        if self._busy:
            raise RuntimeError("program is already in use")
        if self._output is not None:
            raise ValueError("emit is terminal")
        if self._k is not None:
            raise ValueError("only emit, table, streams or as_integers may follow top")
        return Program(self._engine, (self._first, self._key), self._fields, steps, k)

    def then(self, post, *, key=None):
        """Return an independent program applying post to each prior value."""
        return self._derive((*self._steps, _stage(post, key)))

    def top(self, k):
        """Return a program producing the IDs of the k largest scores."""
        if type(k) is not int:
            raise TypeError("k must be a plain integer")
        if k < 1:
            raise ValueError("k must be positive")
        return self._derive(self._steps, k)

    def as_integers(self):
        """Start a separate two-stage integer stream at the current fields."""
        if self._busy:
            raise RuntimeError("program is already in use")
        if self._output is not None:
            raise ValueError("emit is terminal")
        if len(self._steps) != 1 or self._key is not None or self._steps[0][1] is not None:
            raise ValueError("expected exactly one then and no key projections")
        return self._engine.integers(self._first, self._steps[0][0], self._fields, self._k)

    def table(self, size):
        """Precompute the pipeline on range(size) and gather by integer key."""
        from ._table import Domain
        return Domain(self, size)

    def streams(self, *, integers=False, size=None, baseline=None):
        """Capture this calculation for fresh, independent jobs of complete frames."""
        from ._streams import Streams
        return Streams(self, integers, size, baseline)

    def bytes(self):
        """Translate each byte to a byte or delete it if the result is None."""
        from ._table import Domain
        return Domain(self, 256, binary=True)

    def emit(self, names, *, style="rows"):
        """Return a program that atomically produces complete JSON bytes."""
        if self._busy:
            raise RuntimeError("program is already in use")
        if self._output is not None:
            raise ValueError("emit is terminal")
        from ._output import Output
        output = Output(self._engine, names, style)
        if self._k is not None and len(names) != self._k:
            raise ValueError("expected one name per top position")
        return Program(self._engine, (self._first, self._key), self._fields,
                       self._steps, self._k, output)

    def _discard(self):
        if self._output is not None:
            self._output.clear()
        self._cache = {}
        self._tables = tuple({} for _ in self._steps)
        self._reads = {}
        self._subscribers = {}
        self._edges = 0
        self._previous = self._positions = self._ranking = None
        self._scores = self._reply = None
        self._tracked = False
        self._cold = 0

    def clear(self):
        """Forget derived work and counters. Preserve committed fields."""
        if self._busy:
            raise RuntimeError("program is already in use")
        self._discard()
        self._stats = ()

    def reset(self):
        """Clear and restore this program's original fields."""
        self.clear()
        self._fields = self._initial

    def _invalidate(self, changes):
        affected = set()
        for name in changes:
            affected.update(self._subscribers.get(name, ()))
        for key in affected:
            del self._cache[key]
            paths = self._reads.pop(key)
            self._edges -= len(paths)
            for name in paths:
                listeners = self._subscribers[name]
                listeners.remove(key)
                if not listeners:
                    del self._subscribers[name]
        return affected

    def _compute(self, token, item, fields):
        if fields is None:
            value = self._first(item)
        else:
            reads = set()

            def read(name, /):
                if type(name) is not str:
                    raise TypeError("field names must be plain strings")
                reads.add(name)
                return fields[name]

            value = self._first(item, read)
            if reads:
                self._reads[token] = reads
                self._edges += len(reads)
                for name in reads:
                    self._subscribers.setdefault(name, set()).add(token)

        for (post, key), table in zip(self._steps, self._tables):
            arg = _stamp(value if key is None else key(value))
            found = table.get(arg, _MISS)
            if found is _MISS:
                self._calls += 1
                found = post(value)
                if len(table) >= self._engine.capacity:
                    table.clear()
                table[arg] = found
            value = found
        self._cache[token] = value
        self._evaluations += 1
        return value

    def _patch(self, items, keys, dirty, fields):
        # This path is valid only when every previous key is still resident
        # except for keys explicitly removed by this frame's invalidation.
        if self._positions is None:
            positions = {}
            for i, token in enumerate(keys):
                positions.setdefault(token, []).append(i)
            self._positions = positions
        updates = []
        for token in dirty:
            indices = self._positions.get(token)
            if indices:
                updates.append((token, indices))
        # Keep callback order deterministic even with randomized string hashes.
        updates.sort(key=lambda pair: pair[1][0])
        if not updates:
            return self._reply, "replay"
        scores = list(self._scores)
        edits = []
        for token, indices in updates:
            value = self._compute(token, items[indices[0]], fields)
            if self._k is not None:
                if type(value) is not int:
                    raise TypeError("top needs plain integer scores")
                if scores[indices[0]] == value:
                    continue
            for i in indices:
                scores[i] = value
                if self._k is not None:
                    edits.append((i, value))
        self._scores = tuple(scores)
        if self._k is None:
            self._reply = self._scores
        elif edits:
            self._reply = self._ranking.apply(tuple(edits))
        return self._reply, "patch"

    def _remember(self, keys, scores, tracked):
        self._positions = None
        self._ranking = None
        if tracked and self._k is not None:
            self._ranking = self._engine.rank(scores, self._k)
            reply = self._ranking.apply(())
        else:
            reply = _fresh(scores, self._k)
        self._tracked = tracked
        self._previous = keys
        self._scores = scores
        self._reply = reply
        return reply

    def _plain(self, items, fields):
        values = _direct(self._first, self._steps, items, fields)
        self._evaluations = len(items)
        self._calls = len(items) * len(self._steps)
        return values

    def _run(self, items, fields, changed):
        engine = self._engine
        n, capacity = len(items), engine.capacity
        if not n and changed:
            self._discard()
        if engine.strategy == "direct" or not capacity or not n:
            return _fresh(self._plain(items, fields), self._k), "direct"

        previous = self._previous
        keys = items if self._key is None and items is previous else _keys(items, self._key)
        dirty = self._invalidate(changed) if changed else ()
        self._invalid = len(dirty)
        same = keys == previous
        if same:
            if not changed or (self._tracked and not dirty):
                return self._reply, "replay"
            if self._tracked and len(dirty) * 3 <= n:
                return self._patch(items, keys, dirty, fields)

        # Select a route using only current data and prior outcomes.
        # A bad prediction costs time, never permission to reuse an answer.
        auto = engine.strategy == "auto"
        single = fields is None
        representatives = dict(zip(keys, items))
        distinct = len(representatives)
        large = n > capacity
        fits_by_key = large and distinct <= capacity
        sparse = not changed or len(changed) * 4 <= len(fields)
        if self._cache:
            missing = representatives.keys() - self._cache.keys()
            misses = len(missing)
        else:
            missing = None
            misses = distinct

        # On streams with little reuse, take the built-in map path. For
        # watched items a first or newly stable batch can train the index.
        if auto and not fits_by_key and misses * 4 >= n * 3:
            cold = single or large or not sparse
            if not cold and previous is not None:
                if self._tracked:
                    cold = not same and self._cold >= 1
                elif not same:
                    sample = keys[:32]
                    cold = len(set(sample).intersection(previous)) * 3 < len(sample)
            if cold:
                values = self._plain(items, fields)
                self._cold += 1
                if large:
                    self._discard()
                    return _fresh(values, self._k), "direct"
                if single:
                    if len(self._cache) + misses > capacity:
                        self._cache.clear()
                    self._cache.update(zip(keys, values))
                return self._remember(keys, values, False), "direct"

        # Many duplicates in a heavily invalidated batch can share a local
        # calculation even where indexing each read would buy very little.
        if auto and not fits_by_key and (large or not sparse) and misses * 4 >= distinct * 3:
            unique = self._plain(tuple(representatives.values()), fields)
            values = _lookup(dict(zip(representatives, unique)), keys)
            if large:
                self._discard()
                return _fresh(values, self._k), "batch"
            return self._remember(keys, values, False), "batch"

        self._cold = self._cold + 1 if misses * 4 >= n * 3 else 0
        if missing is not None and len(self._cache) + misses > capacity:
            # Keep this frame's hits. Remove every associated reverse edge
            # of a discarded entry, including reads of now-absent branches.
            self._retain(representatives)

        if misses:
            for token, item in representatives.items():
                if missing is None or token in missing:
                    self._compute(token, item, fields)
        values = _lookup(self._cache, keys)
        if large:
            # The layout can be too large even when all distinct keys fit.
            # Drop positions, but keep useful answers and their read edges.
            if fits_by_key:
                self._previous = self._positions = self._ranking = None
                self._scores = self._reply = None
                self._tracked = False
                return _fresh(values, self._k), "reuse"
            self._discard()
            return _fresh(values, self._k), "batch"
        return self._remember(keys, values, True), "reuse"

    def _retain(self, wanted):
        self._cache = {key: value for key, value in self._cache.items() if key in wanted}
        self._reads = {key: paths for key, paths in self._reads.items() if key in wanted}
        self._edges = 0
        self._subscribers = {}
        for key, paths in self._reads.items():
            self._edges += len(paths)
            for name in paths:
                self._subscribers.setdefault(name, set()).add(key)

    def apply(self, items, changes=None):
        """Apply absolute updates and return an immutable tuple or encoded bytes.

        The state transition commits only after all callbacks and optional
        independent verification succeed. A failure can discard caches.
        """
        if self._busy:
            raise RuntimeError("program is already in use")
        if type(items) is not tuple:
            raise TypeError("items must be a plain tuple")
        if self._k is not None and len(items) < self._k:
            raise ValueError("fewer items than k")
        self._busy = True
        self._evaluations = self._calls = self._invalid = 0
        try:
            fields, changed = _update(self._fields, changes)
            reply, route = self._run(items, fields, changed)
            if self._engine.verify:
                expected = _direct(self._first, self._steps, items, fields)
                if _stamp(_fresh(expected, self._k)) != _stamp(reply):
                    raise AssertionError("answer differs from independent direct evaluation")
            if self._output is not None:
                reply = self._output.encode(reply)
            stats = (len(items), self._evaluations, self._calls, route,
                     len(changed), self._invalid, len(self._cache), self._edges)
            self._fields, self._stats = fields, stats
            return reply
        except StopIteration as error:
            self._discard()
            raise RuntimeError("callback raised StopIteration") from error
        except BaseException:
            self._discard()
            raise
        finally:
            self._busy = False

    __call__ = apply


class Accelerator:
    """Create independent programs sharing one configuration and backend.

    auto uses exact shortcuts where data suggests reuse. reuse enables
    caching unconditionally within capacity. direct skips memoization.
    """

    __slots__ = ("_capacity", "_strategy", "_verify", "_native")

    def __init__(self, *, capacity=4096, strategy="auto", verify=False):
        if type(capacity) is not int:
            raise TypeError("capacity must be a plain integer")
        if capacity < 0:
            raise ValueError("capacity must be nonnegative")
        if type(strategy) is not str:
            raise TypeError("strategy must be a plain string")
        if strategy not in ("auto", "reuse", "direct"):
            raise ValueError("strategy must be 'auto', 'reuse' or 'direct'")
        if type(verify) is not bool:
            raise TypeError("verify must be a boolean")
        self._capacity = capacity
        self._strategy = strategy
        self._verify = verify
        self._native = None

    @property
    def capacity(self):
        return self._capacity

    @property
    def strategy(self):
        return self._strategy

    @property
    def verify(self):
        return self._verify

    def tune(self, reference, alternatives, samples, *, group=None, rounds=None,
             min_gain=10, max_loss=20):
        """Time equivalent whole jobs and keep the reference when gains are weak."""
        from ._tune import Tuned
        return Tuned(reference, alternatives, samples, group=group, rounds=rounds,
                     min_gain=min_gain, max_loss=max_loss, verify=self.verify)

    def restore(self, reference, alternatives, data, *, revision, group=None):
        """Reuse a previously tuned job profile without recalibration."""
        from ._tune import Tuned
        return Tuned.restore(reference, alternatives, data, revision=revision,
                             group=group, verify=self.verify)

    def join_totals(self, tables, edges, group, *, check=True):
        """Count matching choices and sum their weight products on an integer tree."""
        from .joins import _tables, join_totals
        if self.strategy == "direct":
            from ._formula_check import join
            if type(check) is not bool:
                raise TypeError("check must be a bool")
            if check:
                _tables(tables, edges, group)
            return join(tables, edges, group)
        result = join_totals(tables, edges, group, check=check)
        if self.verify:
            from ._formula_check import join
            if result != join(tables, edges, group):
                raise AssertionError("tree totals differ from the independent calculation")
        return result

    def run_loop(self, function, /, *args, **kwargs):
        """Try an integer shortcut for a trusted, unwrapped Python function.

        Direct mode calls the function as supplied. Verification checks the
        selected arithmetic independently. Never repeat an arbitrary fallback.
        """
        if self.strategy != "direct":
            from .loops import _plan
            plan = _plan(function, args, kwargs)
            if plan is not None:
                request = plan.prepare(function, args, kwargs)
                if request is not None:
                    from .loops import _evaluate
                    result = _evaluate(request)
                    if self.verify and result != _evaluate(request, True):
                        raise AssertionError("loop total differs from the reference calculation")
                    return plan.initial + result
        return function(*args, **kwargs)

    def sum_formula(self, source, params):
        """Read a bounded sum and choose one of four exact calculations."""
        from .formula import _read, _apply
        if self.strategy == "direct":
            from ._formula_reference import read
            return _apply(read(source, params), True)
        request = _read(source, params)
        result = _apply(request)
        if self.verify:
            from ._formula_reference import read
            control = read(source, params)
            if request != control or result != _apply(control, True):
                raise AssertionError("formula differs from the reference calculation")
        return result

    def grid_sum(self, width, height, rules, coefficients):
        """Sum a cubic across a rectangle subject to linear inequalities."""
        from .grid import _validate, _calculate
        _validate(width, height, rules, coefficients)
        if self.strategy == "direct":
            from ._grid_check import oracle
            return oracle(width, height, rules, coefficients)
        result = _calculate(width, height, rules, coefficients)
        if self.verify:
            from ._grid_check import oracle
            if result != oracle(width, height, rules, coefficients):
                raise AssertionError("grid total differs from the independent calculation")
        return result

    def paired_sum(self, n, left, relation, right, yes, no=(0,)*10):
        """Select one of two cubic charges by comparing two rounded quantities."""
        from .paired import _validate, _calculate
        _validate(n, left, relation, right, yes, no)
        if self.strategy == "direct":
            from ._paired_check import oracle
            return oracle(n, left, relation, right, yes, no)
        result = _calculate(n, left, relation, right, yes, no)
        if self.verify:
            from ._paired_check import oracle
            if result != oracle(n, left, relation, right, yes, no):
                raise AssertionError("paired sum differs from the independent calculation")
        return result

    def tiered_sum(self, n, a, b, d, expr):
        """Total cubic charges with thresholds on position and rounded quantity."""
        from .tiered import _validate
        _validate(n, a, b, d, expr)
        if self.strategy == "direct":
            from ._tiered_check import oracle
            return oracle(n, a, b, d, expr)
        from .rounded import _solve as total
        from .tiered import _solve
        result = _solve(n, a, b, d, expr, total)
        if self.verify:
            from ._tiered_check import oracle
            if result != oracle(n, a, b, d, expr):
                raise AssertionError("tiered sum differs from the independent calculation")
        return result

    def rounded_sum(self, n, a, b, d, coefficients):
        """Total a cubic weight over x and the rounded quantity (a*x+b)//d."""
        from .rounded import _validate
        _validate(n, a, b, d, coefficients)
        return self._rounded(n, a, b, d, coefficients)

    def rounded_query(self, source, params):
        """Sum an expression over one rounded line, reading its syntax as data."""
        from ._round_fast import read
        return self._rounded(*read(source, params))

    def _rounded(self, n, a, b, d, coefficients):
        if self.strategy == "direct":
            from ._rounded_check import oracle
            return oracle(n, a, b, d, coefficients)
        from .rounded import _solve
        result = _solve(n, a, b, d, coefficients)
        if self.verify:
            from ._rounded_check import oracle
            if result != oracle(n, a, b, d, coefficients):
                raise AssertionError("rounded sum differs from binomial interpolation")
        return result

    def piecewise_sum(self, n, expr):
        """Sum an integer expression with quadratic conditions on the index."""
        from .piecewise import _validate
        _validate(n, expr)
        return self._piecewise(n, expr)

    def conditional_sum(self, source, params):
        """Sum a restricted expression such as a tariff with conditional rates."""
        from ._conditional import read
        return self._piecewise(*read(source, params))

    def _piecewise(self, n, expr):
        from .piecewise import _solve
        if self.strategy == "direct":
            from ._piecewise_check import oracle
            return oracle(n, expr)
        result = _solve(n, expr)
        if self.verify:
            from ._piecewise_check import oracle
            if result != oracle(n, expr):
                raise AssertionError("sum differs from the finite-difference result")
        return result

    def load_histogram(self, horizon, events):
        """Count ticks at every signed load for half-open event intervals."""
        from .event_load import _validate, _solve, _reference
        _validate(horizon, events)
        if self.strategy == "direct":
            return _reference(horizon, events)
        result = _solve(horizon, events)
        if self.verify and result != _reference(horizon, events):
            raise AssertionError("durations differ from the endpoint calculation")
        return result

    def range_sum(self, source, params):
        """Sum one bounded integer formula over dependent range loops."""
        from .range_sum import _read, _solve
        args = _read(source, params)
        if self.strategy == "direct":
            from ._range_check import oracle
            return oracle(*args)
        value = _solve(*args)
        if self.verify:
            from ._range_check import oracle
            if type(value) is not int or value != oracle(*args):
                raise AssertionError("range sum differs from the rational calculation")
        return value

    def walk(self, nxt, cost, queries):
        """Follow deterministic transitions and total their departure costs."""
        from .walk import _validate, _solve, _reference
        _validate(nxt, cost, queries)
        if self.strategy == "direct":
            return _reference(nxt, cost, queries)
        result = _solve(nxt, cost, queries)
        if self.verify and result != _reference(nxt, cost, queries):
            raise AssertionError("weighted walk differs from transition doubling")
        return result

    def advance(self, state, schedule, ticks):
        """Jump through simultaneous integer updates in a repeating schedule."""
        from .periodic import advance, _reference
        if self.strategy == "direct":
            return _reference(state, schedule, ticks)
        result = advance(state, schedule, ticks)
        if self.verify and result != _reference(state, schedule, ticks):
            raise AssertionError("repeated update differs from dense matrix powers")
        return result

    def sum_product(self, tables, expr, *, check=True):
        """Sum an integer formula over all independent row selections."""
        from .sum_query import _validate, sum_product
        if self.strategy == "direct":
            from ._formula_check import scalar
            _validate(tables, (), 0, expr, check, True)
            return scalar(tables, expr)
        result = sum_product(tables, expr, check=check)
        if self.verify:
            from ._formula_check import scalar
            if type(result) is not int or result != scalar(tables, expr):
                raise AssertionError("formula sum differs from the independent calculation")
        return result

    def grouped_totals(self, tables, edges, group, expr, *, check=True):
        """Group counts and formula sums over a tree of field comparisons."""
        from .sum_query import _validate, grouped_totals
        if self.strategy == "direct":
            from ._formula_check import oracle
            _validate(tables, edges, group, expr, check)
            return oracle(tables, edges, group, expr)
        result = grouped_totals(tables, edges, group, expr, check=check)
        if self.verify:
            from ._formula_check import oracle
            if result != oracle(tables, edges, group, expr):
                raise AssertionError("grouped totals differ from the independent calculation")
        return result

    def sum_query(self, source, data, *, check=True):
        """Plan and sum a restricted comprehension without running its source."""
        from .sum_query import _query_input
        tables, edges, expr = _query_input(source, data)
        if all(e[2] == "*" for e in edges):
            return self.sum_product(tables, expr, check=check)
        totals = self.grouped_totals(tables, edges, 0, expr, check=check)
        return sum(s for _, _, s in totals)

    def rank_columns(self, rows, primary, secondary, limit=None):
        """Rank by zero-based tuple fields, pure callbacks or a mixture.

        Callbacks and fields follow the contract of speedups.columns.
        Verification performs an additional complete eager ranking.
        """
        from .columns import _bundled_strategy, _direct_columns, rank_columns
        if self.strategy == "direct":
            return _direct_columns(rows, primary, secondary, limit)
        fn = rank_columns
        if self._native is not None:
            from .first import _Bundled
            if isinstance(self._native, _Bundled):
                fn = _bundled_strategy
        result = fn(rows, primary, secondary, limit)
        if self.verify:
            expected = _direct_columns(rows, primary, secondary, limit)
            if (type(result) is not tuple or len(result) != len(expected) or
                    any(a is not b for a, b in zip(result, expected))):
                raise AssertionError("column ranking differs from stable direct evaluation")
        return result

    def rank_once(self, rows, primary, secondary, limit=None):
        """Select a stable two-key prefix of a tuple, preserving row identity.

        Pure, total key callbacks return homogeneous exact ints, strings or
        bytes. Verification runs an additional eager evaluation.
        """
        from .order import _direct, rank_once, rank_bundled
        if self.strategy == "direct":
            return _direct(rows, primary, secondary, limit)
        fn = rank_once
        if self._native is not None:
            from .first import _Bundled
            if isinstance(self._native, _Bundled):
                fn = rank_bundled
        result = fn(rows, primary, secondary, limit)
        if self.verify:
            expected = _direct(rows, primary, secondary, limit)
            if (type(result) is not tuple or len(result) != len(expected) or
                    any(a is not b for a, b in zip(result, expected))):
                raise AssertionError("ranking differs from stable direct evaluation")
        return result

    def first_integers(self, score, post, payload, *, k=None):
        """Compute one (initial pairs, frames) integer job without calibration.

        Each frame contains (absolute replacements, items). Empty initial
        fields mean score(item), otherwise use score(item, read).
        """
        if k is not None:
            if type(k) is not int:
                raise TypeError("k must be a plain integer")
            if not 1 <= k <= maxsize:
                raise ValueError("expected a positive k that fits a frame")
        factory = self._native.program if self._native else None
        first = getattr(factory, "first", None)
        if first is None or self.strategy == "direct" or self.capacity < 2048:
            from ._integers import first_job
            return first_job(self, score, post, payload, k)
        try:
            result = first(score, post, 0 if k is None else k, payload)
        except StopIteration as exc:
            raise RuntimeError("callback raised StopIteration") from exc
        if self.verify:
            from ._integers import first_job
            if result != first_job(Accelerator(strategy="direct"), score, post, payload, k):
                raise AssertionError("first integer job differs from direct evaluation")
        return result

    def integers(self, score, post, initial=None, k=None):
        """Specialize two pure integer stages and optional stable ranking."""
        from ._integers import IntegerProgram
        return IntegerProgram(score, post, initial, k, self)

    def map(self, function, *, key=None) -> Program:
        """Apply a pure function to each item and preserve its position."""
        return Program(self, _stage(function, key), None)

    def watch(self, function, initial, *, key=None) -> Program:
        """Track the fields each function(item, read) actually observes."""
        return Program(self, _stage(function, key), _fields(initial))

    @staticmethod
    def build(directory):
        """Explicitly compile the optional change detector and ranking engine."""
        from .fastwords import build
        return build(directory)

    @staticmethod
    def build_all(directory):
        """Build every optional CPython engine in a new or empty directory."""
        from ._extensions import build_all
        return build_all(directory)

    @classmethod
    def from_bundled(cls, **settings):
        """Use the matching wheel's prebuilt integer and ranking extensions."""
        instance = cls(**settings)
        from .first import _Bundled
        instance._native = _Bundled()
        return instance

    @classmethod
    def from_native(cls, diff_path=None, top_path=None, program_path=None,
                    query_path=None, row_path=None, object_path=None, edit_path=None, **settings):
        """Load trusted files for the current interpreter, keeping portable fallbacks."""
        from ._extensions import load
        instance = cls(**settings)
        instance._native = load(diff_path, top_path, program_path, query_path,
                                row_path, object_path, edit_path)
        return instance

    def bounds(self, old, new, *window):
        """Locate the differing windows in two bytes or Unicode values."""
        if self._native and self._native.bounds:
            return self._native.bounds(old, new, *window)
        from .fastdiff import bounds
        return bounds(old, new, *window)

    def rank(self, initial, k):
        """Maintain ordered IDs from batches of explicit score edits."""
        if self._native and self._native.top:
            return self._native.top(initial, k)
        from .ranking import TopK
        return TopK(initial, k)

    def _words(self):
        if self._native and self._native.words:
            return self._native.words
        from .words import WordRanking
        return WordRanking

    def words(self, vocabulary, k):
        """Track the k leading word IDs across complete byte snapshots."""
        return self._words()(vocabulary, k)

    def words_from_first(self, document, k):
        """Fix a vocabulary from the first snapshot and initialize its ranking."""
        return self._words().from_first(document, k)

    def compile(self, source, flags=0):
        """Return a native regular expression for a trusted pattern."""
        if self.strategy == "direct":
            from re import compile
            return compile(source, flags)
        from ._search import compile_auto
        return compile_auto(source, flags)

    def search(self, source, flags=0):
        """Search batches of complete documents for a trusted pattern."""
        from ._search import Search
        return Search(source, flags, strategy=self.strategy, verify=self.verify,
                      capacity=self.capacity)

    def scan(self, table, weights=None, *, start=0):
        """Run a weighted byte automaton on complete snapshots or local edits."""
        from ._scan import Scan
        mode = "indexed" if self.strategy == "reuse" else self.strategy
        return Scan(table, weights, start=start, strategy=mode, verify=self.verify)

    def edits(self, project, merge, identity):
        """Maintain an ordered reduction across snapshots and explicit splices."""
        from ._edited import Edited
        native = self._native.edits if self._native else None
        return Edited(project, merge, identity, strategy=self.strategy,
                      capacity=self.capacity, verify=self.verify, native=native)

    def documents(self, scan, merge):
        """Reduce edited byte snapshots with an associative summary function."""
        from ._documents import Documents
        return Documents(scan, merge, strategy=self.strategy, verify=self.verify)

    @staticmethod
    def graph():
        """Build a dependency graph for explicitly connected operations."""
        from .graph import Graph
        return Graph()

    def queries(self, initial, count, compute):
        """Track conditional dependencies among numbered queries."""
        if self._native and self._native.queries:
            return self._native.queries(initial, count, compute)
        from .nested import NestedQueries
        return NestedQueries(initial, count, compute)

    def rows(self, names):
        """Create a writer for fixed, sorted name/value rows with a final LF."""
        if self._native and self._native.rows:
            return self._native.rows(names)
        from .fixed import FixedRows
        return FixedRows(names)

    def objects(self):
        """Create a checked flat UTF-8 JSON object writer."""
        if self._native and self._native.objects:
            return self._native.objects()
        from ._output import Objects
        return Objects()

    @staticmethod
    def snapshots():
        """Encode complete sorted rows from a versioned mapping."""
        from .snapshots import SnapshotEncoder
        return SnapshotEncoder()

    @staticmethod
    def intervals(intervals):
        """Build one index for repeated point and window utilization queries."""
        from .intervals import IntervalIndex
        return IntervalIndex(intervals)

    @staticmethod
    def ranges(samples):
        """Build one index for repeated range counts and ordered statistics."""
        from .ranges import RangeIndex
        return RangeIndex(samples)

    @staticmethod
    def paths(root):
        """Index paths relative to a stable directory tree."""
        from .pathindex import PathIndex
        return PathIndex(root)

    @staticmethod
    def byte_pair(first, second, library=None):
        """Count two byte values together with an optional trusted library."""
        from .bytepair import BytePair
        return BytePair(first, second, library)

    @staticmethod
    def prepare(direct, build, prepared, *, build_cost, quote):
        """Pay for a reusable index only after sufficient potential savings."""
        from .queries import AdaptiveQuery
        return AdaptiveQuery(direct, build, prepared, build_cost=build_cost, quote=quote)

    def fetch(self, load, *, concurrency=16, ttl=0):
        """Share identical asynchronous loads in one event loop."""
        from .flight import SingleFlight
        if not self.capacity and ttl:
            raise ValueError("a positive ttl requires capacity")
        return SingleFlight(load, concurrency=concurrency, ttl=ttl,
                            max_entries=max(1, self.capacity))
