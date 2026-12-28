"""Checked, two-stage integer programs with bounded storage and optional native execution."""
from __future__ import annotations

from sys import maxsize, modules as _modules

# Preserve the module's previous star import while deferring diagnostic types.
__all__ = ("annotations", "lru_cache", "maxsize", "NamedTuple", "IntegerStats",
           "first_job", "IntegerProgram")


def __dir__():
    return sorted(globals().keys() | set(__all__) | {"NamedTuple"})


def __getattr__(name):
    if name == "lru_cache":
        from functools import lru_cache
        return globals().setdefault(name, lru_cache)
    if name not in ("IntegerStats", "NamedTuple"):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from typing import NamedTuple
    if name == "NamedTuple":
        return NamedTuple

    class IntegerStats(NamedTuple):
        inputs: int = 0
        evaluations: int = 0
        downstream: int = 0
        strategy: str = "empty"

        # Keep the original import path for repr and pickle.
        __qualname__ = "IntegerStats"

    # Concurrent first readers must agree on the same exported type.
    return globals().setdefault(name, IntegerStats)


def _integer(value):
    if type(value) is not int:
        raise TypeError("expected a plain integer")
    return value


def _field(name):
    if type(name) is not str:
        raise TypeError("field names must be plain strings")
    if not name:
        raise ValueError("field names must be nonempty")
    return name


def _initial(initial):
    if initial is None:
        return None
    if type(initial) is not dict:
        raise TypeError("initial must be a plain dict or None")
    return {_field(name): _integer(value) for name, value in initial.items()}


def _validate(items, changes, fields, k, previous=None):
    if type(items) is not tuple or type(changes) is not dict:
        raise TypeError("expected a plain tuple and a plain dictionary")
    if k is not None and len(items) < k:
        raise ValueError("fewer positions than k")
    if items is not previous and items:
        for item in items:
            if type(item) is not int:
                raise TypeError("items must be plain integers")
    if not changes:
        return {}
    changed = {}
    for name, value in changes.items():
        _field(name)
        if fields is None or name not in fields:
            raise KeyError(name)
        if _integer(value) != fields[name]:
            changed[name] = value
    return changed


