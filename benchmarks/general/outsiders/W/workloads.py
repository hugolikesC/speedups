"""Look ahead from each print batch as a bindery revises its routing plan."""

from random import Random


def label():
    return ("Preview print batches after bindery adjustments and machine stops",
            "Compare packing assignments with one inspection station open")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def layout(inspectors):
        cells = {}
        for i in range(8):
            cells[110 + i] = (120 + i, 2 + pick(4))
            cells[120 + i] = (210 + i // 2, 2 + pick(5))
        for i in range(4):
            cells[210 + i] = (220 + i, 4 + pick(7))
            cells[220 + i] = (inspectors[i % len(inspectors)], 2 + pick(4))
        for i, cell in enumerate(inspectors):
            cells[cell] = (410 + i, 1 + pick(4))
        for i in range(3):
            cells[410 + i] = (420 + i, 2 + pick(4))
            cells[420 + i] = (510 + i, 1 + pick(3))
        return cells

    def batches(count):
        jobs = []
        for _ in range(count):
            # Some batches are still at intake, others are partway through.
            stage = pick(3)
            start = (110 + pick(8) if stage == 0 else
                     120 + pick(8) if stage == 1 else 210 + pick(4))
            jobs.append((start, 3 + pick(5)))
        return tuple(jobs)

    cells = layout((310, 311))
    initial = tuple(cells.items())
    stations = tuple(cells)
    jobs = batches(44 + pick(9))
    edits = []
    for _ in range(4):
        # Updated service estimates can round back to their previous value.
        for _ in range(5):
            key = stations[pick(len(stations))]
            dest, minutes = cells[key]
            cells[key] = (dest, max(1, minutes + pick(5) - 2))
            edits.append((key, cells[key]))
        # Move one feeder to a different binding line.
        key = 120 + pick(8)
        dest, minutes = cells[key]
        cells[key] = (210 + (dest - 210 + 1 + pick(3)) % 4, minutes)
        edits.append((key, cells[key]))
        # Pause and restart a binder, then revise a packing assignment.
        key = 210 + pick(4)
        edits.extend(((key, None), (key, cells[key])))
        key = 310 + pick(2)
        cells[key] = (410 + pick(3), cells[key][1])
        edits.append((key, cells[key]))
    ordinary = ("trip", initial, jobs, tuple(edits))

    # During maintenance the open inspection station feeds all three packers.
    gate = 310 + pick(2)
    cells = layout((gate,))
    jobs = batches(34 + pick(7))
    changes = []
    line = cells[gate][0] - 410
    for _ in range(8):
        line = (line + 1 + pick(2)) % 3
        packer = 410 + line
        changes.append((gate, (packer, cells[gate][1])))
        changes.append((packer, None))
        changes.append((packer, (420 + line, 2 + pick(5))))
    adverse = ("trip", tuple(cells.items()), jobs, tuple(changes))
    return {"ordinary": ordinary, "adverse": adverse}


def special(payload):
    """Maintain the number of times each bounded walk reads each station."""
    kind, initial, jobs, changes = payload
    if kind != "trip":
        raise ValueError("Expected a trip payload")
    links = dict(initial)
    readers = {}
    paths = [None] * len(jobs)
    panel = [None] * len(jobs)

    def trace(i):
        cell, limit = jobs[i]
        total = 0
        touched = []
        for _ in range(limit):
            group = readers.get(cell)
            if group is None:
                group = readers[cell] = {}
            count = group.get(i, 0)
            if not count:
                touched.append(cell)
            group[i] = count + 1
            step = links.get(cell)
            if step is None:
                break
            cell, minutes = step
            total += minutes
        paths[i] = touched
        panel[i] = (cell, total)

    for i in range(len(jobs)):
        trace(i)
    frames = [tuple(panel)]
    for cell, new in changes:
        old = links.get(cell)
        if old == new:
            frames.append(frames[-1])
            continue
        if new is None:
            del links[cell]
        else:
            links[cell] = new
        affected = readers.get(cell)
        if not affected:
            frames.append(frames[-1])
            continue
        if old is not None and new is not None and old[0] == new[0]:
            # A duration edit cannot change the sequence of stations.
            delta = new[1] - old[1]
            for i, count in affected.items():
                end, minutes = panel[i]
                panel[i] = (end, minutes + delta * count)
        else:
            # Tracing mutates the reverse index, so snapshot the old readers.
            for i in tuple(affected):
                for key in paths[i]:
                    group = readers[key]
                    del group[i]
                    if not group:
                        del readers[key]
                trace(i)
        frames.append(tuple(panel))
    return tuple(frames)
