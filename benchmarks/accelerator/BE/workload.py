"""Pick carton labels for a proof sheet using ordered, unbreakable text blocks."""

from collections import defaultdict
from random import Random


_GAP = 15       # tenths of a millimetre between consecutive blocks on a line
_STEP = 20      # difference between successive strip sizes
_PROOFS = 12


def label():
    return "Carton label wrap proofs"


def k():
    return _PROOFS


def _text(rng):
    # Five measured block widths in print order, stored in successive bytes.
    return (rng.randint(85, 220) | rng.randint(72, 208) << 8
            | rng.randint(58, 177) << 16 | rng.randint(54, 162) << 24
            | rng.randint(46, 128) << 32)


def _ticket(rng, text):
    return text << 4 | (8 if rng.randrange(3) == 0 else 0) | rng.randrange(8)


def _preset(rng, die):
    return ((f"strip_{die}", rng.randrange(335, 501, 5)),
            (f"rows_{die}", rng.choice((2, 2, 3))),
            (f"logo_{die}", rng.randrange(65, 121, 5)))


def _stream(rng, replacement_jobs):
    initial = tuple(pair for die in range(8) for pair in _preset(rng, die))
    settings = dict(initial)
    if not replacement_jobs:
        titles = [_text(rng) for _ in range(300)]
        catalog = [_ticket(rng, rng.choice(titles)) for _ in range(480)]
        queue = [rng.choice(catalog) for _ in range(240)]

    frames = []
    for frame in range(24):
        changes = []
        if replacement_jobs:
            # A print shop imports new layouts and a fresh manifest for each job.
            for die in rng.sample(range(8), rng.randint(2, 6)):
                changes.extend(_preset(rng, die))
            queue = []
            for _ in range(rng.randint(192, 288)):
                if queue and rng.randrange(12) == 0:
                    queue.append(rng.choice(queue))
                else:
                    queue.append(_ticket(rng, _text(rng)))
        elif frame:
            # Staff correct a few print slots between successive proofs.
            for pos in rng.sample(range(len(queue)), rng.randint(2, 8)):
                queue[pos] = rng.choice(catalog)
            if frame % 3 == 0:
                die = rng.randrange(8)
                name = ("strip", "logo", "strip", "rows")[frame // 3 % 4]
                field = f"{name}_{die}"
                if name == "rows":
                    value = 5 - settings[field]
                else:
                    value = settings[field] + rng.choice((-15, -10, 10, 15))
                changes.append((field, value))
                settings[field] = value
        frames.append((tuple(changes), tuple(queue)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}


def _required(text, rows):
    """Minimum possible maximum line width for the given ordered blocks."""
    a = text & 255
    b = (text >> 8) & 255
    c = (text >> 16) & 255
    d = (text >> 24) & 255
    e = text >> 32
    gap = _GAP
    ab, de = a + gap + b, d + gap + e
    abc, cde = ab + gap + c, c + gap + de

    if rows == 2:
        # Moving the middle block to the shorter outside pair is at least
        # as good as adding it to the longer one. Only the longer outside
        # pair could benefit from being split further.
        if ab <= de:
            if abc >= de:
                return abc
            return min(de, max(abc + gap + d, e))
        if cde >= ab:
            return cde
        return min(ab, max(a, b + gap + cde))

    # For three lines, either two pairs or one triple must share a line.
    bc, cd = b + gap + c, c + gap + d
    grouped = min(max(ab, cd), max(ab, de), max(bc, de),
                  abc, bc + gap + d, cde)
    return max(a, b, c, d, e, grouped)


def score(item, read):
    die = item & 7
    available = read(f"strip_{die}")
    if item & 8:
        available -= read(f"logo_{die}")
    return _required(item >> 4, read(f"rows_{die}")) - available


def post(value):
    return 0 if value <= 0 else (value + _STEP - 1) // _STEP


def _layouts(fields):
    result = [None] * 16
    for die in range(8):
        rows = fields.get(f"rows_{die}")
        width = fields.get(f"strip_{die}")
        if rows is None or width is None:
            continue
        result[die] = rows, width
        logo = fields.get(f"logo_{die}")
        if logo is not None:
            result[die | 8] = rows, width - logo
    return result


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    layouts = _layouts(fields)
    # Measurements depend only on line count and text. Projected results
    # additionally depend on the effective width of the current strip.
    measured = {2: {}, 3: {}}
    projections = [{} for _ in layouts]
    cold = False
    answers = []
    for changes, items in frames:
        if changes:
            fields.update(changes)
            revised = _layouts(fields)
            for slot, pair in enumerate(revised):
                if pair != layouts[slot]:
                    projections[slot] = {}
            layouts = revised

        buckets = defaultdict(list)
        # After a run of mostly new measurements, keep admitting a prefix
        # so that a return to repeated work is visible on the next frame.
        admitted = min(len(items), 32) if cold else len(items)
        before = len(measured[2]) + len(measured[3])
        for pos, item in enumerate(items[:admitted]):
            slot = item & 15
            table = projections[slot]
            band = table.get(item)
            if band is None:
                rows, available = layouts[slot]
                text = item >> 4
                widths = measured[rows]
                width = widths.get(text)
                if width is None:
                    width = _required(text, rows)
                    widths[text] = width
                band = post(width - available)
                table[item] = band
            if band:
                buckets[band].append(pos)
        misses = len(measured[2]) + len(measured[3]) - before
        cold = 4 * misses > 3 * admitted
        for pos in range(admitted, len(items)):
            item = items[pos]
            rows, available = layouts[item & 15]
            deficit = _required(item >> 4, rows) - available
            if deficit > 0:
                buckets[(deficit + _STEP - 1) // _STEP].append(pos)

        # Each list is already in tie order. Zero is a known lower bound.
        winners = []
        for band in sorted(buckets, reverse=True):
            winners.extend(buckets[band][:_PROOFS - len(winners)])
            if len(winners) == _PROOFS:
                break
        if len(winners) < _PROOFS:
            positive = set(winners)
            for pos in range(_PROOFS):
                if pos not in positive:
                    winners.append(pos)
                    if len(winners) == _PROOFS:
                        break
        answers.append(tuple(winners))
    return tuple(answers)