def _order(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _watched(score, item, fields, watchers):
    # A fresh function per miss gives a captured reader a finite lifetime.
    # A swallowed KeyError must never yield an incompletely tracked answer.
    failed = False

    def read(field_name):
        nonlocal failed
        if fields is None:
            raise RuntimeError("read expired")
        if failed:
            raise RuntimeError("an earlier read failed")
        try:
            value = fields[_field(field_name)]
            if watchers is not None:
                watchers[field_name].add(item)
            return value
        except BaseException:
            failed = True
            raise

    try:
        raw = score(item, read)
        if failed:
            raise RuntimeError("score suppressed an invalid read")
        return _integer(raw)
    finally:
        fields = watchers = None


def _direct(score, post, items, fields, k):
    if fields is None:
        intermediate = tuple(map(score, items))
        if len(intermediate) != len(items):
            raise RuntimeError("score raised StopIteration")
        _validate(intermediate, {}, None, None)
        values = tuple(map(post, intermediate))
        if len(values) != len(items):
            raise RuntimeError("post raised StopIteration")
        _validate(values, {}, None, None)
    else:
        values = tuple(_integer(post(_watched(score, i, fields, None))) for i in items)
    return _order(values, k)


class _Index(dict):
    """A bounded generation of item answers, plus field-to-item notifications."""

    def __init__(self, score, post, fields, capacity):
        self.score, self.post = score, post
        self.fields, self.capacity = fields, capacity
        self.subscribers = {name: set() for name in fields}
        self.admitted = self.evaluations = 0

    def _flush(self):
        self.clear()
        for group in self.subscribers.values():
            group.clear()
        self.admitted = 0

    def __missing__(self, item):
        # Old subscriptions can cause extra invalidations after a branch
        # changes. Counting admissions, including refreshes, bounds those
        # historical edges regardless of how long the stream lives.
        if self.admitted == self.capacity:
            self._flush()
        raw = _watched(self.score, item, self.fields, self.subscribers)
        result = self.post(raw)
        self[item] = result
        self.admitted += 1
        self.evaluations += 1
        return result

    def update_fields(self, updated):
        for name in updated:
            group = self.subscribers[name]
            for item in group:
                self.pop(item, None)
            group.clear()


class _Portable:
    """Portable implementation. The outer object handles failures and reentry."""

    def __init__(self, score, post, initial, k, capacity, adaptive):
        self.score = score
        self.post = post
        self.fields = initial  # validated private dictionary, replaced on writes
        self.k, self.cap, self.adaptive = k, min(capacity, maxsize), adaptive
        self.clear()

    def clear(self):
        self.stats = (0, 0, 0, "empty")
        self.previous = self.reply = self.index = self.cache = None
        self.bypassed = 0
        if not self.cap:
            return
        from functools import lru_cache
        # Closures capture callbacks, never this stream, to permit prompt release.
        score, post = self.score, self.post

        @lru_cache(maxsize=self.cap)
        def transform(raw):
            return _integer(post(raw))

        self.transform = transform
        if self.fields is None:
            @lru_cache(maxsize=self.cap)
            def value(item):
                return transform(_integer(score(item)))
            self.cache = value
        else:
            self.index = _Index(score, transform, self.fields, self.cap)

    def _skip(self, items):
        if not self.cap:
            return True
        inputs, evaluations, downstream, _ = self.stats
        if (not self.adaptive or self.bypassed >= 3 or len(items) < 64 or
                inputs < 32 or evaluations * 4 < inputs * 3 or
                downstream * 3 < inputs):
            return False
        probe = set(items[::len(items) // 16][:16])
        if len(probe) < 15:
            return False
        if self.index is not None:
            return sum(i in self.index for i in probe) < 2
        return self.previous is None or len(probe.intersection(self.previous[:128])) < 2

    def apply(self, items, changes):
        edited = _validate(items, changes, self.fields, self.k, self.previous)
        n = len(items)
        if not edited and self.previous == items:
            self.stats = (n, 0, 0, "replay")
            self.bypassed = 0
            return self.reply

        if edited:
            if self.index is not None:
                self.index.update_fields(edited)
            old = self.fields
            self.fields = old | edited
            if self.index is not None:
                self.index.fields = self.fields
        try:
            if self._skip(items):
                reply = _direct(self.score, self.post, items, self.fields, self.k)
                self.bypassed += 1
                self.stats = (n, n, n, "direct")
                self.previous = self.reply = None
                return reply
            before = self.transform.cache_info().misses
            if self.index is None:
                misses = self.cache.cache_info().misses
                values = tuple(map(self.cache, items))
                calls = self.cache.cache_info().misses - misses
            else:
                self.index.evaluations = 0
                values = tuple(map(self.index.__getitem__, items))
                calls = self.index.evaluations
            if len(values) != n:
                raise RuntimeError("callback raised StopIteration")
            reply = _order(values, self.k)
            posts = self.transform.cache_info().misses - before
            self.stats = (n, calls, posts, "reuse")
            self.bypassed = 0
            # In plain mode the last n calls leave all frame keys in the LRU.
            # For watched batches a generation flush may have dropped some.
            if 0 < n <= self.cap and (self.index is None or
                                     all(i in self.index for i in items)):
                self.previous, self.reply = items, reply
            else:
                self.previous = self.reply = None
            return reply
        except BaseException:
            if edited:
                self.fields = old
            prior = self.stats
            self.clear()
            self.stats = prior
            raise


def _pairs(pairs):
    if type(pairs) is not tuple:
        raise TypeError("expected plain tuple of field assignments")
    result = {}
    for pair in pairs:
        if type(pair) is not tuple or len(pair) != 2:
            raise TypeError("expected a plain field pair")
        name, value = pair
        if _field(name) in result:
            raise ValueError("duplicate field name")
        result[name] = _integer(value)
    return result


def first_job(engine, score, post, payload, k):
    """Use a fresh regular integer stream without retaining it after the call."""
    if type(payload) is not tuple or len(payload) != 2 or type(payload[1]) is not tuple:
        raise TypeError("expected a pair of initial assignments and frames")
    initial, frames = payload
    state = _pairs(initial)
    apply = engine.integers(score, post, state or None, k).apply
    results = []
    for row in frames:
        if type(row) is not tuple or len(row) != 2:
            raise TypeError("expected a pair of assignments and items")
        changes, items = row
        results.append(apply(items, _pairs(changes)))
    return tuple(results)


class IntegerProgram:
    """An integer-only stream of score, post and optional ordered top-k."""

    def __init__(self, score, post, initial, k, engine, *, output=None):
        if not callable(score) or not callable(post):
            raise TypeError("score and post must be callable")
        if k is not None and not 1 <= _integer(k) <= maxsize:
            raise ValueError("expected a positive k that fits a frame")
        self._score, self._post, self._k = score, post, k
        self._initial = _initial(initial)
        self._engine, self._output = engine, output
        self._guard = engine.verify or output is not None
        self._capacity = 0 if engine.strategy == "direct" else engine.capacity
        self._adaptive = engine.strategy == "auto"
        self._verify = engine.verify
        self._factory = engine._native.program if engine._native else None
        self._busy = False
        self.reset()

    def _make(self, fields):
        factory = self._factory or _Portable
        return factory(self._score, self._post, fields, self._k, self._capacity,
                       adaptive=self._adaptive)

    @property
    def backend(self):
        return "native" if self._factory else "python"

    @property
    def fields(self):
        """A private copy of committed fields or None for a plain map."""
        if self._busy:
            raise RuntimeError("program is already in use")
        if self._guard:
            fields = self._shadow
        elif self._factory:
            return self._program.fields  # The native getter already made a copy.
        else:
            fields = self._program.fields
        return None if fields is None else fields.copy()

    @property
    def stats(self):
        if self._guard:
            if type(self._checked) is tuple:
                self._checked = _modules[__name__].IntegerStats(*self._checked)
            return self._checked
        # A native program already exposes its own record type.
        if not self._factory and type(self._program.stats) is tuple:
            self._program.stats = _modules[__name__].IntegerStats(*self._program.stats)
        return self._program.stats

    def emit(self, names, *, style="rows"):
        """Derive a separate terminal producing one complete JSON byte string."""
        if self._busy:
            raise RuntimeError("program is already in use")
        if self._output is not None:
            raise ValueError("emit is terminal")
        from ._output import Output
        output = Output(self._engine, names, style)
        if self._k is not None and len(names) != self._k:
            raise ValueError("expected one name per top position")
        return IntegerProgram(self._score, self._post, self.fields, self._k,
                              self._engine, output=output)

    def reset(self):
        """Drop all reuse and restore initial fields."""
        if self._busy:
            raise RuntimeError("program is already in use")
        shadow = self._initial
        if self._output is not None and not self._verify and shadow is not None:
            # This writer can update its private fixed-key snapshot in place
            # after encoding. Keep reset's initial dictionary independent.
            shadow = shadow.copy()
        self._program = self._make(self._initial)
        if self._output is not None:
            self._output.clear()
        self._shadow = shadow
        self._checked = ()

    def clear(self):
        """Drop derived work while keeping field values."""
        if self._busy:
            raise RuntimeError("program is already in use")
        if self._program is not None:
            self._program.clear()
        if self._output is not None:
            self._output.clear()
        self._checked = ()

    def apply(self, items, changes=None):
        """Return scores, ranked positions or the complete encoded reply."""
        if self._busy:
            raise RuntimeError("program is already in use")
        if changes is None:
            changes = {}
        self._busy = True
        try:
            if not self._guard:
                return self._program.apply(items, changes)

            # The inner program can succeed before verification or encoding
            # fails. Only the outer snapshot is committed during this window.
            prior = fields = self._shadow
            if self._verify:
                updates = _validate(items, changes, prior, self._k)
                fields = prior | updates if updates else prior
                expected = _direct(self._score, self._post, items, fields, self._k)
            if self._program is None:
                self._program = self._make(prior)
            try:
                reply = self._program.apply(items, changes)
                if self._verify:
                    if (type(reply) is not tuple or any(type(x) is not int for x in reply)
                            or reply != expected):
                        raise AssertionError("integer program disagrees with direct evaluation")
                counters = tuple(self._program.stats)
                if self._output is not None:
                    reply = self._output.encode(reply)
                    if not self._verify and changes:
                        # The backend validated each existing key and integer.
                        fields.update(changes)
            except BaseException:
                # Rebuild lazily. Construction here could mask the original
                # error or leave the newly computed fields visible on retry.
                self._program = None
                if self._output is not None:
                    self._output.clear()
                raise
            self._shadow, self._checked = fields, counters
            return reply
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
        finally:
            self._busy = False

    __call__ = apply
