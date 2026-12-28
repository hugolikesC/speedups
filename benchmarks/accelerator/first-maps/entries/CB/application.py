"""Count distinct departure minutes for two routes sharing a stop."""

from operator import itemgetter as _itemgetter


def label():
    return "Shared stop timetable departure counts"


def unique(seed, n):
    def band(profile, option, opening):
        # Each profile specifies a service window and a starting headway.
        clock, base = divmod(profile, 8)
        closing, phase = divmod(clock, 128)
        shift, rate = divmod(option, 8)
        first = opening + phase + shift
        last = 1200 + 10 * closing
        gap = (5, 6, 8, 10, 12, 15, 20, 30)[(base + rate) % 8]
        return (f"{first // 60:02}:{first % 60:02}-"
                f"{last // 60:02}:{last % 60:02}/{gap:02}")

    left, right = divmod(seed - 1, 32768)
    left = (left + right) % 32768
    pairs = []
    for i in range(n):
        # Sweep 128 first-line plans against 64 second-line alternatives.
        sweep, a = divmod(i, 128)
        b = (3 * a + sweep) % 64
        pairs.append(band(left, a, 300) + " " + band(right, b, 330))
    return tuple(pairs)


def convert(item):
    departures = set()
    for band in item.split():
        first = 60 * int(band[:2]) + int(band[3:5])
        last = 60 * int(band[6:8]) + int(band[9:11])
        departures.update(range(first, last + 1, int(band[12:])))
    return len(departures)


def fast(items):
    def encode(band):
        first = 60 * int(band[:2]) + int(band[3:5])
        last = 60 * int(band[6:8]) + int(band[9:11])
        gap = int(band[12:])
        count = (last - first) // gap + 1
        # The quotient has one bit every gap minutes, starting at bit zero.
        pattern = ((1 << (gap * count)) - 1) // ((1 << gap) - 1)
        return pattern << first

    masks = {}
    answers = dict.fromkeys(items)
    for item in answers:
        left, right = item.split()
        a = masks.get(left)
        if a is None:
            a = masks[left] = encode(left)
        b = masks.get(right)
        if b is None:
            b = masks[right] = encode(right)
        answers[item] = (a | b).bit_count()
    if len(answers) == len(items):
        return tuple(answers.values())
    if len(answers) == 1:
        return (answers[items[0]],) * len(items)
    return _itemgetter(*items)(answers)
