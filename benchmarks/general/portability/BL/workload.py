"""First available rental bike for each request on a dispatch board."""

from random import Random


def project(row):
    # A van drop makes the unit available at its destination.
    branch = row[6] if row[5] else row[4]
    return ((row[0] * 4 + branch) * 6 + row[2]) * 3 + row[3]


def special(rows, requests):
    # Overwrite later choices with earlier ones in the supplied priority order.
    first = [-1] * (3 * 4 * 6 * 3)
    for i in range(len(rows) - 1, -1, -1):
        row = rows[i]
        branch = row[6] if row[5] else row[4]
        first[((row[0] * 4 + branch) * 6 + row[2]) * 3 + row[3]] = i
    return tuple(first[q] if 0 <= q < 216 else -1 for q in requests)


def _board(rng, event):
    def draw(n):
        return int(rng.random() * n)

    # Unit number, bike class, frame size, depot, distance ridden.
    fleet = [(1000 + i, (0, 0, 0, 1, 1, 2, 2, 3, 4, 5)[i % 10],
              (0, 1, 1, 2)[draw(4)], draw(4), draw(8000))
             for i in range(360)]
    rows = []
    requests = []
    for wave in range(3):
        offers = []
        updated = []
        for unit, model, size, depot, km in fleet:
            # Electric bikes are charging at opening. A tour can reserve
            # that entire class for the day.
            if model == 5 and (wave == 0 or event):
                updated.append((unit, model, size, depot, km))
                continue
            if draw(5) == 0:
                # Already out for hire. It returns before the next update.
                updated.append((unit, model, size, draw(4), km + 2 + draw(24)))
                continue
            transfer = int(draw(6) == 0)
            dest = (depot + 1 + draw(3)) % 4 if transfer else -1
            minutes = (15 if transfer else 0) + draw(26)
            offers.append((wave, unit, model, size, depot, transfer, dest, minutes, km))
            updated.append((unit, model, size, dest if transfer else depot, km))
        fleet = updated

        if wave == 0:      # Rotate stock at opening.
            offers.sort(key=lambda r: (r[8], r[7], r[1]))
        elif wave == 1:    # Reduce the queue at midday.
            offers.sort(key=lambda r: (r[7], r[8], r[1]))
        else:              # Prefer local handoffs near the final van run.
            offers.sort(key=lambda r: (r[5], r[7], r[8], r[1]))
        rows.extend(offers)

        # Requests come from the desks, independently of the offers.
        for j in range((5 if event else 20) + draw(5)):
            branch = draw(4)
            size = (0, 1, 1, 2)[draw(4)]
            # The desk checks its electric-bike waiting list every wave.
            if j == 0 or (event and draw(3) != 0):
                model = 5
            else:
                model = (0, 0, 1, 1, 2, 3, 4, 5)[draw(8)]
            requests.append(((wave * 4 + branch) * 6 + model) * 3 + size)
    return tuple(rows), tuple(requests)


def cases(seed):
    rng = Random(seed)
    return {'ordinary': _board(rng, False), 'adverse': _board(rng, True)}
