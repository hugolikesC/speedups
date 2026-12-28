"""Shortlist custom furniture assemblies at risk of missing their dispatch cart."""

from random import Random


_FREE = ("free_A", "free_B", "free_C", "free_D")
_JIG = ("jig_A", "jig_B", "jig_C", "jig_D")
_SETUP = ("fit_frame", "fit_door", "fit_drawer", "fit_shelf")
_KIT = ("kit_frame", "kit_door", "kit_drawer", "kit_shelf")
_LIMIT = 8


def label():
    return "Custom furniture assembly dispatch review"


def k():
    return _LIMIT


def score(item, read):
    bench = (item >> 2) & 3
    fixture = item & 3
    available = read(_FREE[bench])
    if read(_JIG[bench]) != fixture:
        available += read(_SETUP[fixture])
    parts = read(_KIT[fixture])
    duration = (item >> 4) & 127
    due = item >> 11
    return max(available, parts) + duration - due


def post(value):
    if value <= 0:
        return 0
    return 6 if value > 50 else (value + 9) // 10


def _starts(state):
    # Only the sixteen bench and fixture combinations consult live fields.
    kits = tuple(state[name] for name in _KIT)
    setup = tuple(state[name] for name in _SETUP)
    times = []
    for bench in range(4):
        free = state[_FREE[bench]]
        mounted = state[_JIG[bench]]
        for fixture in range(4):
            ready = free if mounted == fixture else free + setup[fixture]
            times.append(max(ready, kits[fixture]))
    return tuple(times)


def _shortlist(items, starts):
    bins = [[] for _ in range(7)]
    for pos, item in enumerate(items):
        slip = starts[item & 15] + ((item >> 4) & 127) - (item >> 11)
        if slip > 50:
            bins[6].append(pos)
            if len(bins[6]) == _LIMIT:
                return tuple(bins[6])
        else:
            bucket = bins[0 if slip <= 0 else (slip + 9) // 10]
            if len(bucket) < _LIMIT:
                bucket.append(pos)
    top = bins[6]
    for band in range(5, -1, -1):
        top.extend(bins[band])
        if len(top) >= _LIMIT:
            break
    return tuple(top[:_LIMIT])


def _certificate(items, answer):
    # Among losers sharing a start, only the smallest latest start matters.
    # The last winner's position splits strict and non-strict challengers.
    chosen = set(answer)
    pivot = answer[-1]
    before, after = {}, {}
    for pos, item in enumerate(items):
        if pos in chosen:
            continue
        group = item & 15
        latest = (item >> 11) - ((item >> 4) & 127)
        side = before if pos < pivot else after
        if group not in side or latest < side[group]:
            side[group] = latest
    winners = []
    for pos in answer:
        item = items[pos]
        winners.append((pos, item & 15, (item >> 11) - ((item >> 4) & 127)))
    return tuple(winners), tuple(before.items()), tuple(after.items())


def _valid(starts, proof):
    winners, before, after = proof
    previous, preceding = 7, -1
    for pos, group, latest in winners:
        band = post(starts[group] - latest)
        if band > previous or (band == previous and pos < preceding):
            return False
        previous, preceding = band, pos

    if previous == 0 and before:
        return False
    edge = 10 * previous
    for group, latest in before:
        if starts[group] - latest > edge - 10:
            return False
    if previous < 6:
        for group, latest in after:
            if starts[group] - latest > edge:
                return False
    return True


def special(payload):
    initial, frames = payload
    state = dict(initial)
    recent = {}
    out = []
    starts = None
    for changes, items in frames:
        if changes or starts is None:
            state.update(changes)
            starts = _starts(state)
        saved = recent.pop(items, None)
        if saved is not None and (saved[0] == starts or
                                  (saved[2] is not None and _valid(starts, saved[2]))):
            answer, proof = saved[1], saved[2]
        else:
            answer = _shortlist(items, starts)
            # Pay to summarize challengers only after the same panel has
            # survived two different sets of effective start times.
            proof = (_certificate(items, answer)
                     if saved is not None and saved[1] == answer else None)
        recent[items] = starts, answer, proof
        if len(recent) > 8:
            del recent[next(iter(recent))]
        out.append(answer)
    return tuple(out)


def _ticket(bench, fixture, minutes, due):
    return (due << 11) | (minutes << 4) | (bench << 2) | fixture


def _settings(pick):
    fields = []
    for b in range(4):
        fields.append((_FREE[b], 85 + pick(61)))
        fields.append((_JIG[b], pick(4)))
    for f in range(4):
        fields.append((_SETUP[f], 4 + pick(15)))
        fields.append((_KIT[f], 65 + pick(86)))
    return tuple(fields)


def _lot(pick, count):
    # Matched pieces on one dispatch cart often have identical tickets.
    pieces = []
    while len(pieces) < count:
        fixture = pick(4)
        bench = pick(4)
        minutes = 4 + pick(20)
        due = 100 + 10 * pick(25)
        code = _ticket(bench, fixture, minutes, due)
        copies = min(count - len(pieces), 1 + pick(3))
        pieces.extend([code] * copies)
    return tuple(pieces)


def _interleave(first, second):
    combined = []
    for i in range(max(len(first), len(second))):
        if i < len(first):
            combined.append(first[i])
        if i < len(second):
            combined.append(second[i])
    return tuple(combined)


def _ordinary(pick):
    initial = _settings(pick)
    state = dict(initial)
    lots = [_lot(pick, 44 + pick(15)) for _ in range(4)]
    frames = []
    # Two delivery lists, a shared loading window and the whole floor.
    visits = (0, 1, 3, 0, 2, 1, 0, 3, 2, 3)
    for step in range(40):
        if step == 20:
            lots[1] += _lot(pick, 8)
        screen = visits[step % len(visits)]
        if screen == 3:
            items = _interleave(lots[0] + lots[1], lots[2] + lots[3])
        else:
            a, b = ((0, 1), (2, 3), (1, 2))[screen]
            items = _interleave(lots[a], lots[b])
        event = pick(10)
        if event < 3:
            changes = ()
        elif event < 7:
            field = _FREE[pick(4)]
            changes = ((field, max(0, state[field] + pick(9) - 4)),)
        elif event < 9:
            field = _KIT[pick(4)]
            changes = ((field, 65 + pick(86)),)
        else:
            bench = pick(4)
            changes = ((_JIG[bench], pick(4)), (_FREE[bench], 85 + pick(61)))
        state.update(changes)
        frames.append((changes, items))
    return initial, tuple(frames)


def _adverse(pick):
    # Quote reviews combine standing work with a fresh bespoke order.
    initial = _settings(pick)
    standing = _lot(pick, 24)
    frames = []
    for _ in range(32):
        changes = _settings(pick)
        proposal = tuple(_ticket(pick(4), pick(4), 3 + pick(36), 135 + pick(226))
                         for _ in range(92 + pick(55)))
        frames.append((changes, _interleave(standing, proposal)))
    return initial, tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    return {"ordinary": _ordinary(pick), "adverse": _adverse(pick)}
