"""Deterministic differential checks, including saved replies."""

from random import Random

from engine import make


LIMIT = 10**12


def _check(initial, k, batches):
    spec = (initial, k)
    engines = (make(spec), make(spec))
    states = [list(initial), list(initial)]
    saved = []
    # Deliberately leave one copy unchanged on some turns.
    for step, batch in enumerate(batches):
        for side, request in ((0, batch), (1, () if step % 3 else batch)):
            scores = states[side]
            for item, new in request:
                scores[item] = new
            expected = tuple(sorted(range(len(scores)),
                                    key=lambda i: (-scores[i], i))[:k])
            reply = engines[side].apply(request)
            if (type(reply) is not tuple or any(type(i) is not int for i in reply)
                    or reply != expected):
                raise AssertionError((len(initial), k, step, side, reply[:10], expected[:10]))
            saved.append((reply, expected))
    del engines
    if any(reply != expected for reply, expected in saved):
        raise AssertionError("A saved reply changed")


def _adversarial():
    _check((0,), 1, [(), ((0, LIMIT),), ((0, -LIMIT),), ((0, -LIMIT),), ()])
    _check((7, 7, -2, 0), 2, [(), ((0, -3), (2, 7)), ((3, 7),), ((0, 7),)])

    # On ties alone, the first block must supply all eight winners.
    _check((0,) * 64, 8, [(), ((7, -1),), ((7, 0),)])
    # Expose edits below both cutoffs by dropping the old winners.
    _check((10,) * 16 + (0,) * 48, 4,
           [(), ((15, 9), (14, 8)), tuple((i, 1) for i in range(14))])

    # Move the leaders across block boundaries and into a short final block.
    n = 259
    batches = [
        (), ((15, -1),), ((14, -2), (15, -3)),
        tuple((i, -4) for i in range(14)), (),
        tuple((i, LIMIT) for i in range(31, 15, -1)),
        ((258, LIMIT), (257, LIMIT), (16, -LIMIT), (15, LIMIT)),
        tuple((i, -LIMIT) for i in range(31, 15, -1)),
        tuple((i, 0) for i in reversed(range(n))),
        tuple((i, LIMIT if i % 2 else -LIMIT) for i in range(n)),
        ((257, LIMIT), (1, -LIMIT), (0, LIMIT)), (),
    ]
    for k in (1, 2, 10, 15, 16, 17, 41, n - 1, n):
        _check((0,) * n, k, batches)

    n = 12288
    _check((0,) * n, 1024, [
        (), tuple((i, 1) for i in range(n - 1024, n)),
        tuple((i, -1) for i in range(n - 1024, n, 2)), (),
    ])


def _batches(rng, n):
    def pick(bound):
        return int(rng.random() * bound)

    for step in range(64):
        size = (0, 1, n, min(n, 7), pick(n + 1), min(n, 33))[step % 6]
        start = pick(n)
        # Alternate clustered and dispersed edits without repeating an ID.
        ids = [(start + j) % n for j in range(size)]
        if step % 2 == 0 and size:
            pool = list(range(n))
            for j in range(size):
                other = j + pick(n - j)
                pool[j], pool[other] = pool[other], pool[j]
            ids = pool[:size]
        yield tuple((i, pick(9) - 4 if step % 5 else pick(2 * LIMIT + 1) - LIMIT)
                    for i in ids)


def main():
    _adversarial()
    for seed in (1, 2):
        rng = Random(seed)
        for n in (3, 17, 65, 257, 2049):
            initial = tuple(int(rng.random() * 11) - 5 for _ in range(n))
            for k in (1, 2, min(n, 9), n // 3, n):
                _check(initial, k, _batches(rng, n))
    print("All checks passed.")


if __name__ == "__main__":
    main()
