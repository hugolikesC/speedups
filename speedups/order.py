"""Stable first-call ordering for a primary key and a skippable tie-breaker.

Both functions take a plain tuple and pure, total key callbacks. Each callback
returns homogeneous exact int, str or bytes keys. Evaluating fewer keys must
be safe. Outputs are the original rows in stable ascending order.
"""

__all__ = ("rank_once", "rank_bundled")


def _validate(rows, primary, secondary, limit):
    if type(rows) is not tuple:
        raise TypeError("rows must be an exact tuple")
    if not callable(primary) or not callable(secondary):
        raise TypeError("both keys must be callable")
    if limit is None:
        return len(rows)
    if type(limit) is not int:
        raise TypeError("limit must be a plain integer or None")
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    return min(limit, len(rows))


def _direct(rows, primary, secondary, limit):
    k = _validate(rows, primary, secondary, limit)
    if not k or len(rows) < 2:
        return rows[:k]
    result = sorted(rows, key=lambda row: (primary(row), secondary(row)))
    del result[k:]
    return tuple(result)


def _short(rows, primary, k):
    # The last group can lose places, but the cutoff never increases.
    from bisect import insort

    groups = {}
    for i in range(k):
        row = rows[i]
        groups.setdefault(primary(row), []).append(row)
    keys = sorted(groups)
    cutoff = keys[-1]
    remaining = len(groups[cutoff])
    for index in range(k, len(rows)):
        row = rows[index]
        value = primary(row)
        if value > cutoff:
            continue
        if value == cutoff:
            groups[cutoff].append(row)
            continue
        block = groups.get(value)
        if block is None:
            insort(keys, value)
            groups[value] = [row]
        else:
            block.append(row)
        remaining -= 1
        if not remaining:
            # Exactly k rows are now strictly below the old boundary.
            del groups[keys.pop()]
            cutoff = keys[-1]
            remaining = len(groups[cutoff])
    return keys, groups


def rank_once(rows, primary, secondary, limit=None):
    """Rank rows, calling secondary only for tied groups touching the answer.

    Keep every row tied at the cutoff until its secondary key is known.
    A zero limit, empty input or single row requires neither callback.
    For inputs outside the key contract, behavior is unspecified.
    """
    k = _validate(rows, primary, secondary, limit)
    n = len(rows)
    if not k or n < 2:
        return rows[:k]
    if k <= 64 and 4 * k <= n:
        keys, groups = _short(rows, primary, k)
    else:
        groups = {}
        for row in rows:
            groups.setdefault(primary(row), []).append(row)
        keys = sorted(groups)
    result = []
    for value in keys:
        block = groups[value]
        need = k - len(result)
        if len(block) == 1:
            result.append(block[0])
        elif need == 1:
            result.append(min(block, key=secondary))
        else:
            block.sort(key=secondary)
            if len(block) > need:
                del block[need:]
            result.extend(block)
        if len(result) == k:
            break
    return tuple(result)


def rank_bundled(rows, primary, secondary, limit=None):
    """Run the separately compiled ranking engine in a matching native wheel."""
    if not __package__:
        raise ImportError("use rank_once in the standalone file")
    try:
        from ._rankbuckets import rank
    except ModuleNotFoundError as exc:
        if exc.name != __package__ + "._rankbuckets":
            raise
        raise ImportError("install the matching native speedups-lab wheel or use rank_once") from exc
    return rank(rows, primary, secondary, limit)
