"""Release print jobs only against the current signed-off proof."""
from random import Random


def label():
    return "Print shop proof approvals and sheet tickets"


def _stream(rng, turnover):
    designs, jobs = 34, 56
    frames = []

    def upload(i):
        versions[i] += 1
        rows[i].append(b"proof-%d %d %d\n" % (i, versions[i], rng.randint(1, 40)))

    def sign(i):
        signed[i] = versions[i]
        rows[i].append(b"approved-%d %d\n" % (i, signed[i]))

    def ticket(j):
        links[j] = rng.randrange(designs)
        copies = rng.choice((20, 25, 50, 75, 100, 200, 250))
        run = b"%d %d %d" % (links[j], copies, rng.choice((1, 2)))
        rows[designs + j].append(b"job-%d %s\n" % (j, run if rng.randrange(9) else b"hold"))

    for t in range(16):
        if t == 0 or turnover:
            # Each incoming batch has its own slot numbers and revision history.
            rows = [[] for _ in range(designs + jobs)]
            versions = [rng.randrange(8) for _ in range(designs)]
            signed = [0] * designs
            links = [0] * jobs
            for i in range(designs):
                for _ in range(rng.randint(2, 4)):
                    upload(i)
                    sign(i)
                if rng.randrange(4) == 0:
                    upload(i)
            for j in range(jobs):
                for _ in range(rng.randint(1, 3)):
                    ticket(j)
            view = rng.sample(range(jobs), 16)
        else:
            for _ in range(rng.randint(1, 3)):
                j = rng.choice(view)
                i = links[j]
                if rng.randrange(3) == 0:
                    ticket(j)
                elif versions[i] == signed[i]:
                    upload(i)
                else:
                    sign(i)
            if rng.randrange(3) == 0:
                view[rng.randrange(len(view))] = rng.randrange(jobs)
        snapshot = b"".join(line for history in rows for line in history)
        frames.append((snapshot, tuple(view)))
    return (designs, jobs), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _names(designs, jobs):
    groups = ((b"proof-", designs), (b"approved-", designs), (b"job-", jobs))
    return tuple(prefix + b"%d" % i for prefix, size in groups for i in range(size))


def _approved(proof, signed):
    return proof if proof.partition(b" ")[0] == signed else None


def _ticket(job, lookup):
    if job == b"hold":
        return b"HELD"
    artwork, copies, sides = job.split()
    proof = lookup(int(artwork))
    if proof is None:
        return b"WAIT"
    revision, pages = proof.split()
    faces = int(sides)
    sheets = int(copies) * ((int(pages) + faces - 1) // faces)
    return b"RUN %s v%s %sx %s-sided %d sheets" % (artwork, revision, copies, sides, sheets)


def direct(payload):
    (designs, jobs), frames = payload
    names = _names(designs, jobs)
    replies = []

    def proof(i):
        return _approved(state[names[i]], state[names[designs + i]])

    for snapshot, view in frames:
        state = dict(line.split(b" ", 1) for line in snapshot.splitlines())
        replies.append(tuple(_ticket(state[names[2 * designs + j]], proof) for j in view))
    return tuple(replies)


def _scan(data):
    """The edge lines may be fragments. Reduce only fully enclosed lines."""
    parts = data.split(b"\n")
    if len(parts) == 1:
        return data, (), None
    latest = dict(line.split(b" ", 1) for line in parts[1:-1])
    return parts[0], tuple(latest.items()), parts[-1]


def _merge(left, right):
    start, before, end = left
    head, after, tail = right
    if end is None:
        return start + head, after, tail
    if tail is None:
        return start, before, end + head
    latest = dict(before)
    key, value = (end + head).split(b" ", 1)
    latest[key] = value
    latest.update(after)
    return start, tuple(latest.items()), tail


def integrated(engine, payload):
    (designs, jobs), frames = payload
    names = _names(designs, jobs)

    def current(summary):
        first, rows, last = summary
        key, value = first.split(b" ", 1)
        state = {key: value}
        state.update(rows)
        if last:
            key, value = last.split(b" ", 1)
            state[key] = value
        return tuple(map(state.__getitem__, names))

    def compute(q, read, ask):
        # Proof questions precede all jobs. Each proof occupies two input slots.
        if q < designs:
            return _approved(read(q), read(designs + q))
        return _ticket(read(designs + q), ask)

    journal = engine.documents(_scan, _merge).then(current)
    previous = (None,) * len(names)
    board = engine.queries(previous, designs + jobs, compute)
    replies = []
    for snapshot, view in frames:
        now = journal.apply(snapshot)
        edits = {i: value for i, value in enumerate(now) if value != previous[i]}
        replies.append(board.apply(edits, tuple(designs + j for j in view)))
        previous = now
    return tuple(replies)
