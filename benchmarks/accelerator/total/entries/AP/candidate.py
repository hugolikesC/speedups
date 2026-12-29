"""Make a separate reuse decision for each stage and region of a batch."""


def _fill(table, keys, compute):
    missing = tuple(x for x in keys if x not in table) if table else keys
    if missing:
        table.update(zip(missing, compute(missing)))


def _stage(keys, compute, state):
    table, pending = state
    if pending and pending[0] == keys:
        return pending[1]
    if table and keys[0] in table and keys[-1] in table:
        try:
            return tuple(map(table.__getitem__, keys))
        except KeyError:
            pass

    # Include both ends to notice a change near a page boundary.
    sample = keys[:8] + keys[8:-8:32] + keys[-8:] if len(keys) > 16 else keys
    probe = dict.fromkeys(sample)
    if pending and len(pending[2] & probe.keys()) >= 2:
        # Index a completed direct page only when its keys start to recur.
        table.update(zip(pending[0], pending[1]))
        state[1] = None
    saved = len(sample) - len(probe)
    if table:
        saved += sum(map(table.__contains__, probe))
    if saved < 2:
        values = compute(keys)
        state[1] = keys, values, probe.keys()
        return values

    if saved < len(sample) and 4 * len(probe) <= len(sample):
        # Try expanding just the sampled results before grouping every key.
        _fill(table, probe, compute)
        if len(probe) == 1 and keys.count(keys[0]) == len(keys):
            return (table[keys[0]],) * len(keys)
        try:
            return tuple(map(table.__getitem__, keys))
        except KeyError:
            pass
    _fill(table, dict.fromkeys(keys), compute)
    return tuple(map(table.__getitem__, keys))


def run(prepare, finish, items):
    n = len(items)
    if n < 32:
        return tuple(map(finish, map(prepare, items)))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    # Each stage owns a lookup and one unindexed page of completed work.
    raw = [{}, None]
    middle = [{}, None]

    def project(keys):
        return tuple(map(finish, keys))

    def compose(keys):
        prepared = tuple(map(prepare, keys))
        return _stage(prepared, project, middle)

    if n <= 2048:
        return _stage(items, compose, raw)
    output = []
    for start in range(0, n, 2048):
        output.extend(_stage(items[start:start + 2048], compose, raw))
    return tuple(output)
