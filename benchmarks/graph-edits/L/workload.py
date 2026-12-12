"""Interactive opening-hours validation and shelf label print previews."""

from random import Random


def _builder(size):
    nodes = []

    def add(fn, *parents):
        nodes.append((fn, parents))
        return size + len(nodes) - 1

    return nodes, add


# A clock field is empty (None), malformed (-1), or minutes from midnight.
def _clock(text):
    if not text:
        return None
    if len(text) != 5 or text[2] != ":" or not text.isascii():
        return -1
    if not text[:2].isdigit() or not text[3:].isdigit():
        return -1
    hour, minute = int(text[:2]), int(text[3:])
    return hour * 60 + minute if hour < 24 and minute < 60 else -1


def _span(start, end):
    if start is not None and end is not None and 0 <= start < end:
        return end - start
    return None


def _break_length(start, end, left, right):
    if left is None and right is None:
        return 0
    if None not in (start, end, left, right) and 0 <= start < left < right < end:
        return right - left
    return None


def _issue(opened, span, pause):
    if opened:
        if span is None:
            return "hours"
        if pause is None:
            return "break"
    return None


def _worked(opened, issue, span, pause):
    if not opened:
        return 0
    return span - pause if issue is None else None


def _week(*days):
    return None if None in days else sum(days)


def _shortfall(total, required):
    return None if total is None else max(0, required - total)


def _can_save(*gaps):
    return int(all(gap == 0 for gap in gaps))


