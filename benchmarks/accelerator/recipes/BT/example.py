"""Preview the next render strips as editorial and department revisions change."""

from random import Random


def label():
    return "Render queue for matte and shadow revisions"


def _project(draw, turnover):
    # Six shots per sequence. Each pass is split into twelve-frame work orders.
    reviews = tuple(40 + draw(141) for _ in range(12))
    shots = []
    lengths = []
    for sequence in range(len(reviews)):
        for _ in range(6):
            cut = 2 + draw(8)
            shots.append((sequence, cut, cut - draw(5) // 4,
                          cut - draw(4) // 3, cut - draw(3) // 2))
            lengths.append(6 + draw(7))
    # Submit one strip per pass in each round, in editorial order.
    jobs = tuple((shot, layer, 12 * strip, 12 * (strip + 1))
                 for strip in range(max(lengths))
                 for shot, length in enumerate(lengths) if strip < length
                 for layer in (0, 1))

    frames = [((), ())]
    versions = [shot[1] for shot in shots]
    previous = None
    for _ in range(5):
        if turnover:
            schedule = tuple((i, 10 + draw(161)) for i in range(len(reviews)))
            chosen = [i for i in range(len(shots)) if draw(3)]
        else:
            if previous is None:
                focus = draw(len(reviews))
                schedule = ()
            else:
                focus = (previous + 1 + draw(len(reviews) - 1)) % len(reviews)
                schedule = ((previous, 45 + draw(121)),)
            schedule += ((focus, 10 + draw(21)),)
            previous = focus
            chosen = [6 * focus + draw(6)]

        frames.append((schedule, ()))
        for i in chosen:
            versions[i] += 1
        # Editorial requests a cut. Layout, motion and lighting publish in turn.
        for field in (1, 2, 3, 4):
            frames.append(((), tuple((i, field, versions[i]) for i in chosen)))
    return (12, reviews, tuple(shots), jobs), tuple(frames)


def inputs(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {"local": _project(draw, False), "turnover": _project(draw, True)}


def _band(minutes):
    return 3 if minutes <= 30 else 2 if minutes <= 90 else 1


def _release(priority, requested, delivered):
    return priority if delivered >= requested else 0


def _tickets(ids, jobs, scores, cuts):
    tickets = []
    for job in ids:
        shot, layer, first, stop = jobs[job]
        priority = scores[2 * shot + layer]
        if not priority:
            break
        tickets.append((job, shot, cuts[shot], layer, first, stop, priority))
    return tuple(tickets)


def _choose(priorities, k):
    # Each band is a queue in submission order. Ignore blocked strips.
    ids = []
    for band in (3, 2, 1):
        i = priorities.find(band)
        while i >= 0:
            ids.append(i)
            if len(ids) == k:
                return ids
            i = priorities.find(band, i + 1)
    return ids


def direct(payload):
    (k, reviews, shots, jobs), frames = payload
    minutes = list(reviews)
    records = list(map(list, shots))
    channels = tuple(2 * shot + layer for shot, layer, _, _ in jobs)
    packed = bytes(channels) if 2 * len(shots) <= 256 else None
    answers = []
    for schedule, publications in frames:
        for sequence, value in schedule:
            minutes[sequence] = value
        for shot, field, value in publications:
            records[shot][field] = value
        bands = list(map(_band, minutes))
        scores = bytearray()
        cuts = []
        for seq, cut, layout, motion, lighting in records:
            matte = bands[seq] if layout >= cut and motion >= cut else 0
            scores.append(matte)
            scores.append(matte if lighting >= cut else 0)
            cuts.append(cut)
        if packed is not None:
            priorities = packed.translate(scores.ljust(256, b"\x00"))
        else:
            priorities = bytes(map(scores.__getitem__, channels))
        answers.append(_tickets(_choose(priorities, k), jobs, scores, cuts))
    return tuple(answers)


def integrated(engine, payload):
    (k, reviews, shots, jobs), frames = payload
    graph = engine.graph()
    minutes = [graph.input(value) for value in reviews]
    bands = [graph.call(_band, source) for source in minutes]
    sources, outputs, cuts = [], [], []
    for seq, *versions in shots:
        refs = tuple(map(graph.input, versions))
        sources.append(refs)
        cut, layout, motion, lighting = refs
        ready = graph.call(min, layout, motion)
        matte = graph.call(_release, bands[seq], cut, ready)
        shadow = graph.call(_release, matte, cut, lighting)
        outputs.extend((matte, shadow))
        cuts.append(cut)
    runner = graph.compile(*outputs, *cuts)
    count = len(outputs)

    channels = tuple(2 * shot + layer for shot, layer, _, _ in jobs)
    members = [[] for _ in range(count)]
    for job, channel in enumerate(channels):
        members[channel].append(job)

    previous = None
    answers = []
    for schedule, publications in frames:
        edits = {minutes[seq]: value for seq, value in schedule}
        for shot, field, value in publications:
            edits[sources[shot][field - 1]] = value
        state = runner.apply(edits)
        scores = state[:count]
        updates = ()
        if previous is None:
            ranking = engine.rank(tuple(map(scores.__getitem__, channels)), k)
        elif scores != previous:
            updates = tuple((job, value) for i, value in enumerate(scores)
                            if value != previous[i] for job in members[i])
        ids = ranking.apply(updates)
        answers.append(_tickets(ids, jobs, scores, state[count:]))
        previous = scores
    return tuple(answers)
