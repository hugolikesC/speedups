"""Standalone positive and negative controls for audit.exercise."""

import gc
import sys

from audit import exercise


class _Whole:
    __slots__ = ("scan",)

    def __init__(self, scan, merge):
        self.scan = scan

    def apply(self, data):
        return self.scan(data)


class _Chunks:
    def __init__(self, scan, merge):
        self.scan = scan
        self.merge = merge
        self.cache = {}

    def apply(self, data):
        out = self.scan(b"")
        width = 1 if len(data) < 16 else 2048
        cache = {}
        for start in range(0, len(data), width):
            part = data[start:start + width]
            value = self.cache[part] if part in self.cache else self.scan(part)
            cache[part] = value
            out = self.merge(out, value)
        self.cache = cache
        return self.merge(out, self.scan(b""))


class _WrongOrder(_Chunks):
    def apply(self, data):
        return self.merge(self.scan(data[1:]), self.scan(data[:1]))


class _DropNone(_Chunks):
    def apply(self, data):
        a, b = self.scan(data[:1]), self.scan(data[1:])
        return b if a is None else a if b is None else self.merge(a, b)


class _Stale(_Chunks):
    def apply(self, data):
        key = len(data), data[:32], data[-32:]
        if key not in self.cache:
            self.cache = {key: self.scan(data)}
        return self.cache[key]


class _Cyclic(_Whole):
    __slots__ = ("loop",)

    def __init__(self, scan, merge):
        super().__init__(scan, merge)
        self.loop = self


class _LeakedBox(_Whole):
    __slots__ = ()

    def apply(self, data):
        value = self.scan(data)
        if data == b"ab":
            loop = [value]
            loop.append(loop)
        return value


def _reject(factory, error, fragment=""):
    before = gc.isenabled()
    try:
        exercise(factory)
    except error as exc:
        if fragment not in str(exc):
            raise
    else:
        raise AssertionError(f"invalid factory passed: {factory}")
    if before != gc.isenabled():
        raise AssertionError("GC setting changed on failure")


def _inspect(operation):
    def make(scan, merge):
        def apply(data):
            answer = scan(data)
            operation(answer)
            return answer
        return _Whole(apply, merge)
    return make


def _hash_callback(scan, merge):
    return {scan: _Whole(scan, merge)}[scan]


def _shared():
    cache = {}

    def make(scan, merge):
        def apply(data):
            if data not in cache:
                cache[data] = scan(data)
            return cache[data]
        return _Whole(apply, merge)
    return make


def main():
    before = gc.isenabled()
    counts = exercise(_Whole)
    if gc.isenabled() != before:
        raise AssertionError("GC setting changed on success")
    gc.disable()
    try:
        if exercise(_Chunks) != counts or gc.isenabled():
            raise AssertionError("coverage mismatch or GC was reenabled")
    finally:
        if before:
            gc.enable()

    _reject(_WrongOrder, AssertionError, "wrong answer")
    _reject(_DropNone, AssertionError, "wrong answer")
    _reject(_Stale, AssertionError, "wrong answer")
    _reject(_shared(), AssertionError, "foreign")
    _reject(_inspect(bool), AssertionError, "opaque")
    _reject(_inspect(lambda x: x == x), AssertionError, "opaque")
    _reject(_inspect(hash), TypeError, "unhashable")
    _reject(_hash_callback, TypeError, "unhashable")
    if (sys.implementation.name == "cpython" and "t" not in getattr(sys, "abiflags", "")
            and "free-threading" not in sys.version):
        if counts["release_checks"] != counts["engines"]:
            raise AssertionError("missing teardown checks")
        _reject(_Cyclic, AssertionError, "scan survived")
        _reject(_LeakedBox, AssertionError, "summary owner survived")
    print("passed", counts)


if __name__ == "__main__":
    main()
