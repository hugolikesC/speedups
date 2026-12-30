from heapq import nsmallest
from operator import itemgetter

TITLE = "Conveyor slot sort with local length comparisons"
IDEA = (
    "After a stable slot sort, resolve only ties reaching the prefix, "
    "comparing lengths once for a pair and using a heap for a small share "
    "of a large tie. One requested load uses two minima, but requesting "
    "even two still requires sorting all the slots."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    take = n if limit is None else min(n, limit)
    slot_of = itemgetter(0)

    if take == 1:
        first = min(rows, key=slot_of)[0]
        contenders = (r for r in rows if r[0] == first)
        return (min(contenders, key=secondary),)

    ordered = sorted(rows, key=slot_of)
    previous = ordered[0][0]
    resolved = 0
    # Include the first excluded row in case a tie starts at the cutoff.
    for i in range(1, min(n, take + 1)):
        slot = ordered[i][0]
        if slot == previous and i >= resolved:
            left = i - 1
            end = i + 1
            if end == n or ordered[end][0] != slot:
                a, b = ordered[left][2], ordered[i][2]
                # Charging one gap per carton adds the same 5 cm to both.
                if sum(a) + 5 * len(a) > sum(b) + 5 * len(b):
                    ordered[left], ordered[i] = ordered[i], ordered[left]
            else:
                end += 1
                while end < n and ordered[end][0] == slot:
                    end += 1
                group = ordered[left:end]
                need = take - left
                if need == 1:
                    ordered[left] = min(group, key=secondary)
                    break
                if need * need < len(group):
                    ordered[left:take] = nsmallest(need, group, key=secondary)
                    break
                group.sort(key=secondary)
                ordered[left:end] = group
                if end >= take:
                    break
                resolved = end
        previous = slot
    return tuple(ordered) if take == n else tuple(ordered[:take])
