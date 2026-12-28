"""Localized guide cards with market availability and partial translations."""
from random import Random

GUIDES = 640
# en, en-GB, en-NZ, fr, fr-CA, es, es-419, es-MX
PARENT = (-1, 0, 1, 0, 3, 0, 5, 6)


def compute(q, read, ask):
    guide, slot = divmod(q, 24)
    start = guide * 17
    if slot < 16:
        text = read(start + slot)
        lang = slot % 8
        if text is None and lang:
            return ask(q - lang + PARENT[lang])
        return text
    lang = slot - 16
    if not read(start + 16) & (1 << lang):
        return None
    title = ask(q - 16)
    if not title:
        return None
    summary = ask(q - 8)
    return title + "\n" + summary if summary else title


def _resolve(data, start, lang):
    while lang and data[start + lang] is None:
        lang = PARENT[lang]
    return data[start + lang]


class _Guides:
    def __init__(self, initial):
        self.data = list(initial)
        self.cache = [...] * (GUIDES * 24)
        self.blank = (...,) * 24

    def apply(self, edits, requests):
        data, cache = self.data, self.cache
        for i, value in edits.items():
            if data[i] != value:
                data[i] = value
                first = (i // 17) * 24
                cache[first:first + 24] = self.blank
        result = []
        for q in requests:
            answer = cache[q]
            if answer is ...:
                guide, slot = divmod(q, 24)
                start = guide * 17
                lang = slot % 8
                if slot < 16:
                    answer = _resolve(data, start + slot - lang, lang)
                else:
                    answer = None
                    if data[start + 16] & (1 << lang):
                        title = _resolve(data, start, lang)
                        if title:
                            summary = _resolve(data, start + 8, lang)
                            answer = f"{title}\n{summary}" if summary else title
                cache[q] = answer
            result.append(answer)
        return tuple(result)


def special(initial, count, compute):
    return _Guides(initial)


def cases(seed: int):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def field(guide, slot, revised=False):
        lang = slot % 8
        coverage = (100, 45, 22, 76, 32, 81, 37, 22)[lang]
        if lang and pick(100) >= coverage + 18 * revised:
            return None
        if pick(100) < (2 if slot < 8 else 9):
            return ""
        group = 0 if lang < 3 else 1 if lang < 5 else 2
        if slot < 8:
            place = ("Coastal walk", "Balade côtière", "Paseo costero")[group]
            trip = ("Route", "Itinéraire", "Ruta")[group]
            return f"{trip if revised else place} {guide + 1}"
        km = 2 + (guide * 13) % 29
        minutes = 10 + pick(21)
        return (f"{km} km along the water. Buses every {minutes} minutes.",
                f"{km} km au bord de l’eau. Bus toutes les {minutes} minutes.",
                f"{km} km por la costa. Hay autobuses cada {minutes} minutos.")[group]

    values = []
    for guide in range(GUIDES):
        values.extend(field(guide, j) for j in range(16))
        values.append(255 if pick(4) else pick(256))

    # Editors compare a market with its parent while a queue of updates arrives.
    offset = pick(GUIDES // 32)
    frames = []
    for t in range(112):
        first = ((offset + t // 5) % (GUIDES // 32)) * 32
        market = 1 + pick(7)
        edits = {}
        for _ in range(2 + pick(7)):
            guide = first + pick(32) if pick(3) else pick(GUIDES)
            if pick(5):
                slot = (market if pick(2) else pick(8)) + 8 * pick(2)
                edits[guide * 17 + slot] = field(guide, slot, True)
            else:
                edits[guide * 17 + 16] = pick(256)
        if t % 19 == 9:
            # A regional licensing change affects a whole section.
            for guide in range(first, first + 32):
                edits[guide * 17 + 16] = 255 ^ (1 << market)
        page = [24 * g + 16 + m for g in range(first, first + 32)
                for m in (market, PARENT[market])]
        for _ in range(3):
            base = 24 * (first + pick(32)) + market
            page.extend((base + 8, base, base + 16))
        frames.append((edits, () if t % 23 == 8 else tuple(page)))
    return {"guide-localization": (tuple(values), GUIDES * 24, compute, frames)}
