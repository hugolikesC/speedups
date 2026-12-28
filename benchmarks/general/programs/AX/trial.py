"""Materialize the requested paths of a shared, immutable parent forest."""

from random import Random


def label():
    return ("World transforms of visible parts in a layered drawing",
            "Full text previews from branching drafts of a directory",
            "Completion times for selected jobs with prerequisite chains",
            "Final times for independent production lines with little reuse")


def _compose(world, local):
    a, b, c, d, x, y = world
    e, f, g, h, u, v = local
    return (a * e + b * g, a * f + b * h, c * e + d * g, c * f + d * h,
            a * u + b * v + x, c * u + d * v + y)


def _edit(text, edit):
    start, replacement = edit
    return text[:start] + replacement + text[start + len(replacement):]


def _finish(ready, job):
    release, duration = job
    return max(ready, release) + duration


def _operation(tag):
    if tag == "drawing":
        return _compose
    if tag == "draft":
        return _edit
    if tag == "jobs":
        return _finish
    raise ValueError("unknown operation")


def _replay(root, nodes, step, target):
    path = []
    while target:
        target, change = nodes[target - 1]
        path.append(change)
    value = root
    for change in reversed(path):
        value = step(value, change)
    return value


def direct(payload):
    tag, root, nodes, wanted = payload
    step = _operation(tag)
    return tuple(_replay(root, nodes, step, i) for i in wanted)


def _sweep(root, nodes, step, wanted, last):
    values = [root]
    for i in range(last):
        parent, change = nodes[i]
        values.append(step(values[parent], change))
    return tuple(map(values.__getitem__, wanted))


def strong(payload):
    """Choose between exact-target memoization and a topological prefix."""
    tag, root, nodes, wanted = payload
    if not wanted:
        return ()
    step = _operation(tag)
    unique = dict.fromkeys(wanted)
    last = max(unique)
    if len(unique) * 2 < last:
        # Estimate distinct replay work from at most four target depths.
        visits = samples = 0
        for i in unique:
            while i:
                i = nodes[i - 1][0]
                visits += 1
            samples += 1
            if samples == 4:
                break
        if visits * len(unique) < last * samples:
            for i in unique:
                unique[i] = _replay(root, nodes, step, i)
            return tuple(map(unique.__getitem__, wanted))
    return _sweep(root, nodes, step, wanted, last)


def optimized(payload):
    """Share partially evaluated paths, even between different target IDs."""
    tag, root, nodes, wanted = payload
    if not wanted:
        return ()
    step = _operation(tag)
    last = max(wanted)
    if len(wanted) * 2 >= last and len(set(wanted)) * 2 >= last:
        return _sweep(root, nodes, step, wanted, last)

    # IDs are dense and no application value can be None. Reserve slots
    # through the last target, filling only the ancestors actually needed.
    cache = [None] * (last + 1)
    cache[0] = root
    trail = []
    for target in wanted:
        i = target
        while cache[i] is None:
            trail.append(i)
            i = nodes[i - 1][0]
        if trail:
            value = cache[i]
            while trail:
                i = trail.pop()
                value = step(value, nodes[i - 1][1])
                cache[i] = value
    return tuple(map(cache.__getitem__, wanted))


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def sample_groups(groups, count, pulls):
        # A few active groups, plus occasional requests outside the selection.
        pool = list(groups)
        active = [pool.pop(draw(len(pool))) for _ in range(count)]
        wanted = []
        for _ in range(pulls):
            bank = groups if draw(32) == 0 else active
            group = bank[draw(len(bank))]
            wanted.append(group[draw(len(group))])
        return tuple(wanted)

    turns = ((1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0))

    def place(parent):
        transform = turns[draw(4)] + (draw(161) - 80, draw(161) - 80)
        nodes.append((parent, transform))
        return len(nodes)

    nodes, groups = [], []
    for _ in range(34 + draw(7)):
        parent = 0
        for _ in range(5 + draw(5)):
            parent = place(parent)
        parts = []
        for _ in range(4 + draw(3)):
            mount = place(parent)
            parts.extend(place(mount) for _ in range(4 + draw(4)))
        groups.append(parts)
    drawing = ("drawing", (1, 0, 0, 1, 0, 0), tuple(nodes),
               sample_groups(groups, 4, 210 + draw(41)))

    # Each directory row has a fixed-width field for its destination.
    names = ("Harbor", "Park", "Library", "Station", "Hill", "Pier", "Market", "Museum")
    lines = tuple("Route %02d  %-12s\n" % (i, names[draw(len(names))]) for i in range(48))
    root = "".join(lines)

    def revise(parent):
        field = draw(len(lines)) * len(lines[0]) + 10
        nodes.append((parent, (field, names[draw(len(names))].ljust(12))))
        return len(nodes)

    nodes, groups = [], []
    for _ in range(18 + draw(5)):
        parent = 0
        for _ in range(8 + draw(5)):
            parent = revise(parent)
        versions = []
        for _ in range(4):
            proposal = revise(parent)
            versions.extend(revise(proposal) for _ in range(4 + draw(4)))
        groups.append(versions)
    drafts = ("draft", root, tuple(nodes), sample_groups(groups, 3, 100 + draw(21)))

    def job(parent):
        nodes.append((parent, (draw(90), 1 + draw(24))))
        return len(nodes)

    nodes, groups = [], []
    for _ in range(56 + draw(13)):
        parent = 0
        for _ in range(12 + draw(6)):
            parent = job(parent)
        groups.append([job(parent) for _ in range(12 + draw(9))])
    jobs = ("jobs", 0, tuple(nodes), sample_groups(groups, 8, 280 + draw(41)))

    nodes, ends = [], []
    for _ in range(160 + draw(41)):
        parent = 0
        for _ in range(4 + draw(5)):
            parent = job(parent)
        ends.append(parent)
    return {"first": drawing, "second": drafts, "third": jobs,
            "adverse": ("jobs", 0, tuple(nodes), tuple(ends))}
