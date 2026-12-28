"""Reserve the longest press windows for booklets with signed proofs."""

from itertools import chain
from operator import itemgetter
from random import Random


def label():
    return "Press bookings for approved booklet proofs"


def _minutes(sheets):
    """Time for duplex sheets and reloads, with the first tray already full."""
    if not sheets:
        return 0
    return (sheets + 29) // 30 + (sheets - 1) // 250


def _blocks(minutes):
    """Add three minutes of setup and book whole five-minute blocks."""
    return (minutes + 3 + 4) // 5 if minutes else 0


def _released(proof):
    revision, signed, pages = proof
    return (pages + 3) // 4 if revision == signed else 0


def direct(payload):
    (proofs, orders, limit), frames = payload
    sheets = list(map(_released, proofs))
    jobs = list(orders)
    priority = itemgetter(2)
    answers = []
    for proof_edits, order_edits, queue in frames:
        for i, proof in proof_edits:
            sheets[i] = _released(proof)
        for i, order in order_edits:
            jobs[i] = order
        ready = []
        for job in queue:
            body, cover, copies = jobs[job]
            if sheets[body] and sheets[cover]:
                total = (sheets[body] + sheets[cover]) * copies
                ready.append((job, total, _blocks(_minutes(total))))
        ready.sort(key=priority, reverse=True)
        answers.append(tuple(ready[:limit]))
    return tuple(answers)


def integrated(engine, payload):
    (proofs, orders, limit), frames = payload
    count = len(proofs)

    def compute(question, read, ask):
        start = 3 * question
        if question < count:
            if read(start) != read(start + 1):
                return 0
            return (read(start + 2) + 3) // 4
        body = ask(read(start))
        if not body:
            return 0
        cover = ask(read(start + 1))
        return (body + cover) * read(start + 2) if cover else 0

    initial = tuple(chain.from_iterable(proofs + orders))
    jobs = engine.queries(initial, count + len(orders), compute)
    bookings = engine.map(_minutes).then(_blocks).top(limit)
    answers = []
    for proof_edits, order_edits, queue in frames:
        edits = {}
        for offset, rows in ((0, proof_edits), (count, order_edits)):
            for i, (a, b, c) in rows:
                start = 3 * (offset + i)
                edits[start], edits[start + 1], edits[start + 2] = a, b, c
        sheets = jobs.apply(edits, tuple(count + job for job in queue))
        positions = bookings.apply(sheets)
        # Top returns positions. Recover the displayed duration only for winners.
        answers.append(tuple((queue[i], sheets[i], _blocks(_minutes(sheets[i])))
                             for i in positions if sheets[i]))
    return tuple(answers)


def inputs(seed):
    rng = Random(seed)
    bodies, artworks = 16, 24
    quantities = (10, 15, 20, 25, 30, 40, 50, 75, 100, 150)

    def proof(i):
        version = rng.randint(1, 6)
        signed = version if rng.random() < 0.8 else (version - 1 or None)
        pages = rng.randint(8, 64) if i < bodies else 4
        return version, signed, pages

    def order():
        return rng.randrange(bodies), rng.randrange(bodies, artworks), rng.choice(quantities)

    proofs = tuple(proof(i) for i in range(artworks))
    orders = tuple(order() for _ in range(60))
    setup = proofs, orders, 4

    def stream(turnover):
        current, jobs = list(proofs), list(orders)
        waiting = rng.sample(range(len(jobs)), len(jobs))
        frames = []
        for step in range(20):
            proof_edits, order_edits = [], []
            if step:
                updates = rng.randint(6, 12) if turnover else rng.choice((0, 0, 1, 1, 2))
                for i in rng.sample(range(artworks), updates):
                    version, signed, pages = current[i]
                    if version == signed:
                        version += 1
                        if i < bodies:
                            pages = max(4, pages + rng.choice((-2, 0, 0, 1, 4)))
                    else:
                        signed = version
                    current[i] = version, signed, pages
                    proof_edits.append((i, current[i]))

                changes = rng.randint(6, 15) if turnover else rng.choice((0, 0, 0, 1))
                for j in rng.sample(range(len(jobs)), changes):
                    body, cover, copies = jobs[j]
                    if rng.random() < 0.7:
                        copies = rng.choice(quantities)
                    else:
                        cover = rng.randrange(bodies, artworks)
                    jobs[j] = body, cover, copies
                    order_edits.append((j, jobs[j]))

            if turnover:
                queue = rng.sample(waiting, rng.randint(30, 48))
            else:
                if step and rng.random() < 0.2:
                    waiting.insert(0, waiting.pop(rng.randrange(1, len(waiting))))
                queue = waiting[:36]
            frames.append((tuple(proof_edits), tuple(order_edits), tuple(queue)))
        return setup, tuple(frames)

    return {"local": stream(False), "turnover": stream(True)}
