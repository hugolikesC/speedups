"""Select eight contact sheet positions for the current photo catalogue filters."""

from random import Random


TAGS = (
    "coast", "ridge", "lake", "forest", "desert", "river", "meadow", "cityscape",
    "clear", "cloud", "fog", "rain", "dawn", "noon", "sunset", "night",
    "wide", "detail", "vertical", "monochrome",
)
TAG_MASK = (1 << 20) - 1


def label():
    return "Photo catalogue tag filters and shortlist"


def k():
    return 8


def score(item, read):
    quality = (item >> 20) & 127
    if quality < 20 * (read("min_stars") - 1):
        return -1
    tags = item & TAG_MASK
    bonus = 0
    while tags:
        bit = tags & -tags
        mode = read(TAGS[bit.bit_length() - 1])
        if mode < 0:
            return -1
        if mode > 0:
            bonus = 100
        tags ^= bit
    return quality + bonus


def post(value):
    # Rejected, then five ordinary grades, then five featured grades.
    return 1 + value // 20


def _grades(items):
    groups = ([], [], [], [], [])
    for position, item in enumerate(items):
        groups[((item >> 20) & 127) // 20].append(position)
    return groups


def _pick(items, groups, lowest, blocked, featured, count):
    winners, reserve = [], []
    for grade in range(4, lowest - 1, -1):
        for pos in groups[grade]:
            photo = items[pos]
            if photo & blocked:
                continue
            if not featured or photo & featured:
                winners.append(pos)
                if len(winners) == count:
                    return tuple(winners)
            elif len(reserve) < count:
                reserve.append(pos)

    winners.extend(reserve[:count - len(winners)])
    # If seats remain, every eligible position was included. All remaining
    # positions tie at zero, so the first count positions suffice to fill.
    if len(winners) < count:
        for pos in range(count):
            if pos not in winners:
                winners.append(pos)
                if len(winners) == count:
                    break
    return tuple(winners)


def special(payload):
    initial, frames = payload
    bits = {name: 1 << i for i, name in enumerate(TAGS)}
    lowest = blocked = featured = 0
    previous = None
    answers = []
    count = k()
    for changes, items in frames:
        for name, value in initial + changes:
            if name == "min_stars":
                lowest = value - 1
            else:
                bit = bits[name]
                blocked &= ~bit
                featured &= ~bit
                if value < 0:
                    blocked |= bit
                elif value > 0:
                    featured |= bit
        initial = ()
        if items != previous:
            groups = _grades(items)
            previous = items
        answers.append(_pick(items, groups, lowest, blocked, featured, count))
    return tuple(answers)


def _photo(rng, serial):
    # Scene, weather, light, composition and optional monochrome treatment.
    tags = 0
    if rng.randrange(16):
        tags = 1 << rng.randrange(8)
        for first, stop in ((8, 12), (12, 16), (16, 19)):
            if rng.randrange(4):
                tags |= 1 << rng.randrange(first, stop)
        if rng.randrange(6) == 0:
            tags |= 1 << 19
    quality = rng.randrange(40, 100) if rng.randrange(5) else rng.randrange(100)
    return (serial << 27) | (quality << 20) | tags


def _settings(minimum, modes):
    return (("min_stars", minimum),) + tuple(zip(TAGS, modes))


def _ordinary(rng):
    # A contact sheet can contain another placement of a pinned image.
    sheet = [_photo(rng, i) for i in range(176)]
    sheet.extend(rng.sample(sheet, 8))
    serial = 176
    focus = rng.randrange(8)
    mute = rng.randrange(8, 12)
    modes = [0] * len(TAGS)
    modes[focus], modes[mute] = 1, -1
    initial = _settings(2, modes)
    frames = []
    for step in range(28):
        changes = ()
        if step in (4, 12, 20):
            del sheet[:12]
            sheet.extend(_photo(rng, i) for i in range(serial, serial + 12))
            serial += 12
        elif step in (8, 18):
            at = rng.randrange(len(sheet) + 1)
            sheet[at:at] = [_photo(rng, i) for i in range(serial, serial + 6)]
            serial += 6
        elif step in (15, 25):
            at = rng.randrange(8, len(sheet) - 7)
            selection = sheet[at:at + 8]
            del sheet[at:at + 8]
            sheet[:0] = selection
        elif step in (9, 23):
            changes = (("min_stars", 4 if step == 9 else 2),)
        elif step:
            action = rng.randrange(5)
            if action < 3:
                new = (focus + rng.randrange(1, 8)) % 8
                changes = ((TAGS[focus], 0), (TAGS[new], 1))
                focus = new
            elif action == 3:
                new = 8 + (mute - 8 + rng.randrange(1, 4)) % 4
                changes = ((TAGS[mute], 0), (TAGS[new], -1))
                mute = new
            else:
                j = rng.randrange(12, len(TAGS))
                modes[j] = 0 if modes[j] else rng.choice((-1, 1))
                changes = ((TAGS[j], modes[j]),)
        frames.append((changes, tuple(sheet)))
    return initial, tuple(frames)


def _adverse(rng):
    # Paging through mixed albums while switching filter presets.
    library = tuple(_photo(rng, i) for i in range(960))
    initial = _settings(2, (0,) * len(TAGS))
    current = dict(initial)
    frames = []
    for _ in range(24):
        sheet = rng.sample(library, rng.randrange(168, 257))
        sheet.extend(rng.sample(sheet, 8))
        rng.shuffle(sheet)
        modes = [0] * len(TAGS)
        muted = rng.randrange(3, 8)
        chosen = rng.sample(range(len(TAGS)), muted + rng.randrange(1, 5))
        for j, tag in enumerate(chosen):
            modes[tag] = -1 if j < muted else 1
        preset = _settings(rng.randrange(2, 6), modes)
        changes = tuple((name, value) for name, value in preset if value != current[name])
        current.update(changes)
        frames.append((changes, tuple(sheet)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}
