"""Rank individual delivery turns under a tabletop game's current market."""

from random import Random


_ORDERS = ("order0", "order1", "order2", "order3", "order4", "order5")
_QUOTAS = ("quota0", "quota1", "quota2", "quota3", "quota4", "quota5")
_AWARDS = ("award1", "award2", "award3", "award4", "award5", "award6")


def label():
    return "Harbour game - best delivery turns"


def k():
    return 8


def score(item, read):
    # One port seal above the 24 cargo bits. The seal earns no coins.
    port = item.bit_length() - 25
    coins = 3 * (item.bit_count() - 1)
    order = read(_ORDERS[port])
    if order:
        matching = (item & (15 << (4 * (order - 1)))).bit_count()
        if matching and matching >= read(_QUOTAS[port]):
            coins += read(_AWARDS[order - 1])
    return coins


def post(value):
    # Spare coins cannot be carried from one turn into another.
    return value // 4


def _board(draw):
    return (tuple((key, 1 + draw(6)) for key in _ORDERS)
            + tuple((key, 1 + draw(3)) for key in _QUOTAS)
            + tuple((key, 1 + draw(5)) for key in _AWARDS))


def _revision(draw):
    action = draw(5)
    if action == 0:
        return ()
    if action <= 2:
        port = draw(6)
        return ((_ORDERS[port], draw(7)), (_QUOTAS[port], 1 + draw(4)))
    return ((_AWARDS[draw(6)], 1 + draw(5)),)


def _delivery(draw, size):
    # Draw distinct tiles without replacement, then choose the destination.
    pool = list(range(24))
    cargo = 0
    for j in range(size):
        i = j + draw(24 - j)
        cargo |= 1 << pool[i]
        pool[i] = pool[j]
    return cargo | (1 << (24 + draw(6)))


def _session(draw, tournament):
    initial = _board(draw)
    # Each port has a two-tile starter and a recurring six-tile trade route.
    small = tuple((1 << (24 + p)) | (3 << (4 * p)) for p in range(6))
    large = tuple(small[p] | (15 << (4 * ((p + 1) % 6))) for p in range(6))
    regular = small + large
    sizes = (2, 3, 3, 4, 4, 5, 5, 6, 7, 8)
    frames = []
    turns = []
    for step in range(28):
        if tournament:
            # Each view selects a different table's late-game records.
            changes = _board(draw) if step else ()
            turns = [large[draw(6)] if draw(10) == 0 else _delivery(draw, 6 + draw(3))
                     for _ in range(144 + draw(81))]
        else:
            changes = _revision(draw) if step else ()
            count = 112 if step == 0 else (0 if draw(5) == 0 else 4 + draw(7))
            for _ in range(count):
                if draw(10) < 5:
                    turns.append(regular[draw(len(regular))])
                else:
                    turns.append(_delivery(draw, sizes[draw(len(sizes))]))
        frames.append((changes, tuple(turns)))
    return initial, tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"ordinary": _session(draw, False), "adverse": _session(draw, True)}


def _rules(fields):
    # Snapshot the six effective contracts. A suspended contract has no
    # relevant quantity or award, regardless of the other field values.
    rules = []
    for p, key in enumerate(_ORDERS):
        family = fields[key]
        if family:
            mask = 15 << (4 * (family - 1))
            rules.append((mask, fields[_QUOTAS[p]], fields[_AWARDS[family - 1]]))
        else:
            rules.append((0, 1, 0))
    return tuple(rules)


def _leaders(items, piles, rules, cap, limit):
    # A full hold pays at most 29 coins, or seven points.
    bins = [[] for _ in range(8)]
    winners = []
    pending = 7
    for size in range(8, 0, -1):
        coins = 3 * size
        low, high = coins // 4, (coins + cap) // 4
        need = limit - len(winners)
        if low == high:
            bins[low].extend(piles[size][:need])
        elif piles[size]:
            # Only earlier positions in this pile are guaranteed to win
            # ties against its unseen tail. Other piles may start later.
            best = bins[high]
            stop = len(best) + need
            for pos in piles[size]:
                item = items[pos]
                mask, quota, award = rules[item.bit_length() - 25]
                if (item & mask).bit_count() >= quota:
                    bins[(coins + award) // 4].append(pos)
                    if len(best) == stop:
                        break
                else:
                    bins[low].append(pos)

        # A lower pile can still supply an earlier position on a tie.
        ceiling = (coins - 3 + cap) // 4 if size > 1 else -1
        while pending > ceiling:
            positions = bins[pending]
            if positions:
                positions.sort()
                need = limit - len(winners)
                if len(positions) >= need:
                    winners.extend(positions[:need])
                    return tuple(winners), pending
                winners.extend(positions)
            pending -= 1
    raise AssertionError("too few turns")


def special(payload):
    """Maintain stable size groups and emit only settled point bands."""
    initial, frames = payload
    fields = dict(initial)
    previous = ()
    limit = k()
    replies = []
    rules = _rules(fields)
    cap = max(award for _, _, award in rules)
    piles = [[] for _ in range(9)]
    answer, cutoff = (), -1
    for changes, items in frames:
        next_rules = rules
        if changes:
            fields.update(changes)
            next_rules = _rules(fields)
        same = rules == next_rules
        if not same:
            rules = next_rules
            cap = max(award for _, _, award in rules)

        old = len(previous)
        if len(items) < old or items[:old] != previous:
            piles = [[] for _ in range(9)]
            old = 0
        largest = 0
        for pos in range(old, len(items)):
            size = items[pos].bit_count() - 1
            piles[size].append(pos)
            if size > largest:
                largest = size
        # Later positions at the previous boundary lose the tie.
        keep = old and same and (not largest or (3 * largest + cap) // 4 <= cutoff)
        if not keep:
            answer, cutoff = _leaders(items, piles, rules, cap, limit)
        replies.append(answer)
        previous = items
    return tuple(replies)
