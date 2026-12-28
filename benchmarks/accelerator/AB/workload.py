"""Preview how many extra quarter-hours a theatre rehearsal needs."""

from functools import cache
from random import Random


def label():
    return "Theatre rehearsal booking extensions"


def _turnaround(profile):
    """Minutes before and after the rehearsal, excluding scheduled pauses."""
    kind = profile >> 9
    if kind == 0:                       # Table read
        return 10

    if profile & 128:                   # Scenery already standing
        ready = clear = 5
    else:
        flats = profile & 15
        ready = 10 + 3 * flats
        clear = 5 + 2 * flats

    if kind >= 2:                       # Technical or dress rehearsal
        booth = 6 + 4 * ((profile >> 4) & 7)
        if profile & 256:               # Booth and deck have separate crews
            ready = max(ready, booth)
        else:
            ready += booth
        if kind == 3:
            ready += 20                 # Seat the invited audience
            clear += 10
    return ready + clear


def score(item):
    """Signed minutes over the proposed opening."""
    available = item & 63
    work = ((item >> 6) & 31) + 1
    pauses = (work - 1) // 6
    return 15 * (work + pauses - available) + _turnaround(item >> 11)


def post(value):
    """Extra whole quarter-hours to request, zero if the call fits."""
    return (value + 14) // 15 if value > 0 else 0


def _fill_technical(allowance, profile):
    """One technical calculation also supplies its corresponding dress call."""
    tech = profile & ~512  # clear the bit that distinguishes dress from tech
    blocks = post(_turnaround(tech))
    if tech & 128:
        # A standing set makes all sixteen scenery counts equivalent.
        start = tech & ~15
        allowance[start:start + 16] = [blocks] * 16
        allowance[start + 512:start + 528] = [blocks + 2] * 16
    else:
        allowance[tech] = blocks
        allowance[tech + 512] = blocks + 2
    return allowance[profile]


def special(payload):
    _, frames = payload
    # Table reads always need one block. Blocking ignores lighting and crew.
    deck = [post(_turnaround(512 + f)) for f in range(16)]
    blocking = (deck * 8 + [1] * 128) * 2
    # All real allowances are positive, so zero denotes an unseen profile.
    allowance = [1] * 512 + blocking + [0] * 1024
    occupied = tuple(1 + j + j // 6 for j in range(32))

    def extend(item):
        profile = item >> 11
        blocks = allowance[profile]
        if not blocks:
            blocks = _fill_technical(allowance, profile)
        extra = blocks + occupied[(item >> 6) & 31] - (item & 63)
        return extra if extra > 0 else 0

    # One frame fills the cache and the next exposes reuse between frames.
    # On mostly fresh input, keep the small tables alone.
    lookup = cache(extend)
    answers = []
    for _, items in frames:
        answers.append(tuple(map(lookup, items)))
        if len(answers) == 2:
            stats = lookup.cache_info()
            if 4 * stats.hits < stats.misses:
                lookup.cache_clear()
                lookup = extend
    return tuple(answers)


def _frame(calls, openings):
    # Each cell is a complete request, in call order then opening order.
    items = tuple((kind << 20) | (separate << 19) | (standing << 18)
                  | (banks << 15) | (flats << 11) | ((work - 1) << 6) | free
                  for kind, work, flats, banks in calls
                  for free, standing, separate in openings)
    return (), items


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def pick(options):
        return options[draw(len(options))]

    def opening():
        return pick((4, 6, 8, 10, 12, 12, 14, 16, 18, 20)), draw(2), draw(2)

    # One production compares its calls against available hall bookings.
    calls = [(i % 4, pick((4, 6, 8, 10, 12, 14, 16)), draw(9), draw(5))
             for i in range(22 + draw(5))]
    openings = [opening() for _ in range(7 + draw(3))]
    ordinary = [_frame(calls, openings)]
    for _ in range(27):
        edit = draw(10)
        if edit < 4:
            i = draw(len(calls))
            kind, work, flats, banks = calls[i]
            if edit == 0:
                kind = (kind + 1 + draw(3)) % 4
            elif edit == 1:
                work = min(32, max(1, work + pick((-2, -1, 1, 2))))
            elif edit == 2:
                flats = draw(11)
            else:
                banks = draw(8)
            calls[i] = kind, work, flats, banks
        elif edit == 4 and len(openings) < 10:
            openings.insert(draw(len(openings) + 1), opening())
        elif edit == 5 and len(openings) > 6:
            openings.pop(draw(len(openings)))
        else:
            i = draw(len(openings))
            free, standing, separate = openings[i]
            if edit == 6:
                standing = 1 - standing
            elif edit == 7:
                separate = 1 - separate
            else:
                free = max(0, min(63, free + pick((-4, -2, 1, 2, 4))))
            openings[i] = free, standing, separate
        ordinary.append(_frame(calls, openings))

    # Each preview now brings a new touring programme and local resources.
    adverse = []
    for _ in range(28):
        calls = [(draw(4), 2 + draw(23), draw(16), draw(8))
                 for _ in range(19 + draw(9))]
        openings = [(3 + draw(30), draw(2), draw(2))
                    for _ in range(6 + draw(4))]
        adverse.append(_frame(calls, openings))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}
