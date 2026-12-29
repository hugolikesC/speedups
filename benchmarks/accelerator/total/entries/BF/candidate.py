"""Factor either stage of a total homogeneous map into keys and dense ranks."""


def _expand(keys, batch):
    size = len(keys)
    if size < 16:
        return batch(keys)

    step = int(size ** 0.5)
    edge = step // 2
    sample = keys[:edge] + keys[edge:-edge:step] + keys[-edge:]
    table = dict.fromkeys(sample)
    if len(sample) - len(table) < 3:
        return batch(keys)
    if len(table) == 1 and keys.count(keys[0]) == size:
        return batch(keys[:1]) * size

    from operator import itemgetter

    if 1 < len(table) and 4 * len(table) <= len(sample):
        # A small vocabulary might already be complete. Try one direct gather.
        ready = batch(table)
        table.update(zip(table, ready))
        try:
            return itemgetter(*keys)(table)
        except KeyError:
            # Preserve the answers and change these entries into their ranks.
            table.update(zip(table, range(len(ready))))
    else:
        table.clear()
        ready = ()

    from itertools import islice, repeat

    # Each proposed rank is the number of keys inserted before this position.
    # setdefault returns that rank on insertion or the original rank on a hit.
    ranks = tuple(map(table.setdefault, keys, map(len, repeat(table))))
    answers = ready + batch(islice(table, len(ready), None))
    return itemgetter(*ranks)(answers)


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))

    def finish_batch(values):
        return tuple(map(finish, values))

    def project(raw):
        return _expand(tuple(map(prepare, raw)), finish_batch)

    return _expand(items, project)
