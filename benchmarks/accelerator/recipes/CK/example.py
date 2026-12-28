"""Prioritize extra library staff across two service deadlines."""

from collections import Counter
from operator import add
from random import Random


_CODES = b"ABCDEFGHIJKLMNOPQRSTUVWX"
_SERVICES = ("shelf labels", "holds", "room bookings")
_LIMIT = 4


def label():
    return "Library relief for shelf labels holds and room bookings"


def _ticket(draw):
    service = (0, 0, 0, 0, 1, 1, 1, 1, 1, 2)[draw(10)]
    code = _CODES[3 * draw(8) + service]
    return code + 32 if draw(3) == 0 else code


def _cover(i, draw):
    blocks = (2, 5, 3)[i % 3] + draw(4)
    return 15 * (1 + draw(min(3, blocks))), 15 * blocks


def _reports(draw, turnover):
    frames = []
    for i in range(24):
        if not i or turnover:
            # The shift register retains settled tickets as dots.
            log = bytearray(_ticket(draw) if draw(12) == 0 else 46
                            for _ in range(6600 + draw(1401)))
            roster = [_cover(j, draw) for j in range(len(_CODES))]
        else:
            action = draw(4)
            if action == 0:
                log.extend(_ticket(draw) for _ in range(2 + draw(8)))
            elif action == 1:
                # Settle a batch of consecutive ticket numbers.
                start = draw(len(log) - 64)
                log[start:start + 64] = b"." * 64
            elif action == 2:
                # Earlier deadlines now apply to this batch of requests.
                start = draw(len(log) - 64)
                log[start:start + 64] = log[start:start + 64].lower()
            else:
                j = draw(len(roster))
                roster[j] = _cover(j, draw)
        frames.append((bytes(log), tuple(roster)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)

    def draw(stop):
        return int(rng.random() * stop)

    return {"local": _reports(draw, False), "turnover": _reports(draw, True)}


def _scan(data):
    counts = Counter(data)
    return tuple(counts[c] for c in _CODES + _CODES.lower())


def _merge(left, right):
    return tuple(map(add, left, right))


def _work(service, count):
    if service == 0:
        return count + 3 * ((count + 11) // 12)
    if service == 1:
        return 2 * count + 4 * ((count + 5) // 6)
    return 10 * count


def _minutes(counts):
    # Rush and regular work are prepared in separate batches.
    result = []
    for i in range(len(_CODES)):
        early = _work(i % 3, counts[i + len(_CODES)])
        result.append((early, early + _work(i % 3, counts[i])))
    return tuple(result)


def _shortage(demand, cover):
    return max(0, demand[0] - cover[0], demand[1] - cover[1])


def _relief(minutes):
    return (minutes + 14) // 15


def _watched(queue, read):
    demand = read(queue)
    if demand[1] == 0:
        return 0
    return _shortage(demand, read("cover_" + queue))


def _report(pairs):
    return tuple((i // 3 + 1, _SERVICES[i % 3], blocks)
                 for i, blocks in pairs if blocks)


def direct(payload):
    out = []
    for ledger, roster in payload:
        demand = _minutes(_scan(ledger))
        scores = [_relief(_shortage(d, c)) for d, c in zip(demand, roster)]
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        out.append(_report((i, scores[i]) for i in order[:_LIMIT]))
    return tuple(out)


def integrated(engine, payload):
    loads = engine.documents(_scan, _merge).then(_minutes)
    priority = engine.watch(_watched, {}).then(_relief).top(_LIMIT)
    queues = tuple(_CODES.decode("ascii"))
    cover_names = tuple("cover_" + q for q in queues)
    out = []
    for ledger, roster in payload:
        demand = loads.apply(ledger)
        fields = dict(zip(queues, demand))
        fields.update(zip(cover_names, roster))
        leaders = priority.apply(queues, fields)
        # The ranking returns positions. Recover exact blocks for those rows.
        out.append(_report((i, _relief(_shortage(demand[i], roster[i]))) for i in leaders))
    return tuple(out)
