"""Check byte offsets against decimal arithmetic and hand-worked examples."""

import application as app


BLOCK = 1_048_576
LIMIT = 10**15


def check_batch(items):
    blocks = tuple(map(app.prepare, items))
    direct = tuple(map(app.finish, blocks))
    actual = app.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert actual == direct
    for size, count, offset, result in zip(items, blocks, direct, actual):
        assert type(size) is int and 0 <= size <= LIMIT
        assert type(count) is int and 0 <= count <= LIMIT
        assert type(offset) is int and type(result) is int
        assert 0 <= result <= LIMIT
        assert count == size // BLOCK
        assert result == size - size % BLOCK
    return blocks


def check_generator(seed):
    # A full distinct run fixes the value of each residue across all n and k.
    basis = check_batch(app.make(seed, 8192, 8192))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (200, 199), (257, 3),
                 (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == app.make(seed, n, k)
        counts = check_batch(items)
        assert len(set(counts)) == k
        assert all(value == basis[i % k] for i, value in enumerate(counts))
        check_batch(items[1::2] + items[::2][::-1])
    return basis


def check():
    label = app.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    sizes = (0, 1, 1_048_575, 1_048_576, 1_048_577, 5_500_000, 10**15)
    counts = (0, 0, 0, 1, 1, 5, 953_674_316)
    offsets = (0, 0, 0, 1_048_576, 1_048_576, 5_242_880, 999_999_999_574_016)
    assert check_batch(sizes) == counts
    assert app.fast(sizes) == offsets
    assert check_batch(()) == ()
    check_batch(tuple(2**bit + d for bit in range(50) for d in (-1, 0, 1)))

    assert check_generator(1) != check_generator(2)
    a = app.make(1, 401, 11)
    b = app.make(2, 401, 11)
    assert a != b
    check_batch(tuple(x for pair in zip(a, reversed(b)) for x in pair))
    check_batch(sizes[::-1] + a * 5 + b * 3 + sizes)
    check_batch((5_500_000,) * 8192)
    print("File copy offset checks passed")


if __name__ == "__main__":
    check()
