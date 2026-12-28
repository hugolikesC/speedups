"""Short histories, mixed queue checks, and counterexamples to weaker methods."""

from itertools import product

from experiment import Direct, compare, examples


def require(condition):
    if not condition:
        raise AssertionError("certificate check failed")


def tiny():
    choices = ((),) + tuple(((i, v),) for i in range(2) for v in range(3))
    questions = tuple(product(choices, range(-1, 6)))
    histories = 0
    for rows in product(range(3), repeat=2):
        for frames in product(questions, repeat=2):
            compare(int, 2, rows, frames)
            histories += 1
    compare(int, 0, (), [((), 0), ((), 1)])
    return histories


def mixed():
    rows = (1,) * 16
    frames = [((), 16), (tuple((i, 1) for i in range(0, 16, 2)), 1),
              (((3, 0), (3, 1), (1, 1)), 12), (((7, 0),), 16), ((), 15)]
    answers, _, _, c = compare(int, 1, rows, frames)
    require(answers == (True, True, True, False, True))
    require(c.merges and c.drained and c.pops and c.scanned == 16)


def attacks():
    # Reusing a previous total after spending its slack twice is unsound.
    frames = [((), 3), (((0, 0),), 2), (((1, 0),), 2)]
    answers, _, _, _ = compare(int, 1, (1, 1, 1), frames)
    require(answers == (True, True, False) and 3 - len(frames[-1][0]) >= 2)

    # A batch with N records may change only one position.
    n = 128
    repeated = tuple((0, 2*i+1) for i in range(1, n+1))
    _, _, _, c = compare(lambda row: row % 2, 1, (1,) * n,
                         [((), n), (repeated, n)])
    require(c.calls == n+1 and c.scanned == n and c.invalid == 1)

    # K=2 first forces a complete scan. Next K=1 with ascending edits.
    rows = (1,) + (0,) * (n-1)
    edits = tuple((i, 2 + rows[i]) for i in range(n-1))
    answers, d, _, c = compare(lambda row: row % 2, 1, rows,
                               [((), 2), (edits, 1)])
    require(answers == (False, True) and d.calls == c.calls == n+1)
    # The only known row contributes zero. LIFO tests the other rows backwards.
    lifo = Direct([row for _, row in reversed(edits)], lambda row: row % 2, 1)
    require(lifo.apply((), 1) and lifo.calls == n-1)
    print("second question scores, ordered and LIFO", c.calls - n, lifo.calls)


def main():
    print("two-question histories", tiny())
    mixed()
    attacks()
    for name, score, bound, rows, frames in examples():
        _, d, e, c = compare(score, bound, rows, frames)
        require(c.calls <= min(d.calls, e.setup + e.calls))
        require(c.scanned <= 2 * e.calls and c.peak <= 2 * len(rows))
    print("all checks passed")


if __name__ == "__main__":
    main()
