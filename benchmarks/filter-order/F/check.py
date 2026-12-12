"""Black-box checks for ordered filtering with three pure Boolean tests."""


if __package__:
    from .order import run
else:
    from order import run


class _Opaque:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("tested the truth of a row")

    def __eq__(self, other):
        raise AssertionError("compared rows")

    __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __eq__


class _Test(_Opaque):
    """The filter only needs permission to call a predicate."""

    __slots__ = ("evaluate",)

    def __init__(self, evaluate):
        self.evaluate = evaluate

    def __call__(self, row):
        return self.evaluate(row)


def _check(run, rows, masks, *, repeat=False):
    """Each bit of a mask gives one predicate's answer for a row."""
    original = tuple(rows)
    assert len(original) == len(masks) and original
    expected = [x for x, mask in zip(original, masks) if mask == 7]
    by_identity = {}
    for row, mask in zip(original, masks):
        entry = by_identity.setdefault(id(row), [row, mask, 0])
        assert entry[0] is row and entry[1] == mask
        entry[2] += 1

    def predicate(j):
        def test(row):
            token = id(row)
            entry = by_identity.get(token)
            if entry is None or entry[0] is not row:
                unexpected.append(token)
                return False
            calls[token][j] += 1
            return bool(entry[1] & (1 << j))
        return test

    predicates = tuple(_Test(predicate(j)) for j in range(3))
    for _ in range(2 if repeat else 1):
        calls = {k: [0, 0, 0] for k in by_identity}
        unexpected = []
        result = run(predicates, rows)
        assert not unexpected, "substituted input"
        assert type(result) is list and len(result) == len(expected)
        assert all(a is b for a, b in zip(result, expected)), "wrong order or identity"
        assert len(rows) == len(original) and all(a is b for a, b in zip(rows, original))
        for k, (_, mask, multiplicity) in by_identity.items():
            counts = calls[k]
            assert max(counts) <= multiplicity, "duplicate predicate evaluation"
            if mask == 7:
                assert counts == [multiplicity]*3, "unverified match"
            else:
                # Alias positions are indistinguishable to the callbacks.
                # Each one still needs a false witness, in aggregate.
                failures = sum(c for j, c in enumerate(counts) if not mask & (1 << j))
                assert failures == multiplicity, "each rejection should stop at its first false"


def _distinct(run, masks):
    _check(run, [_Opaque() for _ in masks], masks)


def exercise(run):
    """Exercise a filter implementation on generated, nonempty batches."""
    if not __debug__:
        raise RuntimeError("enable assertions for the filter checks")
    for mask in range(8):
        _distinct(run, [mask])
        _distinct(run, [mask]*65)
        for other in range(8):
            _distinct(run, [mask, other])

    # Equal and unhashable rows may have different outcomes. Reuse the same
    # input with the same tests, then with a different truth table.
    rows = [[0, [1, 2]] for _ in range(129)]
    for shift in (0, 1, 7):
        _check(run, rows, [(i+shift) % 8 for i in range(len(rows))], repeat=True)
        assert all(row == [0, [1, 2]] for row in rows), "row contents changed"
    empty = [[] for _ in range(37)]
    _check(run, empty, [7, 6, 5, 3]*9+[7])
    assert all(row == [] for row in empty)
    _check(run, [None, False, 0, 1, True, "", (), None], [7, 5, 7, 6, 7, 3, 7, 7])

    aliases = [_Opaque() for _ in range(8)]
    masks = [7, 3, 7, 7, 6, 0, 2, 5, 1, 4, 3]*13
    _check(run, [aliases[mask] for mask in masks], masks, repeat=True)

    for edge in (4, 8, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 1024, 2048,
                 3072, 4096, 8192):
        for n in (edge-1, edge, edge+1):
            masks = [(i*5 + i//11) % 8 for i in range(n)]
            masks[0] = masks[-1] = 7
            _distinct(run, masks)

    # Each phase has a different sole reason for rejection.
    _distinct(run, [7]*67 + [6]*129 + [5]*257 + [3]*513 + [0]*33 + [7]*17)
    _distinct(run, [0]*511 + [7, 3, 5, 6]*97 + [7]*251)
    for mask in range(8):
        _distinct(run, [mask]*513)


if __name__ == "__main__":
    exercise(run)
    print("Filter results, input identities and per-position decisions passed.")
