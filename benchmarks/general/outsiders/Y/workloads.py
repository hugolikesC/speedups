"""Page reservations for independent columns in a catalogue export."""

from random import Random


def label():
    return ('Append small supplier batches to a fresh columnar catalogue',
            'Resume partially filled column files with bulk imports')


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def export(resume):
        # Ten fixed fields and a price, lead time, flag and quantity per region.
        widths = (8, 4, 8, 12, 3, 1, 4, 1, 2, 14) + (8, 2, 1, 4) * (6 + draw(4))
        base = 100000 + draw(500000)
        ids = list(range(base, base + len(widths)))
        for i in range(len(ids) - 1, 0, -1):
            j = draw(i + 1)
            ids[i], ids[j] = ids[j], ids[i]

        initial = []
        for key, width in zip(ids, widths):
            if resume:
                # Columns were rotated independently before the checkpoint.
                prior_rows = 1 + draw(8192)
                free = (-width * prior_rows) % 4096
            else:
                free = 4096
            initial.append((key, (width, free, 4096)))

        batches = []
        for i in range(72 if resume else 144):
            if resume:
                count = 1024 + draw(4096)
            elif draw(14) == 0:
                count = 128 + draw(512)
            else:
                count = 1 + draw(96)
            edit = None
            # A column flush closes that file after the current append.
            if draw(16) == 0:
                slot = draw(len(widths))
                edit = (slot, base + len(widths) + i, (widths[slot], 4096, 4096))
            batches.append((count, edit))
        return 'parts', tuple(initial), tuple(batches)

    return {'ordinary': export(False), 'adverse': export(True)}


def special(payload):
    """Track the absolute byte limit and last covered row count of each file."""
    _, initial, batches = payload
    files = [(key, 0, width, page, free, 0) for key, (width, free, page) in initial]
    limits = [free // width for _, (width, free, _) in initial]
    written = 0
    events = []
    for row, (count, edit) in enumerate(batches):
        written += count
        if count and limits and written > min(limits):
            for pos, limit in enumerate(limits):
                if written <= limit:
                    continue
                key, start, width, page, end, pages = files[pos]
                missing = written * width - end
                add = (missing + page - 1) // page
                grant = add * page
                end += grant
                limits[pos] = end // width
                files[pos] = key, start, width, page, end, pages + add
                events.append((row, key, (grant, grant - missing)))
        if edit is not None:
            pos, key, (width, free, page) = edit
            end = written * width + free
            files[pos] = key, written, width, page, end, 0
            limits[pos] = end // width
    final = tuple((key, written - start, pages)
                  for key, start, _, _, _, pages in files)
    return tuple(events), final
