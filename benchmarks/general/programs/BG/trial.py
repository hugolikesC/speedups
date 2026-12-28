"""Ordered previews after online edits of a sequence of immutable items."""

from random import Random


def _fields(state, part):
    quoted, escaped, field, width = state
    for c in part:
        if escaped:
            escaped = False
        elif c == '\\':
            escaped = True
            continue
        elif c == '"':
            quoted = not quoted
            continue
        elif c == ',' and not quoted:
            field += 1
            width = 0
            continue
        width += 1
    return quoted, escaped, field, width


def _stock(state, part):
    available, missed = state
    for delta in part:
        new = available + delta
        if new < 0:
            missed -= delta  # Ship the whole order or decline it.
        else:
            available = new
    return available, missed


def _pixel(state, part):
    r, g, b = state
    for red, green, blue, alpha in part:
        rest = 255 - alpha
        r = (r * rest + red * alpha + 127) // 255
        g = (g * rest + green * alpha + 127) // 255
        b = (b * rest + blue * alpha + 127) // 255
    return r, g, b


def _kernel(tag):
    if tag == 'fields':
        return _fields
    if tag == 'stock':
        return _stock
    if tag == 'pixel':
        return _pixel
    raise ValueError(tag)


def direct(payload):
    tag, seed, data, requests = payload
    advance = _kernel(tag)
    live = list(data)
    answers = []
    dirty = True
    for at, drop, put, read in requests:
        if drop or put:
            live[at:at + drop] = put
            dirty = True
        if read:
            if dirty:
                answer = advance(seed, live)
                dirty = False
            answers.append(answer)
    return tuple(answers), tuple(live)


class _Piece:
    __slots__ = ('items', 'before', 'after', 'memo')

    def __init__(self, items, multi):
        self.items = items
        self.before = self.after = None
        self.memo = {} if multi and len(items) >= 24 else None


def _cut(parts, at, multi):
    if at == 0:
        return 0
    for j, part in enumerate(parts):
        items = part.items
        if at < len(items):
            parts[j] = _Piece(items[:at], multi)
            parts.insert(j + 1, _Piece(items[at:], multi))
            return j + 1
        at -= len(items)
        if not at:
            return j + 1
    raise ValueError('invalid edit')


def _indexed(payload, multi):
    tag, seed, data, requests = payload
    advance = _kernel(tag)
    parts = [_Piece(data, multi)] if data else []
    answers = []
    dirty = True
    for at, drop, put, read in requests:
        if drop or put:
            start = _cut(parts, at, multi)
            stop = _cut(parts, at + drop, multi) if drop else start
            # Join tiny neighbors without evicting any long-piece history.
            if start and len(parts[start - 1].items) + len(put) < 24:
                start -= 1
                put = parts[start].items + put
            if stop < len(parts) and len(put) + len(parts[stop].items) < 24:
                put += parts[stop].items
                stop += 1
            parts[start:stop] = [_Piece(put, multi)] if put else []
            dirty = True
        if read:
            if dirty:
                state = seed
                for part in parts:
                    if state == part.before:
                        state = part.after
                        continue
                    memo = part.memo
                    if memo is None:
                        end = advance(state, part.items)
                    else:
                        end = memo.get(state)
                        if end is None:
                            end = advance(state, part.items)
                            if len(memo) == 8:
                                memo.clear()
                            memo[state] = end
                    part.before, part.after = state, end
                    state = end
                dirty = False
            answers.append(state)
    return tuple(answers), tuple(x for part in parts for x in part.items)


def strong(payload):
    """Remember the last exact transition across each surviving piece."""
    return _indexed(payload, False)


def optimized(payload):
    """Remember multiple entry states on long pieces, within this job."""
    return _indexed(payload, True)


def label():
    return (
        'Preview quoted field positions while revising an import row',
        'Replay stock receipts and unmet orders after backdated adjustments',
        'Preview a painted pixel under palette changes and new brush strokes',
        'Reconcile stock after scattered new receipts with little state reuse',
    )


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    # Proposed identifiers and columns, including unfinished quoting.
    tokens = ('board', 'bolt', '"nut,hex"', 'bolt\\,M6', 'pad', 'seal')
    row = tuple(','.join(tokens[pick(len(tokens))] for _ in range(80 + pick(20))))
    edits = []
    previous = 0
    for t in range(36):
        suffix = (',', ',new,', ',new,local,', ',"')[pick(4)]
        put = tuple(str(1000 + 10 * t + pick(10)) + suffix)
        edits.append((0, previous, put, True))
        previous = len(put)
    fields = ('fields', (False, False, 1, 0), row, tuple(edits))

    # A correction to opening stock and a new end-of-day order per preview.
    lots = tuple(1 + pick(4) for _ in range(10))
    log = lots + tuple(pick(16) - 8 for _ in range(680 + pick(80)))
    edits = []
    opening = 71
    for t in range(36):
        level = 68 + 3 * pick(4)
        edits.append((pick(10), 0, (level - opening,), False))
        opening = level
        edits.append((len(log) + 2 * t + 1, 0, (-1 - pick(10),), True))
    stock = ('stock', (71, 0), log, tuple(edits))

    def paint(alpha):
        return pick(256), pick(256), pick(256), alpha

    layers = tuple(paint(1 + pick(12)) for _ in range(198 + pick(40)))
    palette = tuple(paint(180 + pick(70)) for _ in range(4))
    base = 5 + pick(12)
    edits = []
    for t in range(30):
        edits.append((base, 1, (palette[pick(4)],), False))
        edits.append((len(layers) + t, 0, (paint(20 + pick(80)),), True))
    pixel = ('pixel', (232, 231, 228), layers, tuple(edits))

    # Scatter new delivery records throughout the same kind of ledger.
    records = tuple(pick(21) - 11 for _ in range(430 + pick(70)))
    edits = tuple((pick(len(records) + i + 1), 0, (1 + pick(20),), True)
                  for i in range(36))
    adverse = ('stock', (48, 0), records, edits)
    return {'first': fields, 'second': stock, 'third': pixel, 'adverse': adverse}
