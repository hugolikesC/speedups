"""Cross-check scalar, precompiled and suffix evaluation."""

from itertools import product
import trial


def restricted(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for v in value:
            restricted(v, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool) or value is None


def check(payload):
    restricted(payload)
    old = trial.optimized(payload)
    expected = trial.direct(payload)
    assert type(old) is tuple and all(type(v) is int for v in old)
    assert old == trial.strong(payload) == expected
    kind, rows = payload
    assert trial.optimized((kind, rows[::-1])) == expected[::-1]
    assert trial.direct(payload) == old
    return old


def visit_counts(payload):
    """Independently count event visits under the documented admission rule."""
    kind, series = payload
    table = trial._tables(kind)
    total = after_reset = backward = fallback = misses = 0
    for _, stream in series:
        n = len(stream)
        total += n
        after_reset += n - 1 - stream.rfind(0)
        limit = min(n // 16, 128) if misses < 2 else 0
        suffix = tuple(range(len(table[0])))
        for i in range(1, limit + 1):
            suffix = tuple(suffix[t] for t in table[stream[-i]])
            backward += 1
            if len(set(suffix)) == 1:
                misses = 0
                break
        else:
            end = n - limit
            fallback += end - 1 - stream.rfind(0, 0, end)
            misses += int(limit > 0)
    return total, after_reset, backward, fallback


def boundaries():
    for kind, size, top in (("stock", 13, 6), ("wrap", 25, 12), ("sensor", 16, 16)):
        check((kind, ()))
        # Every input state for every two-event transition, including resets.
        pairs = tuple(bytes(p) for p in product(range(top + 1), repeat=2))
        check((kind, tuple((s, p) for s in range(size) for p in pairs)))
        for n in (0, 1, 15, 16, 17, 31, 32, 33, 127, 128, 2047, 2048, 2049):
            raw = bytes(1 + (7 * i + n) % top for i in range(n))
            variants = [raw]
            for offset in (0, n - 1, n - n // 16, n - n // 16 - 1):
                if 0 <= offset < n:
                    variants.append(raw[:offset] + b'\0' + raw[offset + 1:])
            check((kind, tuple((s, v) for v in variants for s in (size - 1, 0, 1))))

    # A width of 7 maps both 0 and 24 to 7 but maps 1 to 9.
    assert check(("wrap", ((0, bytes(14) + bytes((1, 7))),))) == (9,)
    paired = bytes((3, 6)) * 1024
    assert check(("stock", ((12, paired), (4, paired), (0, paired)))) == (9, 4, 0)


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    boundaries()
    first = trial.cases(1)
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert list(cases) == ["first", "second", "third", "adverse"]
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert seed == 1 or payload != first[name]
            output = check(payload)
            restricted(output)
            assert max(len(repr(payload)), len(repr(output))) < 2**20
            print(seed, name, *visit_counts(payload))
    print("OK")


if __name__ == "__main__":
    main()
