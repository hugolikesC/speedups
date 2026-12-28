"""Pick an expedited shortlist from a fresh release of warehouse lines."""

from heapq import heappush, heapreplace
from random import Random


# Fixed names of the settings supplied by the warehouse, in field order.
_ZONES = tuple((f"wait{z}", f"unit{z}", f"walk{z}", f"limit{z}", f"feed{z}")
               for z in range(16))
_LANES = tuple((f"pack{p}", f"cart{p}", f"exit{p}") for p in range(4))
_CREW = 8


def label():
    return "Expedited warehouse picks"


def k():
    return _CREW


def score(item, read):
    """Expected finish minus dispatch cutoff, in seconds."""
    wait, unit, walk, limit, feed = _ZONES[(item >> 2) & 15]
    pack, cart, outlet = _LANES[item & 3]
    pieces = 1 + ((item >> 6) & 31)
    depth = (item >> 11) & 63
    transfer = read(walk) + read(cart)
    if pieces <= read(limit):
        delay = read("belt")
        if delay < transfer:
            transfer = min(transfer, read(feed) + delay + read(outlet))
    finish = read("now") + read(wait) + 2 * depth + pieces * read(unit) + transfer + read(pack)
    return finish - (item >> 17)


def post(value):
    """Round lateness upward in half-minute bands, including negative slack."""
    return (value + 29) // 30


def special(payload):
    initial, frames = payload
    settings = dict(initial)
    replies = []
    for changes, items in frames:
        settings.update(changes)
        now, belt = settings["now"], settings["belt"]
        zones = []
        lanes = []
        for wait, unit, walk, limit, feed in _ZONES:
            travel = settings[walk]
            zones.append((now + settings[wait] + travel, settings[unit],
                          settings[limit], travel - settings[feed]))
        for pack, cart, outlet in _LANES:
            travel = settings[cart]
            lanes.append((settings[pack] + travel, travel - settings[outlet] - belt))

        # An item may always go by cart. Even the most distant bin cannot
        # finish later than this bound under the faster-of-two rule.
        latest = (max(base + 32 * rate for base, rate, _, _ in zones)
                  + max(base for base, _ in lanes) + 2 * 63)
        best = []
        threshold = deadline_key = 0
        for pos, item in enumerate(items):
            if pos >= _CREW and item >= deadline_key:
                continue
            start, rate, limit, local_saving = zones[(item >> 2) & 15]
            ending, lane_saving = lanes[item & 3]
            pieces = 1 + ((item >> 6) & 31)
            late = start + ending + pieces * rate + 2 * ((item >> 11) & 63) - (item >> 17)
            if pos >= _CREW and late <= threshold:
                continue
            if pieces <= limit:
                saving = local_saving + lane_saving
                if saving > 0:
                    late -= saving
                    if pos >= _CREW and late <= threshold:
                        continue
            # Equal bands favor the earlier position, including duplicate requests.
            pair = ((late + 29) // 30, -pos)
            if pos < _CREW:
                heappush(best, pair)
                if pos + 1 < _CREW:
                    continue
            else:
                heapreplace(best, pair)
            threshold = 30 * best[0][0]
            deadline_key = (latest - threshold) << 17
        replies.append(tuple(-neg for _, neg in sorted(best, reverse=True)))
    return tuple(replies)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def stream(rush):
        clock = 8 * 3600 + draw(1800)
        initial = [("now", clock), ("belt", draw(60))]
        for wait, unit, walk, limit, feed in _ZONES:
            initial.extend(((wait, draw(100)), (unit, 2 + draw(5)),
                            (walk, 30 + draw(81)), (limit, 4 + draw(17)),
                            (feed, 8 + draw(30))))
        for pack, cart, outlet in _LANES:
            initial.extend(((pack, 20 + draw(81)), (cart, 15 + draw(56)),
                            (outlet, 5 + draw(26))))

        frames = []
        for wave in range(24):
            changes = []
            if wave:
                clock += 30 if rush else 120
                changes.append(("now", clock))
                if rush:
                    changes.append(("belt", draw(190)))
                    for wait, *_ in _ZONES:
                        changes.append((wait, draw(190)))
                    for pack, *_ in _LANES:
                        changes.append((pack, 20 + draw(160)))
                else:
                    first = draw(16)
                    for offset in range(1 + draw(3)):
                        changes.append((_ZONES[(first + offset) % 16][0], draw(100)))
                    changes.append((_LANES[draw(4)][0], 20 + draw(81)))
                    if draw(3) == 0:
                        changes.append(("belt", draw(60)))
                if rush or draw(4) == 0:
                    # A feed can pause or resume with a different tote limit.
                    changes.append((_ZONES[draw(16)][3], 0 if draw(3) == 0 else 4 + draw(17)))

            items = []
            aisle_group = 4 * draw(4)
            for _ in range(144 + draw(97)):
                zone = draw(16) if rush or draw(3) == 0 else aisle_group + draw(4)
                lane = draw(4)
                pieces = 1 + (draw(32) if draw(5) == 0 else draw(8))
                depth = draw(64)
                if rush:
                    # Four lanes close around a common outbound departure.
                    due = initial[0][1] + 900 + 15 * lane
                else:
                    # Each lane has its own staggered five-minute cutoffs.
                    due = (clock // 300 + 1 + draw(8)) * 300 + 45 * lane
                items.append((due << 17) | (depth << 11) | ((pieces - 1) << 6)
                             | (zone << 2) | lane)
            frames.append((tuple(changes), tuple(items)))
        return tuple(initial), tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}
