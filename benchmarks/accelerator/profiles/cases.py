"""Three ordinary, deterministic tasks with independent reference calculations."""
from itertools import repeat
from random import Random
from typing import NamedTuple


class Case(NamedTuple):
    name: str
    train: tuple
    held: tuple
    group: object = None

    @property
    def revision(self):
        return "profiles-v1-" + self.name


def size_group(raw):
    return "packet" if len(raw) < 1024 else "block"


CASES = (
    Case("headers", (24, 64), (40, 96)),
    Case("sensor", (24, 6144, 64, 8192), (32, 96, 7168, 16384), size_group),
    Case("pricing", ("repeat", "repeat"), ("repeat", "repeat", "turnover", "turnover")),
)
FIELDS = tuple(f"zone{i}" for i in range(8))


def make(case, train):
    """Independent draws per stream, including two repeat and two turnover pricing jobs."""
    result = []
    for index, mode in enumerate(case.train if train else case.held):
        rand = Random(f"fixed-17/{case.name}/{train}/{index}").random
        if case.name == "headers":
            result.append(bytes(65+int(rand()*26) for _ in range(mode)))
        elif case.name == "sensor":
            result.append(bytes(int(rand()*256) for _ in range(mode)))
        else:
            initial = tuple((name, 25*i) for i, name in enumerate(FIELDS))
            frames = []
            for i in range(8):
                changes = () if i % 2 == 0 else ((FIELDS[i], 75+i),)
                keys = tuple(int(rand()*24) for _ in range(256)) if mode == "repeat" else tuple(
                    i*65536+int(rand()*65536) for _ in range(256))
                frames.append((changes, keys))
            result.append((initial, tuple(frames)))
    return tuple(result)


def lower(x):
    return x+32 if 65 <= x <= 90 else x


def offset(x):
    return max(0, x-14)


def response(x):
    return None if x == 241 else (255*x*x+28800)//57600


def sensor(raw):
    return bytes(v for v in map(response, map(offset, raw)) if v is not None)


def price(x, read):
    return ((190+(37*x) % 5300)*(10000+read(FIELDS[x % 8]))+5000)//10000


def taxed(cents):
    return (106*cents+50)//100


def pricing(data):
    initial, frames = data
    state = dict(initial)
    reader = repeat(state.__getitem__)
    result = []
    for changes, keys in frames:
        state.update(changes)
        result.append(tuple(map(taxed, map(price, keys, reader))))
    return tuple(result)


def functions(case, factory):
    if case.name == "headers":
        return bytes.lower, lambda raw: factory().map(lower).bytes().apply(raw)
    if case.name == "sensor":
        return sensor, lambda raw: factory().map(offset).then(response).bytes().apply(raw)

    def integer_program(data):
        initial, frames = data
        op = factory().integers(price, taxed, initial=dict(initial))
        return tuple(op.apply(keys, dict(changes)) for changes, keys in frames)
    return pricing, integer_program


def expected(case, data):
    if case.name == "headers":
        return bytes(c | 32 for c in data)
    if case.name == "sensor":
        return bytes((max(0, v-14)**2*255+28800)//57600 for v in data if v != 255)
    initial, frames = data
    rates, output = dict(initial), []
    for changes, keys in frames:
        rates.update(changes)
        row = []
        for x in keys:
            base = 190+x*37 % 5300
            adjusted = base + (base*rates[FIELDS[x & 7]]+5000)//10000
            row.append(adjusted+(6*adjusted+50)//100)
        output.append(tuple(row))
    return tuple(output)
