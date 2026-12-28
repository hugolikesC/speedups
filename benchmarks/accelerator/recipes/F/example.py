"""A print shop's release list for two-sided postcard jobs."""

import random


def label():
    return "Rank press jobs by collection slot once both proofs clear"


def _stream(rng, turnover):
    # Each front is offered with two of the shared back designs.
    fronts = range(36)
    backs = range(36, 46)
    proofs = []
    for _ in range(len(fronts) + len(backs)):
        version = rng.randint(1, 6)
        approved = version if rng.randrange(4) else version - 1
        proofs.append((version, approved))

    jobs = []
    for front in fronts:
        for back in rng.sample(backs, 2):
            for _ in range(rng.randint(7, 9)):
                jobs.append((front, back, rng.randrange(8)))
    rng.shuffle(jobs)
    setup = (tuple(proofs), tuple(jobs), 12)

    pool = range(len(proofs)) if turnover else rng.sample(fronts, 6) + [rng.choice(backs)]
    frames = [()]
    for _ in range(15):
        count = rng.randint(12, 21) if turnover else rng.randint(1, 2)
        edits = []
        for art in rng.sample(pool, count):
            version, approved = proofs[art]
            if approved < version and rng.randrange(5):
                approved = version
            else:
                version += 1
                if rng.randrange(5) == 0:  # Already signed by the next refresh.
                    approved = version
            proofs[art] = (version, approved)
            edits.append((art, version, approved))
        frames.append(tuple(edits))
    return setup, tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _released(version, approved):
    return version if version == approved else 0


def _ready(front, back):
    return int(front > 0 and back > 0)


def _dispatch(jobs, versions, order, k):
    result = []
    for job in order:
        front, back, _ = jobs[job]
        a, b = versions[front], versions[back]
        if a and b:
            result.append((job, a, b))
            if len(result) == k:
                break
    return tuple(result)


def direct(payload):
    (proofs, jobs, k), frames = payload
    # Collection slots are fixed. Stable sorting once also resolves every tie.
    order = sorted(range(len(jobs)), key=lambda i: jobs[i][2])
    versions = [_released(v, signed) for v, signed in proofs]
    replies = []
    for edits in frames:
        for art, version, approved in edits:
            versions[art] = _released(version, approved)
        replies.append(_dispatch(jobs, versions, order, k))
    return tuple(replies)


def integrated(engine, payload):
    (proofs, jobs, k), frames = payload
    graph = engine.graph()
    fields = [(graph.input(v), graph.input(signed)) for v, signed in proofs]
    versions = [graph.call(_released, v, signed) for v, signed in fields]

    # One gate per proof pair. Its jobs can have different collection slots.
    pairs = {}
    for job, (front, back, _) in enumerate(jobs):
        pairs.setdefault((front, back), []).append(job)
    gates = [graph.call(_ready, versions[f], versions[b]) for f, b in pairs]
    program = graph.compile(*versions, *gates)
    groups = tuple(pairs.values())
    priority = tuple(-slot for _, _, slot in jobs)
    blocked = min(priority) - 1

    queue = None
    previous = ()
    replies = []
    for edits in frames:
        changes = {}
        for art, version, approved in edits:
            v, signed = fields[art]
            changes[v] = version
            changes[signed] = approved
        outputs = program.apply(changes)
        ready = outputs[len(proofs):]
        updates = ()
        if queue is None:
            scores = [blocked] * len(jobs)
            for enabled, group in zip(ready, groups):
                if enabled:
                    for job in group:
                        scores[job] = priority[job]
            queue = engine.rank(tuple(scores), k)
        elif ready != previous:
            updates = tuple(
                (job, priority[job] if enabled else blocked)
                for enabled, old, group in zip(ready, previous, groups)
                if enabled != old
                for job in group
            )
        previous = ready
        order = queue.apply(updates)
        # Even with identical ranks the actual approved versions may be new.
        replies.append(_dispatch(jobs, outputs, order, k))
    return tuple(replies)
