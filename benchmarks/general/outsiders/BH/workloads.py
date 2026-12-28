"""Project unfinished print jobs while editing a mobile print desk calendar."""

from random import Random


def label():
    return (
        "Revise bookings, travel days and handovers for mobile print desks",
        "Adjust final shifts at a long fair with every print desk open",
    )


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def pending():
        return pick(16), pick(10), pick(6)

    def bookings(capacity):
        return tuple(pick(2 * c + 3) for c in capacity)

    def schedule(touring):
        # The three independent lanes handle flyers, posters and banners.
        desks = range(3)
        initial = tuple(pending() for _ in desks)
        shifts = tuple((9 + pick(5), 5 + pick(4), 2 + pick(3)) for _ in desks)
        remaining = [3 + pick(6) for _ in desks]
        days = []
        for _ in range(21):
            stage = []
            for d in desks:
                if touring and remaining[d] == 0:
                    remaining[d] = -1  # travel day
                    continue
                handover = touring and remaining[d] < 0
                if handover:
                    remaining[d] = 5 + pick(6)
                if touring:
                    remaining[d] -= 1
                source = () if handover else (d,)
                opening = pending() if handover else ()
                stage.append((d, source, (opening, bookings(shifts[d]), shifts[d])))
            days.append(tuple(stage))

        edits = [(0, 0, tuple(days))]

        def revise(indices):
            active = [i for i in indices if days[i]]
            i = active[pick(len(active))]
            stage = list(days[i])
            j = pick(len(stage))
            d, source, (opening, arrivals, capacity) = stage[j]
            # Revise bookings on tour or adjust staffing at the long fair.
            lane = pick(3)
            if touring:
                updated = list(arrivals)
                updated[lane] += 1 + pick(capacity[lane])
                arrivals = tuple(updated)
            else:
                updated = list(capacity)
                updated[lane] += 1 if updated[lane] <= 1 or pick(2) else -1
                capacity = tuple(updated)
            stage[j] = d, source, (opening, arrivals, capacity)
            days[i] = tuple(stage)
            edits.append((i, 1, (days[i],)))

        if touring:
            revise(range(6))
            pause = 6 + pick(5)
            days.insert(pause, ())
            edits.append((pause, 0, ((),)))
            revise(range(pause + 1, pause + 6))
            # Add a final working day, then cancel the earlier closure.
            extra = tuple((d, (d,), ((), bookings(shifts[d]), shifts[d])) for d in desks)
            edits.append((len(days), 0, (extra,)))
            days.append(extra)
            edits.append((pause, 1, ()))
            del days[pause]
            revise(range(len(days) - 5, len(days)))
        else:
            for _ in range(6):
                revise(range(len(days) - 4, len(days)))
        return "stock", initial, tuple(edits)

    return {"ordinary": schedule(True), "adverse": schedule(False)}


def special(payload):
    """Keep each day's closing queues and recompute from the first edit."""
    kind, initial, edits = payload
    if kind != "stock":
        raise ValueError(kind)
    days, closing, replies = [], [], []
    for at, drop, added in edits:
        days[at:at + drop] = added
        closing[at:at + drop] = [None] * len(added)
        aligned = (len(added) - drop) % 7 == 0
        previous = closing[at - 1] if at else initial
        current = list(previous)
        for i in range(at, len(days)):
            rate = 2 if i % 7 >= 5 else 1
            for d, source, (opening, incoming, capacity) in days[i]:
                q = previous[source[0]] if source else opening
                if len(q) == 3:
                    a = q[0] + incoming[0] - rate * capacity[0]
                    b = q[1] + incoming[1] - rate * capacity[1]
                    c = q[2] + incoming[2] - rate * capacity[2]
                    current[d] = (a if a > 0 else 0, b if b > 0 else 0, c if c > 0 else 0)
                else:
                    current[d] = tuple(max(0, x + y - rate * z)
                                       for x, y, z in zip(q, incoming, capacity))
            previous = tuple(current)
            # Only an unchanged day has a retained closing snapshot.
            if aligned and closing[i] == previous:
                break
            closing[i] = previous
        replies.append(closing[-1] if closing else initial)
    return tuple(replies)
