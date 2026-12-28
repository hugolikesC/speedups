"""Five complete application tasks with independent handwritten controls."""
from heapq import nlargest
from json import JSONEncoder, dumps
from random import Random
from typing import NamedTuple
from unicodedata import normalize

TRAIN = (8714319, 62095817)
HELD = (32573461, 97745083)
LOADS = ("local", "churn")
FRAMES = 8
ZONES = tuple(f"zone{i}" for i in range(8))
DAYS = tuple(f"days{i}" for i in range(8))
DEMAND = tuple(2+i*83 % 59 for i in range(512))
STOCK = tuple(i*113 % 311 for i in range(512))
WORDS = ("Café", "NORTH", "Oak", "Süd", "Cafe\u0301", "South", "West", "Central")
LEVEL = ("notice", "warning", "error", "critical")
EVENT = ("connect", "read", "write", "retry", "timeout", "reset", "drain", "pause",
         "resume", "sync", "change", "update", "queue", "stop", "slow", "disconnect")
NAMES = tuple(f"rank{i+1}" for i in range(8))
ENCODE = JSONEncoder(ensure_ascii=False, allow_nan=False, check_circular=False,
                     separators=(",", ":")).encode


def labels(job):
    return tuple(tuple(" ".join(normalize("NFKC", s).casefold().split()) for s in row)
                 for row in job)


def shipping(job):
    rates, result = dict(SHIPPING), []
    for items, changes in job:
        if changes:
            rates.update(changes)
        base = tuple(rates[z] for z in ZONES)
        result.append(tuple(((base[x % 8] + 95*(x//4000 + 1))*11+5)//10 for x in items))
    return tuple(result)


def restock(job):
    stock, demand, days, result = STOCK, DEMAND, dict(REPLENISH), []
    for items, changes in job:
        if changes:
            days.update(changes)
        span = tuple(days[key] for key in DAYS)
        scores = tuple(max(0, (demand[x]*span[x % 8]-stock[x]+11)//12) for x in items)
        result.append(tuple(nlargest(10, range(len(items)), key=scores.__getitem__)))
    return tuple(result)


def events(job):
    names = tuple(level+"/"+event for level in LEVEL for event in EVENT)
    return tuple(tuple(map(names.__getitem__, row)) for row in job)


def dashboard(job):
    scale = tuple(min(200, load*weight) for load in range(16) for weight in range(1, 17))
    rows = []
    for items in job:
        values = tuple(map(scale.__getitem__, items))
        order = nlargest(8, range(len(items)), key=values.__getitem__)
        rows.append(ENCODE(dict(zip(NAMES, order))).encode("utf-8"))
    return tuple(rows)


SHIPPING = tuple((name, 199+40*i) for i, name in enumerate(ZONES))
REPLENISH = tuple((name, 4+i % 5) for i, name in enumerate(DAYS))


class Task(NamedTuple):
    hand: object
    width: int
    score: object
    post: object
    initial: tuple = ()
    k: int = 0
    emit: bool = False
    integers: bool = False
    size: int | None = None

    @property
    def name(self):
        return self.hand.__name__

    @property
    def methods(self):
        return (("reference", "configured") + (("integers",) if self.integers else ())
                + (("table",) if self.size else ()))

    def bind(self, engine):
        p = engine.watch(self.score, dict(self.initial)) if self.initial else engine.map(self.score)
        p = p.then(self.post)
        if self.k:
            p = p.top(self.k)
        if self.emit:
            p = p.emit(NAMES, style="object")
        return p.streams(integers=self.integers, size=self.size)


TASKS = (
    Task(labels, 128, lambda s: normalize("NFKC", s).casefold(), lambda s: " ".join(s.split())),
    Task(shipping, 192, lambda x, read: read(ZONES[x & 7])+95*((x >> 3)//500+1),
         lambda c: c+(c+5)//10, SHIPPING, integers=True),
    Task(restock, 192, lambda x, read: DEMAND[x]*read(DAYS[x & 7])-STOCK[x],
         lambda x: (max(x, 0)+11)//12, REPLENISH, k=10, integers=True, size=512),
    Task(events, 512, lambda x: divmod(x, 16), lambda pair: LEVEL[pair[0]]+"/"+EVENT[pair[1]],
         size=64),
    Task(dashboard, 128, lambda x: (x >> 4)*(1+(x & 15)), lambda score: min(score, 200),
         k=8, emit=True, integers=True, size=256),
)


def group(job):
    """One feature for all five tasks. Inspect at most five aligned positions."""
    a, b = job[0], job[-1]
    if len(a) == 2:  # Only watched frames have two elements in this contract.
        a, b = a[0], b[0]
    n = len(a)
    return len(b) == n and sum(a[i] == b[i] for i in (0, n//4, n//2, 3*n//4, n-1)) >= 3


def generate(task, seed, load):
    rng = Random(f"complete-jobs/{task.name}/{seed}/{load}").random
    local = load == "local"
    frames, width = [], task.width
    pool = list(range(512))
    keys = [0]*width
    limit = task.size or (400000 if task.hand is shipping else 900000)
    frequent = [int((i+rng())*limit/24) for i in range(24)] if local and not task.size else None
    for step in range(FRAMES):
        if task.hand is restock:
            if not step or not local:
                for i in range(width):
                    j = i + int(rng()*(512-i))
                    pool[i], pool[j] = pool[j], pool[i]
            else:
                for _ in range(7):
                    i, j = int(rng()*width), width+int(rng()*(512-width))
                    pool[i], pool[j] = pool[j], pool[i]
            items = tuple(pool[:width])
        else:
            for i in range(width):
                if not step or not local or rng() < 0.04:
                    keys[i] = frequent[int(rng()*24)] if frequent else int(rng()*limit)
            if task.hand is labels:
                items = tuple(f"  {WORDS[x % 8]}\t Store  {x:06d}  " for x in keys)
            else:
                items = tuple(keys)
        if task.initial:
            updates = None
            if step and (not local or step % 2):
                changed = (task.initial[step % 8],) if local else task.initial
                updates = {name: initial+1+int(3*rng()) for name, initial in changed}
            frames.append((items, updates))
        else:
            frames.append(items)
    return tuple(frames)


def oracle(task, job):
    state, out = dict(task.initial), []
    for frame in job:
        if task.initial:
            keys, edits = frame
            state.update(edits or {})
            raw = [task.score(x, state.__getitem__) for x in keys]
        else:
            raw = [task.score(x) for x in frame]
        values = [task.post(v) for v in raw]
        if task.k:
            values = sorted(range(len(values)), key=lambda i: (-values[i], i))[:task.k]
        if task.emit:
            obj = {key: values[i] for i, key in enumerate(NAMES)}
            out.append(dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8"))
        else:
            out.append(tuple(values))
    return tuple(out)
