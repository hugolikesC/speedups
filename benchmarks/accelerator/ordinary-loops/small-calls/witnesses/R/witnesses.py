"""Count archive charges in credits when the caller supplies only a price.

Each file costs two credits to register plus one comparison with every
earlier file at the quoted price. This gives n*(n-1)//2 comparisons.
For storage, one block arrives at the start of each period and stays
through the end. The bills cover 1 through n blocks, or n*(n+1)//2
block periods in all. Both counts follow by pairing the two ends.
"""


def registration(price, files=1_000_000_000_001):
    credits = 0
    for i in range(files):
        credits += i * price + 2
    return credits


def storage(price, periods=800_000_000_000, /):
    return sum(price * (i + 1) for i in range(periods))


def witnesses():
    files = 1_000_000_000_001
    pairs = files * (files - 1) // 2
    periods = 800_000_000_000
    blocks = periods * (periods + 1) // 2
    batch = 1_000_000
    large = 10**15
    return [
        (registration, (3,), {}, 2 * files + 3 * pairs),
        (registration, (), {"price": 7}, 2 * files + 7 * pairs),
        (registration, (2, batch), {}, batch * (batch + 1)),
        (registration, (5,), {"files": large}, large * (5 * large - 1) // 2),
        (storage, (1,), {}, blocks),
        (storage, (11,), {}, 11 * blocks),
        (storage, (4, large), {}, 2 * large * (large + 1)),
    ]
