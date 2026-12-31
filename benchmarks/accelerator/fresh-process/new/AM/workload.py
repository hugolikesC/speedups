"""Generate ferry services and passenger enquiries for a sailing day."""

from random import Random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one landing and a nonnegative request count")

    rng = Random(seed)
    # The booking registry numbers landings independently of geography.
    ports = list(range(n))
    rng.shuffle(ports)
    outgoing = [[] for _ in ports]
    areas = []

    def sailing(a, b):
        if rng.randrange(20) != 0:
            outgoing[ports[a]].append(ports[b])

    def shuttle(a, b):
        sailing(a, b)
        sailing(b, a)

    coast = 0
    prior_coast = None
    while coast < n:
        end = min(n, coast + rng.randint(20, 60))
        if prior_coast is not None and rng.randrange(4) == 0:
            shuttle(prior_coast, coast)

        # The first landing of each bay is its pier for coastal services.
        pier = coast
        prior_pier = None
        while pier < end:
            stop = min(end, pier + rng.randint(4, 11))
            areas.extend([(pier, stop, coast, end)] * (stop - pier))
            if prior_pier is not None:
                shuttle(prior_pier, pier)
                if prior_pier != coast and rng.randrange(3) == 0:
                    shuttle(coast, pier)

            # Local boats serve up to four islands before looping home
            # or retracing their outbound stops in reverse.
            first = pier + 1
            while first < stop:
                limit = min(stop, first + rng.randint(1, 4))
                loop = rng.randrange(3) == 0
                previous = pier
                for island in range(first, limit):
                    sailing(previous, island)
                    if not loop:
                        sailing(island, previous)
                    previous = island
                if loop:
                    sailing(previous, pier)
                first = limit
            prior_pier, pier = pier, stop
        prior_coast, coast = coast, end

    def enquiry():
        if n == 1:
            return (0, 0)
        home = rng.randrange(n)
        pier, stop, start, end = areas[home]
        purpose = rng.randrange(10)
        if purpose < 2 and home != start:
            away = start
        else:
            if 2 <= purpose < 5 and stop - pier > 1:
                left, right = pier, stop
            elif purpose < 9 and end - start > 1:
                left, right = start, end
            else:
                left, right = 0, n
            # Draw uniformly from the chosen area excluding home.
            away = rng.randrange(left, right - 1)
            if away >= home:
                away += 1
        if rng.randrange(2):
            return ports[away], ports[home]
        return ports[home], ports[away]

    return tuple(map(tuple, outgoing)), tuple(enquiry() for _ in range(q))
