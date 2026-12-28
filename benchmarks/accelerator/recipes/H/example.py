"""Plan the stock to stage for a queue of proofed print jobs."""

import random
import re


_TICKET = (rb"(?m)^JOB (J[0-9]+) proof=(v[1-9][0-9]*) signed=(-|v[1-9][0-9]*) "
           rb"copies=([1-9][0-9]*) up=([1-9][0-9]*)\r?$")
_PACK = 250
_SETUP = 2


def label():
    return "Print shop proof release and sheet staging"


def _ticket(job, proof, signed, copies, up):
    approval = b"v%d" % signed if signed else b"-"
    return (b"STOCK matte card\n"
            b"JOB J%d proof=v%d signed=%s copies=%d up=%d\n"
            b"FINISH trim and wrap\n") % (job, proof, approval, copies, up)


def _stream(rng, turnover):
    serial = rng.randrange(10000, 90000)

    def issue():
        nonlocal serial
        serial += 1
        proof = rng.randint(1, 4)
        signed = rng.choice((0, proof - 1, proof, proof))
        return serial, proof, signed, rng.randrange(25, 801, 5), rng.choice((2, 4, 6, 8))

    jobs = [issue() for _ in range(32)]
    loose = rng.randrange(_PACK)
    frames = []
    for step in range(24):
        if step:
            count = rng.randint(16, 27) if turnover else rng.randint(1, 3)
            for i in rng.sample(range(len(jobs)), count):
                job, proof, signed, copies, up = jobs[i]
                if signed == proof and rng.randrange(4):
                    jobs[i] = issue()  # Completed job frees this queue slot.
                    continue
                if signed != proof and rng.randrange(3):
                    signed = proof
                elif rng.randrange(2):
                    proof += 1
                else:
                    copies += rng.choice((10, 25, 50))
                jobs[i] = job, proof, signed, copies, up
            if turnover or rng.randrange(4) == 0:
                loose = rng.randrange(_PACK)
        frames.append((loose, tuple(_ticket(*job) for job in jobs)))
    return tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _sheets(copies, up):
    fit = int(up)
    return (int(copies) + fit - 1) // fit


def _release(proof, signed, sheets):
    return sheets + _SETUP if proof == signed else 0


def _slip(job, proof, signed, released):
    if released:
        return b"%s %s PRINT %d" % (job, proof, released)
    return b"%s %s HOLD signed=%s" % (job, proof, signed)


def _total(*runs):
    return sum(runs)


def _packs(needed, loose):
    return max(0, (needed - loose + _PACK - 1) // _PACK)


def direct(payload):
    find = re.compile(_TICKET).search
    replies = []
    for loose, documents in payload:
        needed = 0
        slips = []
        for document in documents:
            job, proof, signed, copies, up = find(document).groups()
            run = _sheets(copies, up) + _SETUP if proof == signed else 0
            needed += run
            slips.append(_slip(job, proof, signed, run))
        replies.append((needed, _packs(needed, loose), *slips))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_TICKET)
    graph = engine.graph()
    frames = iter(payload)
    loose, documents = next(frames)
    previous = search.apply(documents)
    stock = graph.input(loose)
    slots, runs, slips = [], [], []
    for (hit,) in previous:
        refs = tuple(graph.input(v) for v in hit.values[1:])
        slots.append(refs)
        job, proof, signed, copies, up = refs
        sheets = graph.call(_sheets, copies, up)
        run = graph.call(_release, proof, signed, sheets)
        runs.append(run)
        slips.append(graph.call(_slip, job, proof, signed, run))
    needed = graph.call(_total, *runs)
    packs = graph.call(_packs, needed, stock)
    queue = graph.compile(needed, packs, *slips)
    replies = [queue.apply({})]

    for current, documents in frames:
        rows = search.apply(documents)
        edits = {} if current == loose else {stock: current}
        for refs, (old,), (new,) in zip(slots, previous, rows):
            if old.values != new.values:
                for i, ref in enumerate(refs, 1):
                    if old.values[i] != new.values[i]:
                        edits[ref] = new.values[i]
        replies.append(queue.apply(edits))
        previous, loose = rows, current
    return tuple(replies)