def _time(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _hours(rng):
    starts = [rng.choice((480, 510, 540)) for _ in range(8)]
    initial = [2400] * 8  # Weekly minimum minutes for each desk.
    for start in starts:
        initial.extend([1, _time(start), _time(start + 510), "12:30", "13:00"] * 5)
        initial.extend([0, "", "", "", ""] * 2)

    nodes, add = _builder(len(initial))
    daily, weekly, gaps = [], [], []
    for desk in range(8):
        minutes = []
        for day in range(7):
            row = 8 + 5 * (7 * desk + day)
            start, end, left, right = (add(_clock, row + i) for i in range(1, 5))
            span = add(_span, start, end)
            pause = add(_break_length, start, end, left, right)
            issue = add(_issue, row, span, pause)
            net = add(_worked, row, issue, span, pause)
            daily.extend((issue, net))
            minutes.append(net)
        total = add(_week, *minutes)
        gap = add(_shortfall, total, desk)
        gaps.append(gap)
        weekly.extend((total, gap))
    targets = daily + weekly + [add(_can_save, *gaps)]

    frames = [{}]
    for desk in rng.sample(range(8), 8):
        first = 8 + 35 * desk
        row = first + 5 * rng.randrange(5)
        start = starts[desk] + rng.choice((15, 30, 45))
        weekend = first + 5 * rng.choice((5, 6))
        frames.extend([
            # Replace a weekday start in the editor, then move closing time.
            {row + 1: ""}, {row + 1: _time(start)[:3]},
            {row + 1: _time(start)}, {row + 2: _time(start + 510)},
            # Remove lunch, then resolve a reversed interval while re-entering it.
            {row + 3: ""}, {row + 4: ""}, {row + 3: "12:45"},
            {row + 4: "12:30"}, {row + 4: "13:15"},
            # Preview weekend service, then turn it off without erasing fields.
            {weekend: 1}, {weekend + 1: "10:00"}, {weekend + 2: "13:00"},
            {weekend: 0},
        ])
    return tuple(initial), tuple(nodes), tuple(targets), frames


# Six departments, each with a sheet of eight printable labels.
_STOCK = (
    ("Apples", "Pears", "Mangoes", "Bananas", "Apricots", "Peaches", "Limes", "Plums"),
    ("Fennel", "Carrots", "Broccoli", "Radishes", "Spinach", "Peppers", "Onions", "Kale"),
    ("Oat bread", "Rye loaf", "Scones", "Crumpets", "Brioche", "Baguette", "Pita", "Rusk"),
    ("Oats", "Quinoa", "Couscous", "Red lentils", "Brown rice", "Millet", "Barley", "Spelt"),
    ("Yogurt", "Cheddar", "Feta", "Butter", "Ricotta", "Crème fraîche", "Brie", "Curd"),
    ("Cacao", "Coffee beans", "Sencha", "Café molido", "Oolong", "Matcha", "Mint tea", "Chai"),
)
_PROFILES = (("$", "."), ("€", ","), ("£", "."), ("kr ", ","))


def _clean(text):
    return " ".join(text.split())


def _price_issue(regular, offer):
    if regular <= 0 or (offer is not None and not 0 < offer < regular):
        return "price"
    return None


def _amount(regular, offer):
    return regular if offer is None else offer


def _money(cents, prefix, separator):
    return f"{prefix}{cents // 100}{separator}{cents % 100:02d}"


def _price_line(offer, caption, money):
    return money if offer is None else caption + " " + money


def _title_issue(title, width):
    return None if 0 < len(title) <= width else "title"


def _line_issue(offer, caption, line, width):
    if offer is not None and not caption:
        return "caption"
    return "overflow" if len(line) > width else None


def _first(title, price, line):
    return title or price or line


def _packet(issue, top, bottom):
    return top + b"\n" + bottom if issue is None else None


def _blocked(issue):
    return int(issue is not None)


def _size(packet):
    return 0 if packet is None else len(packet)


def _sum(*numbers):
    return sum(numbers)


def _imports(rng):
    frames = []
    for shop in range(12):
        prefix, separator = _PROFILES[shop % len(_PROFILES)]
        batch = [prefix, separator, 26]
        repairs, short, end_sale = {}, {}, {}
        for department in _STOCK:
            for name in department:
                row = len(batch)
                title = f"{name}  · {rng.choice((125, 200, 250, 500))} g"
                regular = rng.randrange(195, 1700, 5)
                offer = None
                caption = rng.choice(("Member price", "Weekly  offer", "Sale", ""))
                if rng.randrange(3):
                    offer = regular - rng.choice((0, 25, 50, 75))
                    if offer == regular:
                        repairs[row + 2] = regular - 25
                    if not caption:
                        repairs[row + 3] = "Weekly offer"
                    end_sale[row + 2] = None
                batch.extend((title, regular, offer, caption))
                short[row] = name
                short[row + 3] = "Sale"
        if shop == 0:
            initial = tuple(batch)
            frames.append({})
        else:
            frames.append(dict(enumerate(batch)))
        frames.extend((repairs, {2: 15}, short, end_sale))
    return initial, frames


def _labels(rng):
    initial, frames = _imports(rng)
    nodes, add = _builder(len(initial))
    previews, sheets, counts, sizes = [], [], [], []
    row = 3
    for department in _STOCK:
        errors, lengths = [], []
        for _ in department:
            title, regular, offer, caption = range(row, row + 4)
            row += 4
            top = add(str.encode, add(_clean, title))
            badge = add(_clean, caption)
            price = add(_amount, regular, offer)
            money = add(_money, price, 0, 1)
            bottom = add(str.encode, add(_price_line, offer, badge, money))
            issue = add(_first, add(_title_issue, top, 2),
                        add(_price_issue, regular, offer),
                        add(_line_issue, offer, badge, bottom, 2))
            packet = add(_packet, issue, top, bottom)
            previews.extend((issue, packet))
            errors.append(add(_blocked, issue))
            lengths.append(add(_size, packet))
        counts.append(add(_sum, *errors))
        sizes.append(add(_sum, *lengths))
        sheets.extend((counts[-1], sizes[-1]))
    targets = previews + sheets + [add(_sum, *counts), add(_sum, *sizes)]
    return initial, tuple(nodes), tuple(targets), frames


def cases(seed: int) -> dict[str, tuple]:
    return {
        "service-desk-hours": _hours(Random(f"hours/{seed}")),
        "shelf-label-preflight": _labels(Random(f"labels/{seed}")),
    }
