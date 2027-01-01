"""Plan a cycling club's weekly rides on a course with hydration stations.

Each week adds one kilometre and one rider. Stations lie at positive
multiples of gap kilometres from the depot. The club skips a break at
the finish, so the last eligible kilometre is first + x - 1.
"""

from random import Random


def examples(seed):
    rng = Random(seed)
    route = dict(n=rng.randint(16, 30), first=rng.randint(24, 48),
                 gap=rng.randint(8, 16))
    group = dict(route, riders=rng.randint(8, 22))
    breaks = dict(group, pause=rng.randint(3, 8))
    timing = dict(breaks, pace=rng.randint(2, 4), budget=15*rng.randint(7, 12))

    # Pace is in minutes per kilometre. The target includes time stopped.
    error = "((first + x) * pace + pause * ((first - 1 + x) // gap) - budget)"
    return (
        (
            "Station visits by the club",
            "sum((first + x - 1) // gap for x in range(n))",
            route,
        ),
        (
            "Rider minutes at breaks",
            "sum((riders+x)*pause*((first+x-1)//gap) for x in range(n))",
            breaks,
        ),
        (
            "Station setup and cup costs in cents",
            # The station list uses kilometres and the cup supplier uses metres.
            "sum(setup*((first+x-1)//gap) + (riders+x)*cup*"
            "((1000*(first+x-1))//(1000*gap)) for x in range(n))",
            dict(group, setup=rng.randint(400, 950), cup=rng.randint(3, 12)),
        ),
        (
            "Kilometres for separate station deliveries",
            # One depot round trip per station totals gap times k times k+1.
            "sum(gap * ((first+x-1)//gap) * (1 + ((x-1+first)//gap)) "
            "for x in range(n))",
            route.copy(),
        ),
        (
            "Squared deviations from the target final leg",
            "sum((-goal + (first + x - gap * ((x + first - 1)//gap)))**2 "
            "for x in range(n))",
            dict(route, goal=route["gap"] // 2),
        ),
        (
            "Squared ride time errors weighted by attendance",
            "sum ( (riders + x) * " + error + " ** 2 for x in range(n) )",
            timing,
        ),
        (
            "Water at every stop and snacks at alternate stops",
            "sum((riders+x) * (((first+x-1)//gap) + ((first+x-1)//(2*gap))) "
            "for x in range(n))",
            group,
        ),
        (
            "Squared total rider-minute errors",
            "sum(((riders + x) * " + error + ")**2 for x in range(n))",
            timing.copy(),
        ),
    )
