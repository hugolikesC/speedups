"""A wildlife photography desk takes requests from arriving workshop groups.

Each block of six identifiers represents one camera preset. In order they
request rig prices, burst storage, card rotation, pan timing, long lens rent
and archive checks. Guests often follow their guide's recommendation. A
clerk confirming the rental repeats the same quote within this packet.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    # Use only complete sets of six checks from the desk's catalogue.
    catalogue = list(range(128 // 6))
    rng.shuffle(catalogue)
    featured = catalogue[:rng.randint(2, 7)]
    follow = rng.randint(3, 9)
    jobs = []

    def submit(preset, checks):
        jobs.extend(6 * preset + check for check in checks)

    quote = (0, 4)
    bench = (2, 3)
    storage = (1, 5)
    # Two guides seek quotes. One has a rig on the bench while the other
    # checks storage. The first guide then confirms the rental rate.
    main, alternate = featured[:2]
    submit(main, quote)
    submit(alternate, quote)
    submit(main, bench)
    submit(alternate, storage)
    submit(main, (4,))

    while len(jobs) < count:
        guide = rng.choice(featured)
        ticket = rng.choice((quote, bench, storage))
        submit(guide, ticket)
        for _ in range(rng.randint(1, 6)):
            kit = guide if rng.randrange(10) < follow else rng.choice(catalogue)
            submit(kit, rng.choice((quote, (4,), (0,), (1, 2), (3,), storage)))
        # After serving the guests, the clerk may confirm the last figure.
        if rng.randrange(2):
            submit(guide, ticket[-1:])
    return tuple(jobs[:count])
