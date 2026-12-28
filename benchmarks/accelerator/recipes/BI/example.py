"""A print queue for missing and outdated museum display headers."""

from itertools import chain, islice
from random import Random


def label():
    return "Museum display labels due for printing"


def _catalogue(rng, room_count, title_count, label_count):
    rooms = ("Atrium", "Loft", "Courtyard", "Annex", "Terrace", "Arcade",
             "Mezzanine", "Print Room", "East Hall", "Rotunda", "West Hall", "Pavilion")
    dates = (0, 0, 0, 2, 5, 7, 9, 14, None)
    galleries = tuple((room, rng.choice(dates)) for room in rooms)
    subjects = ("Posters", "Prints", "Clocks", "Glass", "Tiles", "Chairs")
    works = [(subject, year) for subject in subjects for year in range(1880, 2000, 10)]
    rng.shuffle(works)
    editions = [(f"{subject}, {year}s", f"{subject} of the {year}s")
                for subject, year in works]
    exhibits = tuple((i % len(rooms), titles[0]) for i, titles in enumerate(editions))

    # A survey records the actual printed edition, independent of approval.
    def survey(e):
        if rng.randrange(10) == 0:
            return None
        room, _ = exhibits[e]
        title = editions[e][rng.randrange(4) == 0]
        return f"{rooms[room]} / {title}"

    labels = [(e, kind, survey(e)) for e in range(len(exhibits))
              for kind in (3, 2, 2, 2) + (1,) * rng.randint(7, 12)]
    rng.shuffle(labels)
    frames = []
    for _ in range(16):
        dates_changed = tuple((g, rng.choice(dates))
                              for g in rng.sample(range(len(rooms)), room_count))
        proofs = tuple((e, rng.choice((*editions[e], None)))
                       for e in rng.sample(range(len(exhibits)), title_count))
        checks = tuple((i, survey(labels[i][0]))
                       for i in rng.sample(range(len(labels)), label_count))
        frames.append((dates_changed, proofs, checks))
    return (galleries, exhibits, tuple(labels), 24), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _catalogue(rng, 1, 2, 6),
            "turnover": _catalogue(rng, 6, 24, 130)}


def _scheduled(room, days):
    return room if days is not None and days <= 7 else None


def _header(room, title):
    if room is None or title is None:
        return None
    return f"{room} / {title}"


def _priority(kind, printed, wanted):
    if wanted is None or printed == wanted:
        return 0
    return 2 * kind if printed is None else 2 * kind - 1


def direct(payload):
    (galleries, exhibits, labels, k), frames = payload
    dates = [days for _, days in galleries]
    titles = [title for _, title in exhibits]
    printed = [text for _, _, text in labels]
    answers = []
    for changes, proofs, checks in frames:
        for g, days in changes:
            dates[g] = days
        for e, title in proofs:
            titles[e] = title
        for i, text in checks:
            printed[i] = text

        rooms = [_scheduled(room, dates[g]) for g, (room, _) in enumerate(galleries)]
        headers = [_header(rooms[g], titles[e]) for e, (g, _) in enumerate(exhibits)]
        # The six positive priorities allow a stable bucket selection.
        queues = [[] for _ in range(7)]
        for i, (e, kind, _) in enumerate(labels):
            text = headers[e]
            if text is None or printed[i] == text:
                continue
            priority = 2 * kind if printed[i] is None else 2 * kind - 1
            queue = queues[priority]
            if len(queue) < k:
                queue.append((i, priority, text))
                if priority == 6 and len(queue) == k:
                    break
        answers.append(tuple(islice(chain.from_iterable(reversed(queues)), k)))
    return tuple(answers)


def integrated(engine, payload):
    (galleries, exhibits, labels, k), frames = payload
    graph = engine.graph()
    dates = [graph.input(days) for _, days in galleries]
    rooms = [graph.call(_scheduled, graph.input(room), dates[g])
             for g, (room, _) in enumerate(galleries)]
    titles = [graph.input(title) for _, title in exhibits]
    targets = [graph.call(_header, rooms[g], titles[e])
               for e, (g, _) in enumerate(exhibits)]
    program = graph.compile(*targets)
    headers = program.apply({})

    copies = [[] for _ in exhibits]
    printed = []
    scores = []
    for i, (e, kind, text) in enumerate(labels):
        copies[e].append(i)
        printed.append(text)
        scores.append(_priority(kind, text, headers[e]))
    ranking = engine.rank(tuple(scores), k)

    answers = []
    for changes, proofs, checks in frames:
        edits = {dates[g]: days for g, days in changes}
        for e, title in proofs:
            edits[titles[e]] = title
        updated = program.apply(edits)

        # Coalesce header changes and survey events before scoring each label.
        affected = set()
        if updated != headers:
            for e, text in enumerate(updated):
                if text != headers[e]:
                    affected.update(copies[e])
            headers = updated
        for i, text in checks:
            printed[i] = text
            affected.add(i)

        batch = []
        for i in affected:
            e, kind, _ = labels[i]
            value = _priority(kind, printed[i], headers[e])
            if value != scores[i]:
                scores[i] = value
                batch.append((i, value))
        leaders = ranking.apply(tuple(batch))
        answers.append(tuple((i, scores[i], headers[labels[i][0]])
                             for i in leaders if scores[i]))
    return tuple(answers)
