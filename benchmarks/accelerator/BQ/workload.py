"""Rank campground turnover tickets under alternative staffing plans."""

from bisect import bisect_left, insort
from random import Random


_AREAS = (("lake_staff", "lake_work"), ("pines_staff", "pines_work"),
          ("ridge_staff", "ridge_work"), ("grove_staff", "grove_work"),
          ("creek_staff", "creek_work"), ("dunes_staff", "dunes_work"))
_DURATIONS = (5, 8, 10, 12, 15, 18, 20, 25, 30, 40)
_BOUNDARIES = (75, 60, 45, 30, 15, 0)
_K = 8


def label():
    return "Campground turnover dispatch"


def k():
    return _K


def _delay(fields, read):
    staff, work = fields
    people = read(staff)
    if people == 0:
        return read("relief_eta")
    return (read(work) + people - 1) // people


def score(item, read):
    area, ticket = divmod(item, 100000)
    due, duration = divmod(ticket, 100)
    return _delay(_AREAS[area], read) + duration - due


def post(value):
    if value <= 0:
        return 0
    return min(6, (value + 14) // 15)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def shuffle(values):
        for i in range(len(values) - 1, 0, -1):
            j = pick(i + 1)
            values[i], values[j] = values[j], values[i]

    def tickets():
        # The lakeside area has the largest cluster of rental units. Other areas
        # have smaller clusters of picnic tables, cabins and shared shelters.
        jobs = []
        for area in range(len(_AREAS)):
            count = 80 + pick(30) if area == 0 else 18 + pick(12)
            for _ in range(count):
                due = 5 * (2 + pick(35))
                duration = _DURATIONS[pick(len(_DURATIONS))]
                jobs.append(area * 100000 + due * 100 + duration)
        shuffle(jobs)
        return tuple(jobs)

    def plan(allow_unstaffed):
        pairs = [("relief_eta", 45 + pick(61))]
        for area, (staff, work) in enumerate(_AREAS):
            if area == 0:
                pairs.extend(((staff, 2 + pick(4)), (work, 125 + pick(101))))
            else:
                people = pick(4) if allow_unstaffed else 1 + pick(3)
                pairs.extend(((staff, people), (work, 25 + pick(61))))
        return tuple(pairs)

    # During one briefing the dispatcher tries borrowing each smaller team.
    initial = plan(False)
    roster = dict(initial)
    items = tickets()
    options = [((), items)]

    def preview(*changes):
        options.append((changes, items))

    teams = list(_AREAS[1:])
    shuffle(teams)
    lake, backlog = _AREAS[0]
    home = roster[lake]
    for staff, work in teams:
        crew = roster[staff]
        preview((backlog, 120 + pick(121)))
        preview((staff, 0), (lake, home + crew))
        preview(("relief_eta", 40 + pick(71)))
        preview((work, 20 + pick(76)))
        preview((staff, crew), (lake, home))
        home = 2 + pick(4)
        preview((lake, home))

    # A month of opening boards. Both the staffing plan and the incoming
    # ticket order are replaced daily, so yesterday's positions do not carry.
    prior = plan(True)
    days = tuple((plan(True), tickets()) for _ in range(28))
    return {"ordinary": (initial, tuple(options)), "adverse": (prior, days)}


def _single_board(items, delays):
    # Position order already settles all ties within a band.
    bands = ([], [], [], [], [], [], [])
    urgent = bands[6]
    for pos, item in enumerate(items):
        area, ticket = divmod(item, 100000)
        late = delays[area] + ticket % 100 - ticket // 100
        if late > 75:
            urgent.append(pos)
            if len(urgent) == _K:
                return tuple(urgent)
        else:
            bands[(late + 14) // 15 if late > 0 else 0].append(pos)
    out = []
    for band in reversed(bands):
        out.extend(band[:_K - len(out)])
        if len(out) == _K:
            break
    return tuple(out)


def _winners(layers):
    out = []
    for level, by_area in enumerate(layers):
        eligible = []
        for positions in by_area:
            eligible.extend(positions)
        # Cumulative eligibility can include tickets already selected.
        eligible.sort()
        for pos in eligible:
            if pos in out:
                continue
            out.append(pos)
            if len(out) == _K:
                return tuple(out), level
    # All remaining positions tie at zero.
    for pos in range(_K):
        if pos not in out:
            out.append(pos)
            if len(out) == _K:
                break
    return tuple(out), len(layers)


class _RepeatBoard:
    """Earliest eligible positions by area and static time margin."""

    __slots__ = "index", "layers", "delays", "reply", "last_level"

    def __init__(self, items):
        groups = [[] for _ in _AREAS]
        for pos, item in enumerate(items):
            area, ticket = divmod(item, 100000)
            margin = ticket // 100 - ticket % 100
            groups[area].append((margin, pos))
        self.index = []
        for group in groups:
            margins, earliest = [], []
            prefix = [()]
            for margin, pos in sorted(group):
                # Eight earlier tickets with no more margin always outrank it.
                if len(earliest) == _K and pos > earliest[-1]:
                    continue
                insort(earliest, pos)
                if len(earliest) > _K:
                    earliest.pop()
                margins.append(margin)
                prefix.append(tuple(earliest))
            self.index.append((margins, prefix))
        self.layers = [[()] * len(_AREAS) for _ in _BOUNDARIES]
        self.delays = (None,) * len(_AREAS)
        self.reply = None
        self.last_level = len(_BOUNDARIES)

    def rank(self, delays):
        dirty = self.reply is None
        for area, wait in enumerate(delays):
            if wait == self.delays[area]:
                continue
            margins, prefix = self.index[area]
            for level, boundary in enumerate(_BOUNDARIES):
                # wait - margin > boundary is a strict upper bound on margin.
                stop = bisect_left(margins, wait - boundary)
                positions = prefix[stop]
                if self.layers[level][area] != positions:
                    self.layers[level][area] = positions
                    if level <= self.last_level:
                        dirty = True
        self.delays = delays
        if dirty:
            self.reply, self.last_level = _winners(self.layers)
        return self.reply


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    answers = []
    previous = last_delays = board = None
    for changes, items in frames:
        fields.update(changes)
        delays = tuple(_delay(area, read) for area in _AREAS)
        if items != previous:
            board = None
            reply = _single_board(items, delays)
        elif delays != last_delays:
            if board is None:
                board = _RepeatBoard(items)
            reply = board.rank(delays)
        answers.append(reply)
        previous, last_delays = items, delays
    return tuple(answers)
