"""Compare each dispatch update to a fresh, stable full sort."""

from workload import cases, special


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(x) is int and abs(x) <= 10**12 for x in initial)
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < n and i not in ids
            assert type(score) is int and abs(score) <= 10**12
            ids.add(i)


def full_sort(scores, k, batch):
    for i, value in batch:
        scores[i] = value
    # Iterating in ID order makes the stable sort resolve ties by smaller ID.
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return tuple(order[:k])


def compare(left, right):
    jobs = (left, right)
    for job in jobs:
        validate(job)
    engines = [special(initial, k) for initial, k, _ in jobs]
    models = [list(initial) for initial, _, _ in jobs]
    saved = []
    for t in range(max(len(job[2]) for job in jobs)):
        for j, (_, k, batches) in enumerate(jobs):
            if t >= len(batches):
                continue
            batch = batches[t]
            want = full_sort(models[j], k, batch)
            got = engines[j].apply(batch)
            assert type(got) is tuple and all(type(i) is int for i in got)
            assert got == want, (j, t, got, want)
            saved.append((got, want))
    del engines
    assert all(got == want for got, want in saved)


def main():
    jobs = []
    for seed in (1, 2):
        generated = cases(seed)
        assert type(generated) is dict and len(generated) == 1 and generated == cases(seed)
        name, = generated
        assert type(name) is str and 1 <= len(name) <= 60 and name.isascii()
        assert all(c.isalnum() or c in " -" for c in name)
        if jobs:
            assert name == first_name and generated[name] != jobs[0]
        else:
            first_name = name
        job = generated[name]
        jobs.append(job)
        assert () in job[2]
        print("Seed", seed, "updates", len(job[2]), "pairs", sum(map(len, job[2])))
    compare(*jobs)

    # Ties at the cutoff, reserve growth followed by depletion, extremes,
    # unchanged replacements and a dense update in reverse ID order.
    limit = 10**12
    equal = (0,) * 256
    edits = (
        (),
        ((0, -1), (255, 1)),
        ((0, 0), (255, 0)),
        tuple((i, 1) for i in range(212, 199, -1)),
        tuple((i, -1) for i in range(200, 208)),
        ((0, limit), (1, limit), (2, -limit), (255, limit)),
        ((0, limit),),
        tuple((i, i % 7 - 3) for i in range(255, -1, -1)),
        (),
    )
    for k in (1, 4, 27, 127, 128, 256):
        compare((equal, k, edits), (equal, k, edits[::-1]))

    wide = tuple(20 - i % 41 for i in range(8192))
    updates = ((), ((8191, limit),), tuple((i, -limit) for i in range(0, 8192, 2)), ())
    compare((wide, 8192, updates), (wide, 9, updates))
    print("All ordered results, types and saved replies agree.")


if __name__ == "__main__":
    main()
