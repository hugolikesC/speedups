"""Plan paper packs for the volumes of coordinated book print runs."""

from random import Random


def label():
    return "Paper packs for book collections"


def score(item, read):
    series, pages = divmod(item, 10000)
    copies = read(f"run_{series}")
    if copies == 0:
        return 0
    if copies < read("offset_at"):
        layout = read("digital_pages")
        setup = read("digital_setup")
        extra = read("digital_bp")
    else:
        layout = read("offset_pages")
        setup = read("offset_setup")
        extra = read("offset_bp")
    forms = (pages + layout - 1) // layout
    reserve = (copies * extra + 9999) // 10000
    return forms * (copies + reserve + setup)


def post(value):
    return (value + 499) // 500


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def stream(drafts):
        fields = {"offset_at": 1000, "digital_pages": 8, "digital_setup": 3,
                  "digital_bp": 75, "offset_pages": 16, "offset_setup": 55,
                  "offset_bp": 180}
        books = []
        for series in range(1, 11):
            if drafts:
                copies = 850 + pick(301)
            elif series == 10:
                copies = 0  # Approval pending.
            else:
                copies = (450 if series % 2 else 1250) + pick(500)
            fields[f"run_{series}"] = copies
            for _ in range(12 + pick(6)):
                books.append(10000 * series + 4 * (14 + pick(67)))

        initial = tuple(fields.items())
        frames = []
        for t in range(32):
            if drafts:
                # Alternative type sizes change pagination. Each bid also
                # revises the press crossover and one series quantity.
                scale = 90 + pick(31)
                items = []
                for code in books:
                    series, pages = divmod(code, 10000)
                    pages = 2 * ((pages * scale + 199) // 200 + pick(3))
                    items.append(series * 10000 + pages)
                changes = (("offset_at", 850 + 25 * pick(13)),
                           ("offset_setup", 35 + pick(46)),
                           (f"run_{1 + pick(10)}", 850 + pick(301)))
            else:
                if t in (12, 24):
                    books[pick(len(books))] += 4
                items = books
                if t == 0:
                    changes = ()
                elif t == 9:
                    changes = (("run_10", 950 + pick(151)),)
                elif t % 4 == 0:
                    key = ("digital_setup", "offset_setup",
                           "digital_bp", "offset_bp")[t // 4 % 4]
                    changes = ((key, fields[key] + (1 if pick(2) else -1)),)
                else:
                    key = f"run_{1 + pick(9 if t < 9 else 10)}"
                    changes = ((key, fields[key] + pick(11) - 5),)
            fields.update(changes)
            frames.append((changes, tuple(items)))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}


def _profile(fields, run_key):
    """Pages per form and sheets per form for a whole series."""
    count = fields[run_key]
    if count == 0:
        return 1, 0
    if count >= fields["offset_at"]:
        size, setup, bp = fields["offset_pages"], fields["offset_setup"], fields["offset_bp"]
    else:
        size, setup, bp = fields["digital_pages"], fields["digital_setup"], fields["digital_bp"]
    return size, setup + (count * (10000 + bp) + 9999) // 10000


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    keys = {int(k[4:]): k for k in fields if k.startswith("run_")}
    previous = None
    output = []
    for changes, items in frames:
        fields.update(changes)
        if items != previous:
            # A fresh layout may be used only once. Share press calculations
            # but defer the position index until the layout actually repeats.
            bounds = {}
            for series, key in keys.items():
                size, sheets = _profile(fields, key)
                bounds[series] = size, sheets, sheets
            packs = []
            for code in items:
                series, pages = divmod(code, 10000)
                size, sheets, _ = bounds[series]
                forms = (pages + size - 1) // size
                packs.append((forms * sheets + 499) // 500)
            reply = tuple(packs)
            groups = None
            previous = items
        elif changes:
            if groups is None:
                groups = {}
                for i, code in enumerate(items):
                    series, pages = divmod(code, 10000)
                    groups.setdefault(series, []).append((i, pages))

            # A batch of order edits concerns only the named series. A
            # shared press edit may affect any series, including reroutes.
            affected = []
            for key, _ in changes:
                if not key.startswith("run_"):
                    affected = groups
                    break
                series = int(key[4:])
                if series in groups:
                    affected.append(series)
            edited = None
            for series in affected:
                size, sheets = _profile(fields, keys[series])
                old_size, low, high = bounds[series]
                if old_size == size and low <= sheets <= high:
                    continue
                # Intersect the exact ranges of sheets per form that leave
                # the rounded order unchanged, keeping duplicate positions.
                low, high = 0, sheets + 499
                for i, pages in groups[series]:
                    forms = (pages + size - 1) // size
                    count = (forms * sheets + 499) // 500
                    if count != reply[i]:
                        if edited is None:
                            edited = list(reply)
                        edited[i] = count
                    lower = (500 * count - 500) // forms + 1
                    upper = (500 * count) // forms
                    if lower > low:
                        low = lower
                    if upper < high:
                        high = upper
                bounds[series] = size, low, high
            if edited is not None:
                reply = tuple(edited)
        output.append(reply)
    return tuple(output)
