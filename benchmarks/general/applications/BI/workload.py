"""Keep a publisher's reprint shortlist current as orders and copies arrive."""

from heapq import heapify, heappop, heappush, heapreplace
from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    n = 3072
    initial = tuple(pick(5) - pick(21) for _ in range(n))
    shortage = list(initial)

    # Draw four perennial sellers and six distinct promotional lists.
    titles = list(range(n))
    for i in range(4 + 6 * 48):
        j = i + pick(n - i)
        titles[i], titles[j] = titles[j], titles[i]
    popular = titles[:4]

    batches = []
    in_print = [False] * n
    deliveries = [[], [], []]
    for period in range(48):
        if period == 24:
            batches.append(())  # Reopen the dashboard before the next feed.
        start = 4 + 48 * (period // 8)
        featured = titles[start:start + 48]
        changed = set()
        slot = period % 3
        for title in deliveries[slot]:
            shortage[title] -= 32
            in_print[title] = False
            changed.add(title)
        deliveries[slot] = []

        # Aggregate all orders and receipts for a title into one replacement.
        for shelf, orders in ((titles, 12 + pick(13)), (featured, 23 + pick(22)),
                              (popular, 8 + pick(9))):
            for _ in range(orders):
                title = shelf[pick(len(shelf))]
                shortage[title] += 1 + pick(3)
                changed.add(title)

        batch = []
        for title in sorted(changed):
            score = shortage[title]
            batch.append((title, score))
            # Automatic small runs follow an independent reorder point.
            if score >= 16 and not in_print[title]:
                deliveries[slot].append(title)
                in_print[title] = True
        batches.append(tuple(batch))

    return {"Book reprint shortlist": (initial, 12, tuple(batches))}


class _Shortlist:
    def __init__(self, initial, k):
        # A smaller key ranks first. The ID breaks ties deterministically.
        current = [(-score, i) for i, score in enumerate(initial)]
        waiting = current.copy()
        heapify(waiting)
        self.front = [heappop(waiting) for _ in range(k)]
        self.current = current
        self.waiting = waiting
        self.limit = 2 * len(waiting)
        self.reply = tuple(i for _, i in self.front)

    def apply(self, batch):
        if not batch:
            return self.reply
        front, current, waiting = self.front, self.current, self.waiting
        cutoff = front[-1]
        rerank = False
        for i, score in batch:
            old = current[i]
            if old[0] == -score:
                continue
            new = current[i] = (-score, i)
            # Each ID occurs at most once, so old belongs to the prior batch.
            if old <= cutoff:
                rerank = True
            else:
                heappush(waiting, new)

        # Only the current tuple for an ID is live, even if a score recurs.
        if len(waiting) > self.limit:
            waiting[:] = [key for key in waiting if current[key[1]] is key]
            heapify(waiting)

        if rerank:
            front[:] = [current[i] for _, i in front]
            front.sort()
        elif not waiting or waiting[0] >= cutoff:
            return self.reply

        # Accepted challengers arrive best first. None can be displaced
        # by a later challenger, so compare against remaining incumbents.
        promoted = []
        while front and waiting and waiting[0] < front[-1]:
            best = waiting[0]
            if current[best[1]] is not best:
                heappop(waiting)
            else:
                promoted.append(heapreplace(waiting, front.pop()))
        if promoted:
            front.extend(promoted)
            front.sort()
        if promoted or rerank:
            self.reply = tuple(i for _, i in front)
        return self.reply


def special(initial, k):
    return _Shortlist(initial, k)
