"""Independent flat-output checks, including versions, forks and dense pages."""

from experiment import Build, Program, Reuse, WIDTH, load, revise


def pair(i, row, option):
    return (i, row[0] * option)


def verify(engine, program, source, flat, mismatches):
    old_calls = engine.cost.calls
    actual = engine.apply(program, source)
    calls = engine.cost.calls - old_calls
    assert mismatches <= calls <= len(flat)
    assert 16 * calls <= 31 * mismatches
    assert type(actual) is tuple and all(type(page) is tuple for page in actual)
    assert tuple(x for page in actual for x in page) == tuple(
        (i, value * program.options) for i, value in enumerate(flat)
    )
    return actual, calls


def patterns():
    build = Build()
    op = Program(pair, 3)
    rows = tuple((i,) for i in range(8))
    base = load(rows, build)
    for mask in range(256):
        changes = [(i, (10+i,)) for i in range(8) if mask & (1 << i)]
        flat = tuple(i + 10 if mask & (1 << i) else i for i in range(8))
        wanted = mask.bit_count()
        edited = revise(base, changes, build)
        # Identical final references, once with a valid parent and once without.
        for target in (edited, load(edited[0].rows, build)):
            engine = Reuse()
            verify(engine, op, base, range(8), 8)
            _, calls = verify(engine, op, target, flat, wanted)
            assert calls == (wanted if wanted <= 4 else 8)


def forks():
    build = Build()
    op = Program(pair, 1)
    base = load(((1,), (2,)), build)
    a = revise(base, [(0, (3,))], build)
    b = revise(base, [(1, (4,))], build)
    engine = Reuse()
    saved, _ = verify(engine, op, a, (3, 2), 2)
    correct, _ = verify(engine, op, b, (1, 4), 2)
    # A sibling's patch applied without checking its parent gives (3, 4).
    naive = list(saved[0])
    for j in range(2):
        if b[0].mask & (1 << j):
            naive[j] = pair(j, b[0].rows[j], 1)
    assert naive == [(0, 3), (1, 4)] and tuple(naive) != correct[0]
    verify(engine, op, base, (1, 2), 1)
    verify(engine, Program(pair, -1), base, (1, 2), 2)
    del engine
    assert saved == (((0, 3), (1, 2)),)


def edges():
    build = Build()
    engine = Reuse()
    op = Program(pair, 2)
    for n in (0, 1, 31, 32, 33, 63, 64, 65):
        rows = tuple((i,) for i in range(n))
        base = load(rows, build)
        saved, _ = verify(engine, op, base, range(n), n)
        same, _ = verify(engine, op, base, range(n), 0)
        assert same is saved
        if not n:
            continue
        # Cross an update and restore the original object in the same transaction.
        restored = revise(base, [(0, (-1,)), (0, rows[0])], build)
        assert restored is base
        k = n % WIDTH or WIDTH
        changed = k // 2 + 1
        edits = [(n-i-1, (-i,)) for i in range(changed)]
        final = tuple(range(n-changed)) + tuple(range(1-changed, 1))
        updated = revise(base, edits, build)
        result, calls = verify(engine, op, updated, final, changed)
        assert calls == k
        assert all(a is b for a, b in zip(saved[:-1], result[:-1]))
        if k == 31:
            assert (calls, changed) == (31, 16)
        # Equal by value, every row fresh by identity.
        fresh = load(tuple((i,) for i in final), build)
        verify(engine, op, fresh, final, n)


if __name__ == "__main__":
    patterns()
    forks()
    edges()
    print("Passed all 256 masks with and without parent, sibling failure witness and shape edges.")
