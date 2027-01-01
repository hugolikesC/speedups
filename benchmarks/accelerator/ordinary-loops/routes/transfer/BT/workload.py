"""Change in wire reserve over n cuts on a programmable cutting machine.

The feed roller supplies 100 mm per cut. Each saved setting records how
many millimetres longer or shorter the piece is than that feed. The machine
advances from the last cut to the next setting before cutting. Test cuts
lead into a repeating kit of paired long and short pieces. A trim allowance
on one piece can leave the kit slightly over or under its feed budget.
Positive totals mean more wire in reserve, negative totals mean less.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    trials = [rng.randint(-25, 10) for _ in range(rng.randint(0, 12))]
    kit = []
    for _ in range(rng.randint(2, 16)):
        difference = rng.randint(5, 35)
        kit.extend((difference, -difference))
    kit[-1] += rng.randint(-3, 3)
    rng.shuffle(kit)

    extra = trials + kit
    following = list(range(1, len(extra))) + [len(trials)]
    # The readings begin during testing or just after the first kit cut.
    previous = rng.randrange(len(trials) + 1)
    return n, previous, extra, following


def total(n, previous, extra, following):
    reserve = 0
    setting = previous
    for i in range(n):
        setting = following[setting]
        reserve -= extra[setting]
    return reserve


def check(n, previous, extra, following):
    # Tally pieces by setting and compare physical lengths with total feed.
    pieces = [0] * len(extra)
    setting = following[previous]
    for _ in range(n):
        pieces[setting] += 1
        setting = following[setting]
    used = sum(count * (100 + change) for count, change in zip(pieces, extra))
    return 100 * n - used
