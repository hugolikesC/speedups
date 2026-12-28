"""Replay the audit against a slice-based reference and deliberate faults."""

from audit import exercise


class _Slices:
    def __init__(self, spec, edit=None):
        if (type(spec) is not tuple or not 1 <= len(spec) <= 2**31
                or any(type(v) is not int or abs(v) > 10**9 for v in spec)):
            raise ValueError("invalid spec from audit")
        self.spec = spec
        self.edit = edit

    def apply(self, request):
        if type(request) is not tuple or len(request) > 80:
            raise ValueError("invalid test batch")
        answers = []
        for span in request:
            if type(span) is not tuple or len(span) != 2:
                raise ValueError("invalid interval")
            left, right = span
            if (type(left) is not int or type(right) is not int
                    or not 0 <= left <= right <= len(self.spec)):
                raise ValueError("invalid bounds")
            part = self.spec[left:right]
            if not part:
                answers.append((None, None))
            else:
                value = min(part)
                answers.append((value, left + part.index(value)))
        reply = tuple(answers)
        return reply if self.edit is None else self.edit(self.spec, request, reply)


class _Tuple(tuple):
    pass


class _Int(int):
    pass


class _Stale(_Slices):
    """Stop updating the reply when a fixed capacity is reached."""

    def __init__(self, spec):
        super().__init__(spec)
        self.remaining = 64

    def apply(self, request):
        if self.remaining:
            self.remaining -= 1
            self.last = super().apply(request)
        return self.last


def _rightmost(spec, request, reply):
    return tuple((v, None if i is None else r - 1 - spec[l:r][::-1].index(v))
                 for (l, r), (v, i) in zip(request, reply))


def _relative(spec, request, reply):
    return tuple((v, None if i is None else i - l)
                 for (l, r), (v, i) in zip(request, reply))


def _fields(value_type, index_type):
    def edit(spec, request, reply):
        return tuple((v, i) if i is None else (value_type(v), index_type(i))
                     for v, i in reply)
    return edit


def _reject(name, make):
    try:
        exercise(make)
    except AssertionError:
        return
    raise AssertionError(f"audit accepted {name}")


def main():
    toy = _Slices((8, -2, -2, 5))
    old = toy.apply(((1, 3), (2, 4), (4, 4), (1, 3)))
    toy.apply(((0, 1),))
    del toy
    if old != ((-2, 1), (-2, 2), (None, None), (-2, 1)):
        raise AssertionError("toy reply changed or incorrect")

    counts = exercise(_Slices)
    if (any(type(v) is not int or v <= 0 for v in counts.values())
            or counts["engines"] < 400 or counts["requests"] < 4000
            or counts["intervals"] < 80000 or counts["saved_checks"] < 2000):
        raise AssertionError(f"incomplete coverage {counts}")

    faults = (
        ("rightmost tie", _rightmost),
        ("slice-relative index", _relative),
        ("8-bit index", _fields(int, lambda i: i % 256)),
        ("boolean index", _fields(int, bool)),
        ("float value", _fields(float, int)),
        ("integer subclass", _fields(_Int, int)),
        ("outer list", lambda s, q, a: list(a)),
        ("outer subclass", lambda s, q, a: _Tuple(a)),
        ("inner list", lambda s, q, a: tuple(map(list, a))),
        ("inner subclass", lambda s, q, a: tuple(map(_Tuple, a))),
        ("lost duplicates", lambda s, q, a: tuple(dict.fromkeys(a))),
        ("reordered", lambda s, q, a: a[::-1]),
        ("missing empty reply", lambda s, q, a: a or None),
        ("empty sentinel", lambda s, q, a: tuple(
            (None, -1) if i is None else (v, i) for v, i in a)),
    )
    for name, edit in faults:
        _reject(name, lambda spec, edit=edit: _Slices(spec, edit))

    shared = _Slices((0,))

    def overwrite(spec):
        shared.spec = spec
        return shared

    _reject("shared mutable spec", overwrite)
    _reject("stale after 64 calls", _Stale)
    print("passed", counts, "faults rejected", len(faults) + 2)


if __name__ == "__main__":
    main()
