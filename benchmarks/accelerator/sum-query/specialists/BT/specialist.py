"""Sum dispatch margins over all eligible windows, batches and checkers."""

from bisect import bisect_left
from itertools import accumulate
from operator import itemgetter


def _single(windows, batch, checkers):
    owner, packed, cartons, fragile = batch
    count = slack = 0
    for _, _, _, end in windows:
        if end >= packed:
            count += 1
            slack += end - packed
    if not count:
        return 0
    people = cost = 0
    for worker, setup, regular, extra in checkers:
        if worker != owner:
            people += 1
            cost += setup + regular * cartons + extra * fragile
    return people * slack - cost * count


def _roster(checkers):
    # First accumulate the excluded rows under each owner ID.
    by_id = {}
    lookup = by_id.get
    fixed = rate = surcharge = 0
    for worker, setup, regular, extra in checkers:
        fixed += setup
        rate += regular
        surcharge += extra
        entry = lookup(worker)
        if entry is None:
            by_id[worker] = [1, setup, regular, extra]
        else:
            entry[0] += 1
            entry[1] += setup
            entry[2] += regular
            entry[3] += extra

    # Replace each exclusion by its complement. An absent owner excludes nobody.
    count = len(checkers)
    for entry in by_id.values():
        entry[0] = count - entry[0]
        entry[1] = fixed - entry[1]
        entry[2] = rate - entry[2]
        entry[3] = surcharge - entry[3]
    return by_id, (count, fixed, rate, surcharge)


def solve(data):
    windows, batches, checkers = data["windows"], data["batches"], data["checkers"]
    if not windows or not batches or not checkers:
        return 0
    if len(batches) == 1:
        return _single(windows, batches[0], checkers)

    cutoffs = sorted(map(itemgetter(3), windows))
    latest = cutoffs[-1]
    length = len(cutoffs)
    # sums[k] includes the k latest cutoffs, counting ties separately.
    sums = list(accumulate(reversed(cutoffs), initial=0))
    roster, everyone = _roster(checkers)
    eligible = roster.get
    by_time = {}
    lookup = by_time.get
    answer = 0
    for owner, packed, cartons, fragile in batches:
        if packed > latest:
            continue
        found = lookup(packed)
        if found is None:
            count = length - bisect_left(cutoffs, packed)
            slack = sums[count] - count * packed
            by_time[packed] = count, slack
        else:
            count, slack = found
        people, setup, regular, extra = eligible(owner, everyone)
        answer += people * slack - count * (setup + regular * cartons + extra * fragile)
    return answer
