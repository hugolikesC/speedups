"""Bounded checks on synthetic streams. Run with python3 -B check.py."""

from random import Random

from analysis import describe


def rank(scores):
    # Place each ID by counting how many other IDs precede it.
    order = [None] * len(scores)
    for i, value in enumerate(scores):
        ahead = sum(v > value or (v == value and j < i)
                    for j, v in enumerate(scores))
        order[ahead] = i
    return order


def check_stream(sample):
    (scores, k), batches = sample
    n = len(scores)
    original = batches.copy()
    order = rank(scores)
    counts = [0] * n
    last = [-2] * n
    totals = dict(n=n, k=k, requests=len(batches), output_ids=k * len(batches),
                  updates=sum(map(len, batches)), max_batch=max(map(len, batches), default=0),
                  empty_batches=batches.count(()), full_batches=sum(len(b) == n for b in batches),
                  increases=0, decreases=0, abs_score_delta=0, no_change_batches=0,
                  single_change_batches=0, max_changes=0, id_runs=0,
                  previous_batch_hits=0, repeated_batches=0, selected_changes=0,
                  entries=0, entry_batches=0, changed_positions=0, same_outputs=0,
                  cutoff_changes=0, boundary_ties=0)
    for t, batch in enumerate(batches):
        before, old = scores, order
        scores = tuple(next((v for j, v in batch if j == i), x)
                       for i, x in enumerate(before))
        order = rank(scores)
        deltas = [x - y for x, y in zip(scores, before)]
        changed = n - deltas.count(0)
        totals["increases"] += sum(d > 0 for d in deltas)
        totals["decreases"] += sum(d < 0 for d in deltas)
        totals["abs_score_delta"] += sum(map(abs, deltas))
        totals["no_change_batches"] += changed == 0
        totals["single_change_batches"] += changed == 1
        totals["max_changes"] = max(totals["max_changes"], changed)
        totals["selected_changes"] += sum(deltas[i] != 0 for i in old[:k])

        preceding = -2
        for i, _ in sorted(batch):
            totals["id_runs"] += i > preceding + 1
            preceding = i
            counts[i] += 1
            totals["previous_batch_hits"] += last[i] == t - 1
            last[i] = t
        if t and batch:
            totals["repeated_batches"] += sorted(batch) == sorted(batches[t - 1])

        exits = sum(i in order[k:] for i in old[:k])
        totals["entries"] += exits
        totals["entry_batches"] += exits > 0
        totals["changed_positions"] += sum(old.index(i) != order.index(i) for i in order[:k])
        totals["same_outputs"] += old[:k] == order[:k]
        cutoff = scores[order[k - 1]]
        totals["cutoff_changes"] += cutoff != before[old[k - 1]]
        totals["boundary_ties"] += sum(x >= cutoff for x in scores) > k

    totals["distinct_ids"] = n - counts.count(0)
    totals["max_updates_per_id"] = max(counts)
    totals["changes"] = totals["increases"] + totals["decreases"]
    totals["unchanged"] = totals["updates"] - totals["changes"]
    result = describe(sample)
    assert batches == original
    assert type(result) is dict and all(type(v) is int for v in result.values())
    assert result == totals, (result, totals)


def check():
    example = (((5, 5, 5, 1), 2), [
        (), ((3, 9), (1, 5), (2, 4)), ((2, 4), (1, 5), (3, 9)),
        ((0, 10),), ((1, 5), (0, 5), (3, 5), (2, 5)),
    ])
    saved = describe(example)
    snapshot = saved.copy()
    assert (saved["entries"], saved["changed_positions"], saved["boundary_ties"]) == (2, 5, 4)
    check_stream(example)
    limit = 10**12
    check_stream((((0,), 1), []))
    check_stream((((-limit,), 1), [(), (), ((0, limit),), (), ((0, limit),), ((0, -limit),)]))

    # Every two-batch stream on two IDs with scores in {-1, 1}.
    pairs = [(x, y) for x in (-1, 1) for y in (-1, 1)]
    singles = [((i, x),) for i in (0, 1) for x in (-1, 1)]
    full = [((0, x), (1, y)) for x, y in pairs]
    choices = [()] + singles + full + [b[::-1] for b in full]
    for initial in pairs:
        for k in (1, 2):
            for a in choices:
                for b in choices:
                    check_stream(((initial, k), [a, b]))

    for seed in (1, 2):
        rng = Random(seed)
        n = 9
        scores = tuple(int(3 * rng.random()) - 1 for _ in range(n))
        batches = []
        for t in range(64):
            if t % 7 == 0:
                batch = ()
            elif t % 7 == 3:
                batch = batches[-1][::-1]
            else:
                density = 1 if t % 7 == 1 else rng.random()
                batch = tuple((i, int(5 * rng.random()) - 2)
                              for i in range(n) if rng.random() < density)
            batches.append(batch)
        for k in (1, 4, n):
            check_stream(((scores, k), batches))
    assert saved == snapshot == describe(example)
    saved.clear()
    assert describe(example) == snapshot


if __name__ == "__main__":
    check()
    print("ok")
