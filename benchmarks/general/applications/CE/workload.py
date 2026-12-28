"""A publisher's daily shortlist of titles with the largest stock deficits."""

from random import Random


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    n = 3200 + draw(801)
    initial = tuple(draw(51) - 45 for _ in range(n))
    scores = list(initial)
    popular = tuple(i for i in range(n) if draw(10) == 0) or (0,)

    # Scheduled print deliveries use working days. Titles already at or below
    # reserve have an open job at the beginning of the reporting period.
    due = [[] for _ in range(46)]
    pending = set()
    for i, gap in enumerate(initial):
        if gap >= 0:
            due[draw(8)].append(i)
            pending.add(i)

    batches = []
    day = 0
    for calendar_day in range(42):
        if calendar_day % 7 == 6:
            batches.append(())
            continue

        changed = {}
        for i in due[day]:
            pending.remove(i)
            scores[i] -= 50 * (1 + draw(3))
            changed[i] = scores[i]

        # A title can sell several times after its delivery. Coalesce all
        # movements into the one closing balance reported for that title.
        for _ in range(400 + draw(350)):
            i = popular[draw(len(popular))] if draw(5) < 2 else draw(n)
            scores[i] += 1 if draw(8) else 2 + draw(3)
            changed[i] = scores[i]
            if scores[i] >= 0 and i not in pending:
                pending.add(i)
                due[day + 5 + draw(6)].append(i)
        batches.append(tuple(changed.items()))
        day += 1

    return {"Publisher stock deficit review": (initial, 48, tuple(batches))}


class _Shortlist:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k
        self.bound = None

    def _retain(self, ranked):
        # Bound both previously unseen titles and those trimmed in this pass.
        kept = ranked[:2 * self.k]
        edge = kept[-1]
        cutoff = self.scores[edge], -edge
        self.bound = cutoff if self.bound is None else max(self.bound, cutoff)
        self.watch = set(kept)

    def apply(self, batch):
        scores = self.scores
        k = self.k
        if self.bound is not None:
            if not batch:
                return self.reply
            floor, negative_id = self.bound
            edge = -negative_id
            watch = self.watch
            for i, score in batch:
                scores[i] = score
                if score > floor or (score == floor and i <= edge):
                    watch.add(i)

            # Sort IDs first so stable descending score order resolves ties.
            ranked = sorted(watch)
            ranked.sort(key=scores.__getitem__, reverse=True)
            last = ranked[k - 1]
            if (scores[last], -last) >= self.bound or len(ranked) == len(scores):
                if len(ranked) > 3 * k:
                    self._retain(ranked)
                self.reply = tuple(ranked[:k])
                return self.reply
        else:
            # Defer the first ranking until the first batch has been applied.
            for i, score in batch:
                scores[i] = score

        # The first report or a depleted reserve needs the entire catalog.
        ranked = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        self.bound = None
        self._retain(ranked)
        self.reply = tuple(ranked[:k])
        return self.reply


def special(initial, k):
    return _Shortlist(initial, k)
