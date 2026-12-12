"""Dense, redundant temperature telemetry for twelve equipment racks."""
from operator import itemgetter, sub
from random import Random


RACKS = 12
WIDTH = 6
OUTLETS = RACKS * WIDTH
PROBES = RACKS + OUTLETS

# The first PROBES questions select a reading at each physical position.
RISE = PROBES
STATUS = RISE + OUTLETS
PEAK = STATUS + OUTLETS
EXCEPTIONS = PEAK + RACKS
QUESTIONS = EXCEPTIONS + RACKS

# Illustrative display rules in hundredths of a degree Celsius.
HOT = 4000
HIGH_RISE = 1300


def _compute(q, read, ask):
    if q < RISE:
        primary = read(q)
        return read(PROBES + q) if primary is None else primary
    if q < STATUS:
        i = q - RISE
        outlet = ask(RACKS + i)
        if outlet is None:
            return None
        inlet = ask(i // WIDTH)
        return None if inlet is None else outlet - inlet
    if q < PEAK:
        i = q - STATUS
        outlet = ask(RACKS + i)
        if outlet is None:
            return "missing"
        if outlet >= HOT:
            return "hot"
        rise = ask(RISE + i)
        if rise is None:
            return "no-inlet"
        return "high-rise" if rise >= HIGH_RISE else "ok"
    if q < EXCEPTIONS:
        start = RACKS + (q - PEAK) * WIDTH
        highest = None
        for i in range(start, start + WIDTH):
            value = ask(i)
            if value is not None and (highest is None or value > highest):
                highest = value
        return highest
    start = STATUS + (q - EXCEPTIONS) * WIDTH
    return sum(ask(i) != "ok" for i in range(start, start + WIDTH))


class _Monitor:
    def __init__(self, initial):
        # All input keys already exist. Updating them preserves slot order.
        self.inputs = dict(enumerate(initial))
        self.inlets = itemgetter(*(i // WIDTH for i in range(OUTLETS)))
        self.answers = None

    def _sweep(self):
        values = list(self.inputs.values())
        selected = values[:PROBES]
        complete = True
        if None in selected:
            for i, value in enumerate(selected):
                if value is None:
                    selected[i] = values[PROBES + i]
                    if selected[i] is None:
                        complete = False

        temperatures = selected[RACKS:]
        references = self.inlets(selected)
        starts = range(0, OUTLETS, WIDTH)
        if complete:
            rises = list(map(sub, temperatures, references))
            flags = ["hot" if t >= HOT else "high-rise" if d >= HIGH_RISE else "ok"
                     for t, d in zip(temperatures, rises)]
            peaks = [max(temperatures[i:i + WIDTH]) for i in starts]
        else:
            rises = [None if t is None or ref is None else t - ref
                     for t, ref in zip(temperatures, references)]
            flags = []
            for t, d in zip(temperatures, rises):
                if t is None:
                    flags.append("missing")
                elif t >= HOT:
                    flags.append("hot")
                elif d is None:
                    flags.append("no-inlet")
                else:
                    flags.append("high-rise" if d >= HIGH_RISE else "ok")
            peaks = [max((v for v in temperatures[i:i + WIDTH] if v is not None),
                         default=None) for i in starts]

        counts = [WIDTH - flags[i:i + WIDTH].count("ok") for i in starts]
        selected.extend(rises)
        selected.extend(flags)
        selected.extend(peaks)
        selected.extend(counts)
        return selected

    def apply(self, edits, requests):
        if edits:
            self.inputs.update(edits)
            self.answers = None
        if not requests:
            return ()
        if self.answers is None:
            self.answers = self._sweep()
        if len(requests) == 1:
            return (self.answers[requests[0]],)
        return itemgetter(*requests)(self.answers)


def special(initial, count, compute):
    """Use the fixed rack schema. The callback and future pages are unnecessary."""
    return _Monitor(initial)


def _page(tick):
    if tick in (39, 87):
        return ()  # Sampling continues even if no display polls.
    # Summary counts and peaks, the outlet heat map, then three detail panels.
    page = list(range(EXCEPTIONS, QUESTIONS))
    page.extend(range(PEAK, EXCEPTIONS))
    page.extend(range(STATUS, PEAK))
    for column in (0, 4, 8):
        rack = (tick // 5 + column) % RACKS
        page.extend((rack, PEAK + rack, EXCEPTIONS + rack))
        for i in range(rack * WIDTH, (rack + 1) * WIDTH):
            page.extend((RACKS + i, RISE + i))
    return tuple(page)


def cases(seed: int):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    baseline = [1950 + draw(500) for _ in range(RACKS)]
    gradient = [850 + draw(550) for _ in range(OUTLETS)]
    phase = [draw(36) for _ in range(RACKS)]
    bias = [draw(17) - 8 for _ in range(PROBES)]

    def scan(tick):
        cooling = 4 * (15 - abs(tick % 60 - 30))
        actual = [x + cooling for x in baseline]
        for rack in range(RACKS):
            load = 14 * (18 - abs((tick + phase[rack]) % 36 - 18))
            if rack == 3:
                load += 65 * max(0, 20 - abs(tick - 60))
            first = rack * WIDTH
            for i in range(first, first + WIDTH):
                actual.append(actual[rack] + gradient[i] + load)
        primary = [v + draw(17) - 8 for v in actual]
        spare = [v + b + draw(17) - 8 for v, b in zip(actual, bias)]

        # Intermittent probes, an absent reference during a load surge,
        # and a short interruption of every reading from one rack.
        if 12 <= tick < 29:
            primary[2] = None
            if 18 <= tick < 22:
                spare[2] = None
        if 33 <= tick < 46:
            outlet = RACKS + 5 * WIDTH + 1
            primary[outlet] = None
            if 38 <= tick < 42:
                spare[outlet] = None
        if 59 <= tick < 62:
            primary[3] = spare[3] = None
        if 72 <= tick < 76:
            primary[8] = spare[8] = None
            for i in range(RACKS + 8 * WIDTH, RACKS + 9 * WIDTH):
                primary[i] = spare[i] = None
        return tuple(primary + spare)

    initial = scan(-1)
    frames = [(dict(enumerate(scan(t))), _page(t)) for t in range(120)]
    return {"rack-temperatures": (initial, QUESTIONS, _compute, frames)}
