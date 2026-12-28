"""Plan sign printing and mounting for a public garden preview."""

from operator import itemgetter, sub
from random import Random


def label():
    return "Public garden exhibit signs and mounting queue"


def inputs(seed):
    rng = Random(seed)
    sizes = tuple(rng.randint(32, 48) for _ in range(20))
    exhibits = [(walk, rng.choice((1, 1, 2, 2, 2, 3, 3, 4)))
                for walk, size in enumerate(sizes) for _ in range(size)]
    rng.shuffle(exhibits)

    def layout(size):
        # Sections of four bays, end bays reserved for maps, cards delivered.
        return rng.randint(4, (size + 3) // 4), rng.randrange(4), rng.randint(8, size)

    initial = tuple(layout(n) for n in sizes)
    setup = (64, initial, tuple(exhibits))
    local = [()]
    live = [list(row) for row in initial]
    for _ in range(23):
        edits = []
        for walk in rng.sample(range(len(sizes)), rng.randint(1, 3)):
            field = rng.choice((0, 1, 2, 2, 2))
            size = sizes[walk]
            old = live[walk][field]
            if field == 0:
                value = min((size + 3) // 4, max(1, old + rng.choice((-1, 1))))
            elif field == 1:
                value = rng.randrange(4)
            else:
                value = min(size, old + rng.randint(1, 4))
            live[walk][field] = value
            edits.append((walk, field, value))
        local.append(tuple(edits))

    # Successive event layouts have fresh runs of dated cards.
    turnover = [()]
    for _ in range(23):
        turnover.append(tuple((w, field, value) for w, n in enumerate(sizes)
                              for field, value in enumerate(layout(n))))
    return {"local": (setup, tuple(local)), "turnover": (setup, tuple(turnover))}


def _space(sections, maps, count):
    return min(count, max(0, 4 * sections - maps))


def direct(payload):
    (k, initial, exhibits), frames = payload
    state = [list(row) for row in initial]
    counts = [0] * len(state)
    queue = []
    for ident, (walk, priority) in enumerate(exhibits):
        queue.append((priority, ident, walk, counts[walk]))
        counts[walk] += 1
    # Fixed priorities allow one stable sort for every draft of the plan.
    queue.sort(key=itemgetter(0), reverse=True)
    answers = []
    for edits in frames:
        for walk, field, replacement in edits:
            state[walk][field] = replacement
        ready, printing = [], []
        for (sections, maps, cards), count in zip(state, counts):
            space = _space(sections, maps, count)
            available = min(space, cards)
            ready.append(available)
            printing.append(space - available)
        mount = []
        for _, ident, walk, bay in queue:
            if bay < ready[walk]:
                mount.append(ident)
                if len(mount) == k:
                    break
        answers.append((tuple(printing), tuple(mount)))
    return tuple(answers)


def integrated(engine, payload):
    (k, initial, exhibits), frames = payload
    walks = [[] for _ in initial]
    for ident, (walk, _) in enumerate(exhibits):
        walks[walk].append(ident)

    graph = engine.graph()
    handles, ready, printing = [], [], []
    for row, ids in zip(initial, walks):
        sections, maps, cards = refs = tuple(graph.input(v) for v in row)
        handles.append(refs)
        space = graph.call(_space, sections, maps, graph.input(len(ids)))
        available = graph.call(min, space, cards)
        ready.append(available)
        printing.append(graph.call(sub, space, available))
    plan = graph.compile(*ready, *printing)
    width = len(walks)
    previous = plan.apply({})[:width]
    scores = [-1] * len(exhibits)
    for ids, length in zip(walks, previous):
        for ident in ids[:length]:
            scores[ident] = exhibits[ident][1]
    ranking = engine.rank(tuple(scores), k)

    answers = []
    for edits in frames:
        result = plan.apply({handles[w][field]: v for w, field, v in edits})
        current = result[:width]
        changes = []
        for ids, old, new in zip(walks, previous, current):
            if new > old:
                changes.extend((i, exhibits[i][1]) for i in ids[old:new])
            elif new < old:
                changes.extend((i, -1) for i in ids[new:old])
        leaders = ranking.apply(tuple(changes))
        # Fewer than k cards may be ready. All remaining IDs have score -1.
        answers.append((result[width:], leaders[:sum(current)]))
        previous = current
    return tuple(answers)
