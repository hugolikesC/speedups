"""Shift coverage and machine availability in a network of sixteen factories."""

from itertools import product
from operator import itemgetter
from random import Random


def _availability(q, read, ask):
    if q < 128:  # Hypothetical day or night roster for one eight-machine bank.
        return read(q % 64) & read(64 + q)
    if q < 192:  # Selected roster. A closed factory has no available machines.
        bank = q - 128
        shift = read(192 + bank // 4)
        return 0 if shift is None else ask(shift * 64 + bank)
    if q < 704:
        bank, machine = divmod(q - 192, 8)
        return (ask(128 + bank) >> (7 - machine)) & 1
    if q < 720:
        start = 128 + 4 * (q - 704)
        return (
            ask(start).bit_count() + ask(start + 1).bit_count()
            + ask(start + 2).bit_count() + ask(start + 3).bit_count()
        )
    # Four sites per region. The last question sums the four regions.
    start = 704 + 4 * (q - 720)
    return ask(start) + ask(start + 1) + ask(start + 2) + ask(start + 3)


class _Board:
    """Keep current machine bits and totals directly indexed by question ID."""

    def __init__(self, initial):
        self.inputs = list(initial)
        self.answers = [0] * 725
        # A register's leftmost bit corresponds to the first machine.
        self.bits = tuple(product((0, 1), repeat=8))
        self._refresh(range(64))

    def _refresh(self, banks):
        state, out, bits = self.inputs, self.answers, self.bits
        for bank in banks:
            ready = state[bank]
            day = out[bank] = ready & state[64 + bank]
            night = out[64 + bank] = ready & state[128 + bank]
            site = bank // 4
            shift = state[192 + site]
            current = 0 if shift is None else (night if shift else day)
            old = out[128 + bank]
            if current == old:
                continue
            out[128 + bank] = current
            start = 192 + 8 * bank
            out[start:start + 8] = bits[current]
            delta = current.bit_count() - old.bit_count()
            out[704 + site] += delta
            out[720 + site // 4] += delta
            out[724] += delta

    def apply(self, edits, requests):
        if edits:
            dirty = set()
            for slot, value in edits.items():
                self.inputs[slot] = value
                if slot < 192:
                    dirty.add(slot % 64)
                else:
                    start = (slot - 192) * 4
                    dirty.update(range(start, start + 4))
            self._refresh(dirty)
        if not requests:
            return ()
        if len(requests) == 1:
            return (self.answers[requests[0]],)
        return itemgetter(*requests)(self.answers)


def special(initial, count, compute):
    """This control implements the fixed register layout directly."""
    return _Board(initial)


def _page(tick, focus):
    # Some updates reach the server between dashboard polls.
    if tick % 20 == 19:
        return ()
    poll = tick % 5
    ids = []
    if poll != 1:
        ids.extend((724, *range(720, 724), *range(704, 720)))
    if poll != 4:
        sites = (focus,) if poll == 1 else (focus, (focus + 4) % 16)
        for site in sites:
            ids.append(704 + site)
            for bank in range(site * 4, site * 4 + 4):
                ids.append(128 + bank)
                ids.extend(range(192 + 8 * bank, 200 + 8 * bank))
            if poll == 0:  # Hourly staffing review shows both rosters.
                for base in (0, 64):
                    start = base + site * 4
                    ids.extend(range(start, start + 4))
    return tuple(ids)


def cases(seed: int):
    rng = Random(seed)

    def pick(stop):
        return int(rng.random() * stop)

    def register(chance):
        return sum(1 << i for i in range(8) if rng.random() < chance)

    # Four time zones with staggered handovers. One service window per region.
    closures = {region * 4 + pick(4): 5 + pick(110) for region in range(4)}

    def shifts(tick):
        result = []
        for site in range(16):
            start = closures.get(site)
            if start is not None and start <= tick < start + 4:
                result.append(None)
            else:
                zone, local = divmod(site, 4)
                result.append((tick + 30 * zone + 2 * local) % 120 // 60)
        return result

    state = [register(p) for p in (0.94, 0.90, 0.68) for _ in range(64)]
    state.extend(shifts(0))
    initial = prior = tuple(state)
    first_site = pick(16)
    returns = {}
    frames = []
    for tick in range(120):
        if tick:
            state[192:] = shifts(tick)
            for bank, bit in returns.pop(tick, ()):
                state[bank] |= bit
            # Short interruptions end one to five polls later.
            for _ in range(pick(4)):
                bank, bit = pick(64), 1 << pick(8)
                if state[bank] & bit:
                    state[bank] ^= bit
                    returns.setdefault(tick + 1 + pick(5), []).append((bank, bit))
            # Staffing corrections can arrive for an inactive shift.
            if rng.random() < 0.65:
                state[64 + pick(128)] ^= 1 << pick(8)
        edits = {i: v for i, v in enumerate(state) if v != prior[i]}
        prior = tuple(state)
        focus = (first_site + tick // 5) % 16
        frames.append((edits, _page(tick, focus)))
    return {"factory-availability": (initial, 725, _availability, frames)}
