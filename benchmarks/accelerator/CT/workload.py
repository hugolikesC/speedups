"""Duration previews for cycling itineraries around a shared loop."""

from itertools import accumulate
from random import Random


N = 24
ROUTES = N * N
LEGS = tuple("leg_" + str(i) for i in range(N))
WAITS = tuple("wait_" + str(i) for i in range(N))
PACE = ("pace_easy", "pace_tour", "pace_fast")
MINIMUM = ("min_easy", "min_tour", "min_fast")
PAUSE = ("pause_easy", "pause_tour", "pause_fast")


def label():
    return "Cycling loop and rest stop previews"


def score(item, read):
    group, route = divmod(item, ROUTES)
    start, offset = divmod(route, N)
    finish = start + offset + 1
    seconds = 0
    for leg in range(start, finish):
        seconds += read(LEGS[leg % N])
    ride = (seconds * read(PACE[group]) + 99) // 100
    minimum = read(MINIMUM[group])
    if minimum and ride >= minimum:
        for junction in range((start + finish + 1) // 2, finish):
            wait = read(WAITS[junction % N])
            if wait >= 0:
                return ride + wait + read(PAUSE[group])
    return ride


def post(value):
    """Book a whole number of five-minute slots. Display minutes."""
    return 5 * ((value + 299) // 300)


def special(payload):
    initial, frames = payload
    data = dict(initial)
    waits = list(map(data.__getitem__, WAITS))
    answers = []
    rebuild_times = rebuild_stops = rebuild_profiles = True
    for changes, items in frames:
        delays = []
        for name, value in changes:
            old = data[name]
            if old == value:
                continue
            data[name] = value
            if name.startswith("leg_"):
                rebuild_times = True
            elif name.startswith("wait_"):
                stop = int(name[5:])
                waits[stop] = value
                if old < 0 or value < 0:
                    rebuild_stops = True
                else:
                    delays.append(stop)
            else:
                rebuild_profiles = True

        if rebuild_times or rebuild_stops or rebuild_profiles:
            if rebuild_times:
                legs = tuple(map(data.__getitem__, LEGS))
                sums = tuple(accumulate(legs * 2, initial=0))
            if rebuild_stops:
                # Duplicate the circuit so a crossing of junction zero
                # becomes an ordinary forward interval.
                nearest = 2 * N
                next_open = [nearest] * (2 * N)
                for j in range(2 * N - 1, -1, -1):
                    if waits[j % N] >= 0:
                        nearest = j
                    next_open[j] = nearest
            if rebuild_profiles:
                pace = tuple(map(data.__getitem__, PACE))
                minimum = tuple(map(data.__getitem__, MINIMUM))
                pause = tuple(map(data.__getitem__, PAUSE))
            cache = [None] * (len(PACE) * ROUTES)
            users = [[] for _ in range(N)]
            rebuild_times = rebuild_stops = rebuild_profiles = False
        else:
            # The wait changed but the choice of stop cannot change.
            # Reuse each selected itinerary's total before queuing.
            for stop in delays:
                wait = waits[stop]
                for key, base in users[stop]:
                    cache[key] = post(base + wait)

        frame = []
        for key in items:
            result = cache[key]
            if result is None:
                group, route = divmod(key, ROUTES)
                start, offset = divmod(route, N)
                finish = start + offset + 1
                ride = ((sums[finish] - sums[start]) * pace[group] + 99) // 100
                total = ride
                if minimum[group] and ride >= minimum[group]:
                    index = next_open[(start + finish + 1) // 2]
                    if index < finish:
                        stop = index % N
                        base = ride + pause[group]
                        users[stop].append((key, base))
                        total = base + waits[stop]
                result = cache[key] = post(total)
            frame.append(result)
        answers.append(tuple(frame))
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def pick(options):
        return options[draw(len(options))]

    def stream(planning):
        hub = draw(N)
        fixed = (5, 8, 13)
        initial = tuple((name, 120 + draw(181)) for name in LEGS)
        initial += tuple((name, 30 * draw(11) if (j - hub) % N in fixed or draw(4) else -1)
                         for j, name in enumerate(WAITS))
        initial += tuple(zip(PACE, (125, 100, 80)))
        initial += tuple(zip(MINIMUM, (1500, 2400, 3300)))
        initial += tuple(zip(PAUSE, (720, 480, 300)))
        state = dict(initial)
        frames = []
        for t in range(32):
            changes = []
            items = []
            if planning:
                # Compare departure grids under alternative route conditions.
                origin = draw(N)
                if t:
                    for i in range(5 + draw(6)):
                        changes.append((LEGS[(origin + i) % N], 110 + draw(241)))
                    for i in range(4 + draw(4)):
                        j = (origin + 5 + i) % N
                        changes.append((WAITS[j], 30 * draw(17) if draw(4) else -1))
                    group = draw(3)
                    changes.append((PACE[group], (125, 100, 80)[group] + 5 * (draw(7) - 3)))
                    changes.append((MINIMUM[group], 300 * draw(14)))
                shortest = 1 + draw(6)
                choices = 5 + draw(3)
                for i in range(8 + draw(3)):
                    start = (origin + i) % N
                    for j in range(choices):
                        length = shortest + 3 * j
                        for group in range(3):
                            items.append(group * ROUTES + start * N + length - 1)
            else:
                # Queue updates between less frequent operational changes.
                if t % 8 == 4:
                    stop = (hub + pick((4, 6, 7, 9, 10, 11, 12, 14, 15))) % N
                    name = WAITS[stop]
                    changes.append((name, -1 if state[name] >= 0 else 30 * draw(8)))
                elif t % 8 == 7:
                    changes.append((pick(LEGS), 120 + draw(181)))
                    if t % 16 == 15:
                        changes.append((pick(PAUSE), 60 * (5 + draw(11))))
                elif t % 8:
                    open_stops = [name for name in WAITS if state[name] >= 0]
                    for _ in range(1 + draw(2)):
                        name = open_stops.pop(draw(len(open_stops)))
                        changes.append((name, max(0, state[name] + pick((-60, -30, 30, 60, 90)))))

                # The same tours appear on several departure cards. Smaller
                # hubs offer fewer departures along overlapping stretches.
                for shift, demand, lengths in (
                    (0, 72 + draw(33), (6, 8, 10, 12, 16, 20)),
                    (3, 35 + draw(18), (8, 10, 12, 15, 18)),
                    (7, 8 + draw(13), (10, 14, 18, 24)),
                ):
                    start = (hub + shift) % N
                    for _ in range(demand):
                        group = pick((0, 1, 1, 2))
                        items.append(group * ROUTES + start * N + pick(lengths) - 1)
                for _ in range(8 + draw(9)):
                    items.append(draw(3 * ROUTES))

            state.update(changes)
            frames.append((tuple(changes), tuple(items)))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
