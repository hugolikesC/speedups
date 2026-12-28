"""Preview the finishing order of new shots after a render queue edit."""

from random import Random


_PER_FRAME = (0, 2, 3, 4)
_LOAD = (0, 8, 12, 16)
_HANDOFF = 5


def label():
    return "Animation studio render queue previews"


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def reel():
        size = 5200 + pick(1301)
        strip = bytearray()
        while len(strip) < size:
            plate = (b"A", b"B", b"C", b".")[pick(4)]
            strip.extend(plate * (12 + pick(109)))
        return bytes(strip[:size])

    def proposals():
        jobs = []
        for _ in range(40):
            home = pick(8)
            partner = (home + 1 + pick(7)) % 8
            jobs.append((home, partner, 1 + pick(3), 12 + pick(181)))
        return tuple(jobs)

    def stream(turnover):
        initial = tuple(reel() for _ in range(8))
        lengths = list(map(len, initial))
        frames = []
        for index in range(18):
            lane = pick(len(initial))
            n = lengths[lane]
            if turnover or index % 6 == 0:
                jobs = proposals()
            if turnover:
                start, end, patch = 0, n, reel()
            else:
                # A pickup, a trim, an approval or a replacement shot.
                span = 12 + pick(49)
                plate = bytes([65 + pick(3)])
                edit = pick(5)
                if edit == 0:
                    start, end, patch = n, n, plate * span
                elif edit == 1:
                    start, end, patch = n - span, n, b""
                else:
                    start = pick(n - span + 1)
                    end = start + span
                    patch = b"." * span if edit == 2 else plate * (12 + pick(49))
            frames.append((lane, start, end, patch, jobs))
            lengths[lane] += len(patch) - (end - start)
        return initial, tuple(frames)

    return {"local": stream(False), "turnover": stream(True)}


def _summary(strip):
    # Approved frames issue no commands. Each change of plate between
    # remaining commands loads the destination plate once.
    pending = strip.replace(b".", b"")
    if not pending:
        return 0, 0
    a, b = pending.count(b"A"), pending.count(b"B")
    work = (a * _PER_FRAME[1] + b * _PER_FRAME[2] +
            (len(pending) - a - b) * _PER_FRAME[3])
    work += _LOAD[pending[0] - 64]
    work += _LOAD[1] * (pending.count(b"BA") + pending.count(b"CA"))
    work += _LOAD[2] * (pending.count(b"AB") + pending.count(b"CB"))
    work += _LOAD[3] * (pending.count(b"AC") + pending.count(b"BC"))
    return pending[-1] - 64, work


def direct(payload):
    initial, frames = payload
    strips = list(initial)
    summaries = list(map(_summary, initial))
    replies = []
    for lane, start, end, patch, jobs in frames:
        old = strips[lane]
        strips[lane] = old[:start] + patch + old[end:]
        resident, work = summaries[lane] = _summary(strips[lane])
        ordered = []
        for i, (home, partner, plate, length) in enumerate(jobs):
            current, cost = summaries[home]
            chosen = home
            if current != plate:
                cost += _LOAD[plate]
                other, queued = summaries[partner]
                if other == plate and queued + _HANDOFF < cost:
                    chosen, cost = partner, queued + _HANDOFF
            ordered.append((cost + length * _PER_FRAME[plate], i, chosen))
        ordered.sort()
        replies.append((lane, resident, work, tuple(ordered)))
    return tuple(replies)


def integrated(engine, payload):
    initial, frames = payload
    transitions, costs = [], []
    for previous in range(4):
        destinations = bytearray([previous]) * 256
        charges = [0] * 256
        for plate, symbol in enumerate(b"ABC", 1):
            destinations[symbol] = plate
            charges[symbol] = _PER_FRAME[plate]
            if previous != plate:
                charges[symbol] += _LOAD[plate]
        transitions.append(bytes(destinations))
        costs.append(tuple(charges))
    table, weights = tuple(transitions), tuple(costs)
    names = tuple((f"resident{i}", f"work{i}") for i in range(len(initial)))
    fields = {}
    scans = []
    for i, strip in enumerate(initial):
        scan = engine.scan(table, weights)
        scans.append(scan)
        tag, total = names[i]
        fields[tag], fields[total] = scan.apply(strip)

    def quote(job, read):
        home, partner, plate, length = job
        tag, total = names[home]
        cost = read(total)
        chosen = home
        if read(tag) != plate:
            cost += _LOAD[plate]
            other_tag, other_total = names[partner]
            if read(other_tag) == plate:
                alternative = read(other_total) + _HANDOFF
                if alternative < cost:
                    chosen, cost = partner, alternative
        return cost + length * _PER_FRAME[plate], chosen

    estimates = engine.watch(quote, fields)
    replies = []
    for lane, start, end, patch, jobs in frames:
        resident, work = scans[lane].edit(start, end, patch)
        tag, total = names[lane]
        quotes = estimates.apply(jobs, {tag: resident, total: work})
        ordered = [(cost, i, chosen) for i, (cost, chosen) in enumerate(quotes)]
        ordered.sort()
        replies.append((lane, resident, work, tuple(ordered)))
    return tuple(replies)
