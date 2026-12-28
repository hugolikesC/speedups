"""Deterministic differential checks for both top-k controls."""

from random import Random

from controls import Basic, Whole


def expected(scores, k):
    # Group equal scores in ID order and rank only the distinct scores.
    groups = {}
    for item, score in enumerate(scores):
        groups.setdefault(score, []).append(item)
    order = []
    for score in sorted(groups, reverse=True):
        order.extend(groups[score])
        if len(order) >= k:
            return tuple(order[:k])


def exercise(spec, requests):
    initial, k = spec
    scores = list(initial)
    controls = (Whole(spec), Basic(spec))
    saved = []
    previous = [None, None]
    for request in requests:
        for item, score in request:
            scores[item] = score
        want = expected(scores, k)
        for i, control in enumerate(controls):
            answer = control.apply(request)
            assert type(answer) is tuple and all(type(x) is int for x in answer)
            assert answer == want, (request, answer, want)
            if not request and previous[i] is not None:
                assert answer is previous[i]
            previous[i] = answer
            saved.append((answer, want))
    return saved


def interleave(factory):
    spec = ((8, 8, 7, -1), 2)
    left, right = factory(spec), factory(spec)
    old = left.apply(())
    assert left.apply(((3, 9),)) == (3, 0)
    assert right.apply(((1, 7),)) == (0, 1)
    assert left.apply(((0, 0),)) == (3, 1)
    assert right.apply(()) == (0, 1)
    del left, right
    assert old == (0, 1)


def main():
    limit = 10**12
    saved = []
    for factory in (Whole, Basic):
        interleave(factory)
    saved.extend(exercise(((0,), 1), [(), ((0, -limit),), (), ((0, limit),)]))
    initial = (0,) * 7
    batches = [
        (), (), ((6, 0),), ((6, limit), (0, -limit), (4, limit)),
        ((3, limit), (1, limit), (4, -limit)), (),
        tuple((i, -limit) for i in reversed(range(7))), (),
    ]
    for k in range(1, 8):
        saved.extend(exercise((initial, k), batches))

    for seed in (1, 2):
        rng = Random(seed)
        n = 2048
        initial = tuple(int(17 * rng.random()) - 8 for _ in range(n))
        batches = [()]
        for size in (1, 31, 0, n, 5, n // 2, 1, 0) * 8:
            ids = sorted(range(n), key=lambda _: rng.random())
            batches.append(tuple((i, int(17 * rng.random()) - 8) for i in ids[:size]))
        for k in (1, 17, 1024):
            saved.extend(exercise((initial, k), batches))

    # The engines in exercise have gone out of scope.
    assert all(answer == want for answer, want in saved)
    print("checks passed")


if __name__ == "__main__":
    main()
