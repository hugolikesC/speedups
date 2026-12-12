"""Compare direct results, dictionary reuse and independent grouping rules."""

from collections import Counter

if __package__:
    from .cases import cases
else:
    from cases import cases


def _pack_reference(row):
    """Enumerate each possible multiset in nondecreasing pack size order."""
    _, _, units, offers = row

    def options(left, start):
        if left == 0:
            yield 0, ()
        for j in range(start, len(offers)):
            size, cents = offers[j]
            if size <= left:
                for price, sizes in options(left - size, j):
                    yield cents + price, (size,) + sizes

    best = min(options(units, 0), default=None)
    if best is None:
        return None
    cost, sizes = best
    return cost, tuple(sorted(Counter(sizes).items()))


def check(seed):
    references = {
        "n-pick-zones": lambda location: location[:1],
        "n-casepacks": _pack_reference,
        "n-kit-counts": lambda picks: tuple(sorted(Counter(picks).items())),
    }
    batches = list(cases(seed))
    if len(batches) != 3 or set(references) != {batch[0] for batch in batches}:
        raise AssertionError("expected three named batches")
    for name, fn, make_items, key in batches:
        rows, fresh = make_items(), make_items()
        if type(rows) is not list or type(fresh) is not list or rows != fresh:
            raise AssertionError((name, "changed values"))
        if len({id(r) for r in rows + fresh}) != 2 * len(rows):
            raise AssertionError((name, "shared row instances"))
        direct = [fn(r) for r in rows]
        cache = {}
        for i, r in enumerate(fresh):
            k = r if key is None else key(r)
            if k not in cache:
                cache[k] = fn(r)
            if cache[k] != direct[i] or direct[i] != references[name](r):
                raise AssertionError((name, i, "result mismatch"))
        if rows != fresh or rows != make_items():
            raise AssertionError((name, "input mutated"))
        if name == "n-kit-counts":
            for start in range(0, len(rows), 384):
                frequencies = Counter(rows[start:start + 384])
                if Counter(frequencies.values()) != {1: 192, 16: 12}:
                    raise AssertionError((name, start, "unexpected group sizes"))
        print(f"{name} passed for {len(rows)} items and {len(cache)} distinct keys")


if __name__ == "__main__":
    check(42)
