"""Rank supermarket refill tickets as sales counters change."""

from bisect import insort
from random import Random


_K = 8
_CASE = 6
_EXTRA = 12


def label():
    return "Supermarket refill priorities from sales counters"


def k():
    return _K


def _allowance(family, read):
    surplus = read(f"sold_{family}") - read(f"plan_{family}")
    if surplus <= 0:
        return 0
    lines = read(f"lines_{family}")
    return min(_EXTRA, 1 + (surplus - 1) // lines)


def score(item, read):
    target = (item >> 6) & 63
    on_shelf = item & 63
    return target - on_shelf + _allowance(item >> 12, read)


def post(value):
    return (value + _CASE - 1) // _CASE if value > 0 else 0


def _first_pass(items, allowances):
    """Count by priority on a board that may be seen only once."""
    bins = [[] for _ in range(post(63 + _EXTRA) + 1)]
    for i, item in enumerate(items):
        need = ((item >> 6) & 63) - (item & 63) + allowances[item >> 12]
        tier = (need + _CASE - 1) // _CASE if need > 0 else 0
        bucket = bins[tier]
        if len(bucket) < _K:
            bucket.append(i)
    best = []
    for bucket in reversed(bins):
        best.extend(bucket)
        if len(best) >= _K:
            break
    return tuple(best[:_K])


def _prepare(items):
    """A common allowance translates every key within a residue class."""
    n = len(items)
    families = {}
    for i, item in enumerate(items):
        gap = ((item >> 6) & 63) - (item & 63)
        if gap <= -_EXTRA:
            continue
        family = item >> 12
        record = families.get(family)
        if record is None:
            record = families[family] = ([[] for _ in range(_CASE)], [None] * _CASE)
        quotient, residue = divmod(gap + _CASE - 1, _CASE)
        key = i - quotient * n
        lane = record[0][residue]
        if len(lane) == _K:
            if key >= lane[-1]:
                continue
            lane.pop()
        insort(lane, key)
    return families


def _leaders(record, allowance, n):
    lanes, profiles = record
    whole, remainder = divmod(allowance, _CASE)
    keys = profiles[remainder]
    if keys is None:
        # Crossing the rounding boundary moves the entire lane up one tier.
        split = _CASE - remainder
        keys = []
        for residue, lane in enumerate(lanes):
            if residue < split:
                keys.extend(lane)
            else:
                keys.extend(key - n for key in lane)
        keys.sort()
        profiles[remainder] = keys = keys[:_K]
    shift = n * whole
    # Negative keys are precisely the strictly positive case counts.
    return [key - shift for key in keys if key < shift]


def _select(leaders, n):
    keys = []
    for group in leaders.values():
        keys.extend(group)
    keys.sort()
    result = [key % n for key in keys[:_K]]
    if len(result) == _K:
        return tuple(result), keys[_K - 1]
    # Every positive position is present. Zeroes tie by original position.
    for i in range(_K):
        if i not in result:
            result.append(i)
            if len(result) == _K:
                break
    return tuple(result), 0


def special(payload):
    """Keep only a short ranked list for each independently changing family."""
    initial, frames = payload
    fields = dict(initial)
    family_of = {name: int(name.split("_")[1]) for name in fields}
    allowances = {f: _allowance(f, fields.__getitem__)
                  for f in dict.fromkeys(family_of.values())}
    previous = records = leaders = None
    result = []
    for changes, items in frames:
        fields.update(changes)
        changed = []
        for family in dict.fromkeys(family_of[name] for name, _ in changes):
            allowance = _allowance(family, fields.__getitem__)
            if allowance != allowances[family]:
                allowances[family] = allowance
                changed.append(family)

        if items != previous:
            previous = items
            records = leaders = None
            answer = _first_pass(items, allowances)
        elif changed:
            n = len(items)
            if records is None:
                records = _prepare(items)
                leaders = {f: _leaders(rec, allowances[f], n) for f, rec in records.items()}
                answer, cutoff = _select(leaders, n)
            else:
                rerank = False
                for family in changed:
                    if family not in records:
                        continue
                    old = leaders[family]
                    new = _leaders(records[family], allowances[family], n)
                    if new != old:
                        leaders[family] = new
                        # If neither version can reach the previous last
                        # winner, this change cannot alter the displayed list.
                        if (old and old[0] <= cutoff) or (new and new[0] <= cutoff):
                            rerank = True
                if rerank:
                    answer, cutoff = _select(leaders, n)
        result.append(answer)
    return tuple(result)


def _ticket(rng, line):
    family, target = line
    count = rng.randint(0, target + _CASE)
    return (family << 12) | (target << 6) | count


def _stream(rng, rolling):
    # A fixed board includes one large family. A mobile team receives
    # changing subsets of a wider catalogue as new shelf counts arrive.
    lines = ([rng.randint(30, 36) for _ in range(12)] if rolling
             else [128, 40, 32, 24, 16, 16])
    plans = [size * rng.randint(9, 16) for size in lines]
    sold = [plan + rng.randint(-2 * size, 5 * size) for plan, size in zip(plans, lines)]
    initial = []
    catalogue = []
    for f, size in enumerate(lines):
        initial.extend(((f"sold_{f}", sold[f]), (f"plan_{f}", plans[f]), (f"lines_{f}", size)))
        for _ in range(size):
            target = _CASE * rng.choice((2, 2, 3, 3, 4, 4, 5, 6))
            catalogue.append((f, target))
    rng.shuffle(catalogue)
    if not rolling:
        board = [_ticket(rng, line) for line in catalogue]

    frames = []
    for turn in range(20 if rolling else 24):
        changes = []
        if turn:
            if rolling:
                updates = rng.sample(range(len(lines)), rng.randint(6, len(lines)))
            else:
                updates = (0 if rng.randrange(3) else rng.randrange(1, len(lines)),)
            for f in updates:
                size = lines[f]
                sold[f] = max(0, sold[f] + rng.randint(-2 * size, 2 * size))
                changes.append((f"sold_{f}", sold[f]))
                if rng.randrange(8) == 0:
                    plans[f] = max(size, plans[f] + rng.randint(-size, size))
                    changes.append((f"plan_{f}", plans[f]))
        if rolling:
            section = rng.sample(catalogue, rng.randint(160, 300))
            items = tuple(_ticket(rng, line) for line in section)
        else:
            if turn and turn % 8 == 0:
                for i in rng.sample(range(len(board)), rng.randint(4, 12)):
                    board[i] = _ticket(rng, catalogue[i])
            items = tuple(board)
        frames.append((tuple(changes), items))
    return tuple(initial), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}
