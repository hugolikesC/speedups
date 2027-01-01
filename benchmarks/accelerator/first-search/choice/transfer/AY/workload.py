"""Search a fictional coast's ferry logs for particles and voyage phrases.

Each page describes one route. In the dockside dialect a log entry gives
the watch, vessel, action, origin, destination and weather in that order.
The short words e, na, i, de, tu and se mark those fields. A reader looks
up individual markers, short watch and weather words, and longer passages.
Some passages use the upriver destination marker vu in place of tu. That
spelling is absent from the dockside records.
"""

from random import Random


PORTS = (
    "kavo", "ilren", "thala", "benu", "vaska", "jorel", "ulmo", "naret",
    "zilo", "rahin", "meska", "sovan", "lomir", "darta", "irvo", "yela",
    "pelen", "aruk", "keris", "nelka", "harun", "orla", "vilen", "tovan",
)
WATCHES = ("ai", "os", "li", "ri", "tan", "sul", "vor", "lun")
VESSELS = ("nalo", "mirit", "sela", "borin", "kivra", "folen", "haru", "pava")
ACTIONS = ("vasi", "tolen", "kirin", "daro", "selun", "havo", "kural", "linti")
WEATHER = ("mu", "ol", "za", "ve", "ril", "kor", "nim", "hal")
MARKERS = ("e", "na", "i", "de", "tu", "se")


def generate(seed, count, length, terms):
    rng = Random(seed)
    routes = [(a, b) for a in PORTS for b in PORTS if a != b]
    events = [(watch, ship, verb, sky)
              for watch in WATCHES for ship in VESSELS
              for verb in ACTIONS for sky in WEATHER]
    files = []
    passages = []
    for origin, destination in rng.sample(routes, count):
        page = bytearray()
        entries = []
        # Each line exceeds 32 bytes. Keep only complete observations.
        for watch, ship, verb, sky in rng.sample(events, length // 32 + 1):
            phrase = (f"e {watch} na {ship} i {verb} de {origin} "
                      f"tu {destination} se {sky}").encode("ascii")
            if len(page) + len(phrase) + 2 > length:
                break
            page.extend(phrase)
            page.extend(b".\n")
            entries.append(phrase)
        files.append(bytes(page).ljust(length))
        # Sample across routes without retaining the entire collection twice.
        passages.extend(rng.sample(entries, min(len(entries), terms // count + 1)))

    short = min(terms // 4, len(MARKERS) + len(WATCHES) + len(WEATHER))
    words = [s.encode("ascii") for s in rng.sample(MARKERS, min(short, len(MARKERS)))]
    words.extend(s.encode("ascii") for s in rng.sample(WATCHES + WEATHER, short - len(words)))
    for i, phrase in enumerate(rng.sample(passages, terms - short)):
        if i % 4 == 3:
            phrase = phrase.split(b" de ", 1)[1]
        if i % 3 == 1:
            phrase = phrase.replace(b" tu ", b" vu ")
        words.append(phrase)
    rng.shuffle(words)
    return tuple(files), tuple(words)
