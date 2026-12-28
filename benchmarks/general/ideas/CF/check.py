"""Stress identity, release, ordered outputs and admission bounds."""

from gc import collect
from itertools import product
from weakref import ref

from experiment import Memo, compare, mean_gray, pages


def expiration():
    first, second, third = pages(mean_gray, 3)
    memo = Memo(mean_gray, slots=1)
    saved = memo(0, first)
    assert memo(0, first) == saved and memo.event == "hit"
    assert memo(0, second) == mean_gray(second) and memo.event == "stage"
    live, ghost = ref(first), ref(second)
    del first, second
    collect()
    assert live() is ghost() is None
    assert memo(0, third) == mean_gray(third) and memo.event == "fill"
    del memo
    assert saved == 31


def schedules():
    a, b, c = pages(mean_gray, 3, 64)
    bank = ((0, a), (0, b), (0, c))
    compare(mean_gray, ((), ()))
    for seq in product(bank, repeat=7):
        for w in (1, 2, 4):
            compare(mean_gray, (seq[:2], (), seq[2:]), slots=1, window=w)
    # Same contents with a new view, then a different revision of the same hint.
    memo = Memo(mean_gray, slots=1, window=0)
    other = a[:]
    for page, action in ((a, "fill"), (other, "stage"), (other, "replace"),
                         (other, "hit"), (b, "stage"), (b, "veto"),
                         (b, "stage"), (b, "replace"), (b, "hit")):
        assert memo(0, page) == mean_gray(page) and memo.event == action


def saturation():
    data = pages(mean_gray, 20, 64)
    for w in (1, 2, 4, 8):
        batch = tuple(enumerate(data[:w]))
        # w misses, a read hit during the pause, then w new misses.
        _, _, events = compare(mean_gray, (batch, (batch[0],),
                                           tuple(enumerate(data[w:2*w]))),
                               window=w)
        assert events["hit"] == 1 and events["skip"] == 0
        assert events["fill"] + events["stage"] == 2 * w


if __name__ == "__main__":
    expiration()
    schedules()
    saturation()
    print("ok")
