"""Concert room headcounts over a program of two-set performances."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not 0 <= n <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("invalid calendar dimensions")
    if not n:
        return horizon, ()

    state = seed & 0x7fffffff

    def draw(limit):
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7fffffff
        return state * limit >> 31

    # Give each performance a six-hour slot. Coarse clocks combine
    # bookings into fewer shows to retain a recognizable arrival wave.
    typical = 160 + draw(181)
    shows = max(1, min(horizon // 16, (n + typical // 2) // typical))
    variation = n // (6 * shows)
    party_sizes = (1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 3, 3, 4, 4, 5, 8)
    events = []

    for show in range(shows):
        stop = n * (show + 1) // shows
        if show + 1 < shows:
            stop += draw(2 * variation + 1) - variation
        origin = horizon * show // shows
        width = horizon * (show + 1) // shows - origin

        def record(arrival, departure, people):
            # Identical local times always map to the same tick.
            a = origin + (width * arrival + 180) // 360
            b = origin + (width * departure + 180) // 360
            events.append((a, b, people))

        doors = 80 + draw(17)
        opening = doors + 35 + draw(16)
        pause = opening + 40 + draw(11)
        restart = pause + 15 + draw(11)
        finish = restart + 45 + draw(11)
        if stop - len(events) >= 5:
            record(12 + draw(12), finish + 40 + draw(26), 3 + draw(6))
            record(doors - 30, finish + 20, 2 + draw(9))
            record(doors - 8, pause, 2 + draw(4))
            record(pause, finish + 28, 2 + draw(4))

        # Bookings stay in ticket order. Most parties enter shortly
        # before the opening and leave together after the last set.
        while len(events) < stop:
            people = party_sizes[draw(len(party_sizes))]
            arrival = draw(20)
            if arrival < 16:
                window = opening - doors
                enter = opening - 1 - min(draw(window), draw(window))
            elif arrival < 19:
                enter = opening + draw(12)
            else:
                enter = restart + draw(7)

            if enter < pause and draw(16) == 0:
                leave = pause + draw(8)
            elif draw(10) == 0:
                leave = finish - 1 - draw(14)
            else:
                leave = finish + min(draw(25), draw(25))
            record(enter, leave, people)

            # Remove only members of this party who go to the lobby.
            if len(events) < stop and enter < pause and leave >= restart and draw(5) < 2:
                record(pause + draw(6), restart - draw(5), -(1 + draw(people)))

    return horizon, tuple(events)


def direct(horizon, events):
    """Count changes in a dense calendar for short reporting periods."""
    changes = [0] * (horizon + 1)
    for start, stop, people in events:
        changes[start] += people
        changes[stop] -= people
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
