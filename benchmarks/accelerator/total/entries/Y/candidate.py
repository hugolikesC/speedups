"""Group raw and prepared keys independently using scattered short windows."""


def _group(keys, batch):
    size = len(keys)
    if size < 2:
        return batch(keys)
    first = keys[0]
    if first == keys[-1] and keys.count(first) == size:
        return batch((first,)) * size

    if size <= 32:
        sample = keys
    else:
        # Four adjacent positions per window catch local as well as distant
        # repeats. An odd spacing avoids locking onto a power-of-two period.
        gap = 2 * int(size ** 0.5) + 1
        sample = keys[::gap] + keys[1::gap] + keys[2::gap] + keys[3::gap]
    table = dict.fromkeys(sample)
    if len(table) == len(sample):
        return batch(keys)

    if len(sample) < size and 4 * len(table) <= len(sample):
        # Try expanding from just the observed vocabulary. No callback runs
        # inside the lookup handler, and a miss leaves all answers intact.
        table.update(zip(table, batch(table)))
        try:
            return tuple(map(table.__getitem__, keys))
        except KeyError:
            pass
        pending = dict.fromkeys(keys)
        for key in table:
            del pending[key]
    else:
        if len(sample) < size:
            table = dict.fromkeys(keys)
        if 8 * len(table) > 7 * size:
            return batch(keys)
        pending = table

    table.update(zip(pending, batch(pending)))
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))

    def finish_all(values):
        return tuple(map(finish, values))

    def both(raw):
        return _group(tuple(map(prepare, raw)), finish_all)

    return _group(items, both)
