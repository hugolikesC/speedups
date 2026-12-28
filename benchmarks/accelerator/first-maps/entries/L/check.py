"""Check generation, one-label conversion and full ordered batches."""

import re

import application


def _batch(items, directory):
    expected = tuple(directory[item[-2:]] for item in items)
    scalar = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple
    assert all(type(x) is int and 0 <= x <= 207 for x in scalar)
    assert all(type(x) is int for x in actual)
    assert actual == scalar == expected


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title

    # Independently enumerate the shelf in row order.
    addresses = [bytes((row, bay)) for row in b"ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                 for bay in b"12345678"]
    directory = {code: i for i, code in enumerate(addresses)}
    examples = (b"0000000000001-A1", b"0000000000008-A8", b"0000000000009-B1",
                b"0000000000087-K7", b"0000000000208-Z8")
    expected = (0, 7, 8, 86, 207)
    assert tuple(map(application.convert, examples)) == expected
    assert application.fast(examples) == expected
    assert application.fast(examples * 9) == expected * 9
    _batch((), directory)
    _batch((examples[-1],) * 256, directory)
    _batch((examples[0],) * 32 + (examples[-1],) + (examples[0],) * 32, directory)
    _batch((examples[-1], examples[0]) * 64 + (examples[0],), directory)

    datasets = []
    for seed in (1, 2):
        full = application.unique(seed, 8192)
        for n in (0, 1, 7, 31, 32, 33, 127, 208, 8192):
            labels = application.unique(seed, n)
            assert type(labels) is tuple and len(labels) == n
            assert labels == full[:n] and len(set(labels)) == n
            assert all(type(x) is bytes and re.fullmatch(rb"[0-9]{13}-[A-Z][1-8]", x)
                       for x in labels)
            _batch(labels, directory)
        assert {x[-2:] for x in full} == set(directory)
        _batch(full[::-1], directory)
        _batch(full[1::2] + full[::2], directory)
        datasets.append(full)

    first, second = datasets
    assert not set(first).intersection(second)
    _batch(first[::208], directory)       # All zero lights, different cartons.
    _batch(first[207::208], directory)    # All last lights, different cartons.
    mixed = tuple(x for pair in zip(first[::2], second[::-2]) for x in pair)
    _batch(mixed, directory)
    _batch(mixed[:20] + mixed[-10:] + mixed[:20], directory)
    print("Passed both 8192-label sets, all 208 light positions and mixed batches.")


if __name__ == "__main__":
    main()
