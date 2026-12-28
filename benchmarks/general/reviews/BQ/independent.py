"""Print preflight. Optionally pass the reviewed directory to include its Predictor."""

from dataclasses import dataclass


def forward(key, row, ok):
    for item in row:
        if not ok(item):
            return False
    return True


def backward(key, row, ok):
    for item in reversed(row):
        if not ok(item):
            return False
    return True


@dataclass
class Work:
    reads: int = 0
    writes: int = 0
    drafts: int = 0
    pairs: int = 0
    probes: int = 0
    stops: int = 0


class Recent:
    """Try the last rejection at a fixed anchor, optionally after the cover."""

    def __init__(self, cover=False, back=False):
        self.cover = cover
        self.back = back
        self.table = [None] * 8
        self.work = Work()

    def accept(self, key, row, ok):
        if not row:
            return True
        if self.cover and not ok(row[0]):
            return False
        w = self.work
        k = key % 8
        old = self.table[k]
        w.reads += 1
        j = -1 if old is None else len(row) + old if self.back else old
        if 0 < j < len(row):
            w.probes += 1
            if not ok(row[j]):
                w.stops += 1
                return False
        else:
            j = -1
        current = None
        for i in range(int(self.cover), len(row)):
            if i != j and not ok(row[i]):
                current = i - len(row) if self.back else i
                break
        if current != old:
            self.table[k] = current
            w.writes += 1
        return current is None


class Shield:
    """Two deep observations, learned only on jobs that pass the first check."""

    def __init__(self):
        self.table = [None] * 8
        self.work = Work()

    def accept(self, key, row, ok):
        n = len(row)
        if n < 8:
            return forward(key, row, ok)
        if not ok(row[0]):
            return False
        w = self.work
        k = key % 8
        old = self.table[k]
        w.reads += 1
        armed = isinstance(old, int)
        j = -1
        if armed:
            offset = old if old >= 0 else n + old
            if 1 < offset < n:
                j = offset
                w.probes += 1
                if not ok(row[j]):
                    w.stops += 1
                    return False

        for i in range(1, n):
            if i != j and not ok(row[i]):
                break
        else:
            i = -1

        current = None
        if not armed and i >= 7:
            back = i - n
            if old is not None:
                w.pairs += 1
                front_match, back_match = old[0] == i, old[1] == back
                if front_match and (not back_match or i < -back):
                    current = i
                elif back_match:
                    current = back
            if current is None:
                current = i, back
                w.drafts += 1
        if old is not None or current is not None:
            self.table[k] = current
            w.writes += 1
        return i < 0


def jobs(family):
    """Generate labelled ink samples. Predicate positions are zero-based here."""
    for t in range(240):
        n, key = 30 + (t * 5) % 13, 0
        costly = -1
        if family == "front":
            bad = (23,)
        elif family == "cover":
            bad = (0,) if t % 2 else (23,)
        elif family == "trailer":
            bad = (n - 1,)
        elif family in ("layouts", "mixed"):
            key = t % 4
            phase = (t // 4 + 3 * key) % 15
            if phase in (0, 3, 5, 7, 11, 13):
                bad = (0,)
            elif phase == 14:
                bad = ()
            elif family == "mixed" and key % 2 == 0:
                bad = (16 + key,)
            else:
                bad = (n - 15 - key,)
        elif family in ("trap", "heavy"):
            n = 16
            bad = (1,) if t % 3 == 2 else (7,)
            if family == "heavy" and t % 3 == 2:
                costly = 7
        elif family == "clean":
            bad = ()
        else:
            raise ValueError(family)
        row = []
        for i in range(n):
            # Opposite deviations keep the mean fixed despite new sample values.
            center = 132 if i in bad else 124
            d = (t + 7 * i) % 95
            data = bytes((center - d, center + d)) * (2048 if i == costly else 16)
            row.append((i, data))
        yield t % 11, key, tuple(row)


def policies(predictor, heavy=False):
    yield "direct", forward, None
    yield "reverse", backward, None
    for name, cover, back in (("last", False, False), ("head-last", True, False),
                              ("head-back", True, True)):
        last = Recent(cover, back)
        yield name, last.accept, last.work
    if predictor is not None:
        ae = predictor()
        yield "reviewed", ae.accept, ae.work
        if heavy:
            capped = predictor(allow=lambda item: len(item[1]) <= 32)
            yield "veto", capped.accept, capped.work
    shield = Shield()
    yield "shield", shield.accept, shield.work


def replay(family, predictor):
    runs = list(policies(predictor, family == "heavy"))
    totals = {name: [0, 0, 0] for name, _, _ in runs}
    answers = {name: [] for name in totals}
    built = supplied = accepted = 0
    for ticket, key, row in jobs(family):
        built += len(row)
        supplied += sum(len(data) for _, data in row)
        # An independent full output check, with no short circuit or prediction.
        expected = all([sum(data) <= 128 * len(data) for _, data in row])
        accepted += expected
        for name, accept, work in runs:
            seen = set()
            visits = 0

            def test(item):
                nonlocal visits
                i, data = item
                assert i not in seen
                seen.add(i)
                visits += len(data)
                return sum(data) <= 128 * len(data)

            verdict = accept(key, row, test)
            assert verdict is expected
            result = (ticket, verdict)
            answers[name].append(result)
            counts = totals[name]
            counts[0] += len(seen)
            counts[1] += visits
            if name == "direct":
                rank = len(seen)
            excess = max(0, len(seen) - rank)
            counts[2] += excess
            if name in ("shield", "reviewed", "veto"):
                assert excess <= 1
                assert counts[2] * (18 if name == "shield" else 17) <= totals["direct"][0]
                if name != "shield":
                    assert counts[2] == work.extra
    print(family, "strips", built, "bytes", supplied, "accepted", accepted)
    for name, _, work in runs:
        w = work or Work()
        print(name, *totals[name], w.reads, w.writes, w.drafts, w.pairs, w.probes, w.stops)
        if name == "veto":
            print("gates and vetoes", w.gates, w.vetoes)
    return answers


def extra_checks(predictor):
    # Repeated values, two defects, cold short jobs, shrinking jobs and collisions.
    rows = [(0, (True,) * n) for n in range(9)]
    for i in range(64):
        n = 25 + (i % 3)
        flags = tuple(j != 10 for j in range(n))
        rows.extend(((i * 8, flags), (-8, flags), (0, (True,) * 8),
                     (0, (False, True, False) * 7), (0, (True,) * 9 + (False,))))
    for _, accept, _ in policies(predictor):
        for key, flags in rows:
            assert accept(key, flags, bool) is all(flags)


def main(predictor=None):
    print("policy calls byte_inputs excess_over_direct reads writes drafts pairs probes stops")
    saved = [replay(family, predictor) for family in
             ("front", "cover", "trailer", "layouts", "mixed", "trap", "heavy", "clean")]
    extra_checks(predictor)
    for answers in saved:
        assert all(result == answers["direct"] for result in answers.values())
    print("Ordered and saved replies passed.")


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import Predictor
        main(Predictor)
    else:
        main()
