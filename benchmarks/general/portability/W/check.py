"""Check exact ordered answers against an independent feasibility search."""

from itertools import product

from workload import cases, compute, special


class Indexed:
    """Expose only valid integer field lookups to the row operation."""

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < len(self.fields)
        return self.fields[index]

    def unsupported(self, *args):
        raise AssertionError('unexpected whole-row operation')

    __iter__ = __len__ = __bool__ = __eq__ = __hash__ = unsupported


def reference(row):
    (tier, wanted, stock, committed, reserve, approved, sealed, case,
     per_pallet, bays, spaces, grams, allowance, _, _, _) = row
    protected = committed
    if not (approved and tier in (2, 3)):
        protected += reserve
    for qty in range(wanted, 0, -1):
        if stock - qty < protected:
            continue
        whole, loose = divmod(qty, case)
        if loose and (sealed or tier in (0, 1)):
            continue
        cartons = whole + int(loose > 0)
        if tier == 0:
            loads, extra = divmod(cartons, per_pallet)
            if extra or loads > bays:
                continue
        else:
            loads = cartons
            if tier in (1, 2) and cartons > spaces:
                continue
            if tier == 3 and grams * qty > allowance:
                continue
        return qty, wanted - qty, loads
    return 0, wanted, 0


def verify(rows):
    expected = tuple(reference(row) for row in rows)
    actual = special(rows, ())
    assert type(actual) is tuple and len(actual) == len(rows)
    for row, result, truth in zip(rows, actual, expected):
        for value in (compute(Indexed(row)), compute(row), result):
            assert type(value) is tuple and value == truth
            assert all(type(x) is int for x in value)
    return actual


def boundaries():
    for tier, approved, sealed, wanted, stock, limits in product(
        range(4), range(2), range(2), (0, 1, 3, 4, 5, 11, 12, 13, 24, 25),
        (1, 3, 6, 16, 40),
        ((0, 0, 0), (1, 1, 899), (1, 2, 900), (2, 8, 1125))
    ):
        bays, spaces, allowance = limits
        yield (tier, wanted, stock, 3, 4, approved, sealed, 4, 3, bays,
               spaces, 225, allowance, 10, 20, 30)


def main():
    previous = None
    saved = []
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict and tuple(streams) == ('ordinary', 'adverse')
        assert streams == cases(seed)
        for name, payload in streams.items():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and requests == ()
            assert all(type(row) is tuple and len(row) == 16 for row in rows)
            assert all(type(x) is int and -(1 << 30) <= x < (1 << 30)
                       for row in rows for x in row)
            assert {row[0] for row in rows} == {0, 1, 2, 3}
            assert {(row[5], row[6]) for row in rows} == set(product(range(2), repeat=2))
            if previous is not None:
                assert rows != previous[name][0]
            saved.append((verify(rows), rows))
        previous = streams

    edges = tuple(boundaries())
    verify(edges)
    verify(())
    example = (3, 29, 32, 4, 12, 1, 0, 12, 6, 1, 3, 500, 10500, 1, 2, 3)
    assert verify((example,))[0] == (21, 8, 2)
    for results, rows in saved:
        assert results == tuple(reference(row) for row in rows)
    print('ok', len(saved), 'streams and', len(edges), 'boundary rows')


if __name__ == '__main__':
    main()
