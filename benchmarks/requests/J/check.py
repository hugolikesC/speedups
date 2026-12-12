"""Check the nested queries against two independently calculated price books."""
from fractions import Fraction
from random import getstate

from workload import cases


def catering_book(data):
    offers = []
    for i in range(0, 288, 3):
        base, local, stocked = data[i:i + 3]
        price = base if local is None else local
        offers.append(price if stocked else None)
    items = []
    for i, approved in enumerate(data[288:336]):
        choices = (offers[i], offers[i + 48]) if approved else (offers[i],)
        items.append(next((p for p in choices if p is not None), None))

    def rotate(values, offset):
        return values[offset:] + values[:offset]

    meals = []
    for side, drink in ((0, 0), (3, 5), (6, 10)):
        for prices in zip(items[:16], rotate(items[16:32], side), rotate(items[32:], drink)):
            meals.append(None if None in prices else sum(prices))
    parties = []
    for first, second, offset in ((12, 8, 1), (30, 20, 5)):
        for a, b in zip(meals, rotate(meals, offset)):
            special = data[336 + len(parties)]
            if a is None or b is None:
                parties.append(None)
            elif special is None:
                parties.append(first * a + second * b)
            else:
                parties.append(special)
    return offers + items + meals + parties


def dispatch_book(data):
    half = Fraction(1, 2)
    rates = [1 - Fraction(bp, 10_000) for bp in data[288:291]]
    parts = []
    for pos in range(0, 288, 3):
        quotes = zip(data[pos:pos + 3], rates)
        bids = [int(price * rate + half) for price, rate in quotes if price is not None]
        parts.append(min(bids, default=None))
    packs = []
    for liners, seals in ((1, 1), (2, 1), (3, 2)):
        for a, b, c in zip(parts[:32], parts[32:64], parts[64:]):
            packs.append(None if None in (a, b, c) else 35 + a + liners * b + seals * c)
    units, invoices = [], []
    quantities = data[387:419] * 3 + data[419:451] * 3
    policies = data[451:483] * 3 + data[483:515] * 3
    options = zip(data[291:387] * 2, packs * 2, quantities, policies)
    for line, (factory, assembled, qty, approved) in enumerate(options):
        choices = [factory] + ([assembled] if approved else [])
        unit = min((v for v in choices if v is not None), default=None)
        units.append(unit)
        total = None
        if unit is not None:
            rate = Fraction(19, 20) if qty >= 100 else Fraction(1)
            total = int(qty * unit * rate + half)
            if line >= 96 and 1 <= total <= 29_999:
                total += 1250
        invoices.append(total)
    return parts + packs + units + invoices


def scalar(x):
    return x is None or (type(x) is int and -(10**18) <= x <= 10**18)


def traversal(compute, data, expected, requests):
    # Evaluate demand first. Then visit every other question to check even
    # branches that have no customers in this frame.
    memo, depths = {}, {}

    def visit(q):
        assert type(q) is int and 0 <= q < len(expected)
        if q not in memo:
            slots, parents = [], []

            def read(i):
                assert type(i) is int and 0 <= i < len(data)
                slots.append(i)
                return data[i]

            def ask(child):
                assert type(child) is int and 0 <= child < q
                parents.append(child)
                return visit(child)

            price = compute(q, read, ask)
            assert scalar(price) and price == expected[q], (q, price, expected[q])
            depths[q] = 1 + max((depths[c] for c in parents), default=0)
            assert depths[q] <= 24
            memo[q] = price, tuple(slots), tuple(parents)
        return memo[q][0]

    actual = tuple(visit(q) for q in requests)
    active = memo.copy()
    for q in range(len(expected)):
        visit(q)
    del visit
    assert actual == tuple(expected[q] for q in requests)
    return actual, active


def replay(sample, reference):
    assert type(sample) is tuple and len(sample) == 4
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(scalar, initial))
    assert type(count) is int and 150 <= count <= 2000 and callable(compute)
    assert type(frames) is list and 60 <= len(frames) <= 160
    data = list(initial)
    demand = reached = missing = 0
    revisits = equal = switches = 0
    previous = {}
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, requests = frame
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 200
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(data) and scalar(v)
            data[i] = v
        book = reference(data)
        assert len(book) == count
        actual, active = traversal(compute, data, book, requests)
        demand += len(requests)
        reached += len(active)
        missing += actual.count(None)
        # Compare only with the previous demanded visit to each question.
        for q, record in active.items():
            if q in previous:
                revisits += 1
                if record[0] == previous[q][0]:
                    equal += 1
                    if record != previous[q]:
                        switches += 1
        previous.update(active)
    assert 2000 <= demand <= 20_000 and 12_000 <= reached <= 120_000
    assert 0 < missing < demand and 0 < switches <= equal < revisits
    print(demand, "requests,", reached, "distinct frame/question pairs,", missing, "unavailable")
    print(f"{equal}/{revisits} revisits matched, {switches} with changed dependencies")


def fixtures(venue, wholesale):
    def trial(compute, data, reference, requests, steps):
        for edits, wanted in steps:
            for i, value in edits.items():
                data[i] = value
            result, _ = traversal(compute, data, reference(data), requests if wanted else ())
            assert result == wanted

    # Preserve a quote while switching to an equal override, then edit the
    # hidden list price off-screen. Check zero prices and loss of approval.
    menu = [125, None, 1] * 96 + [1] * 48 + [None] * 96
    trial(venue, menu, catering_book, (96, 192, 96), [
        ({}, (125, 7500, 125)),
        ({1: 125}, (125, 7500, 125)),
        ({0: 170, 144: 95}, ()),
        ({1: None}, (170, 8040, 170)),
        ({1: 0}, (0, 6000, 0)),
        ({2: 0}, (95, 7140, 95)),
        ({336: 0}, (95, 0, 95)),
        ({288: 0}, (None, None, None)),
    ])

    # Exact vendor and bulk half-cent ties, an unavailable factory pack,
    # a permitted local assembly, and delivery on both sides of the threshold.
    stock = [None] * 288 + [0] * 3 + [None] * 96 + [75] * 64 + [0] * 64
    trial(wholesale, stock, dispatch_book, (0, 96, 384, 480), [
        ({0: 101, 96: 20, 192: 8, 288: 5000}, (51, 100, None, None)),
        ({451: 1, 483: 1}, (51, 100, 7500, 8750)),
        ({291: 400, 451: 0, 483: 0}, (51, 100, 30_000, 30_000)),
        ({419: 74}, (51, 100, 30_000, 30_850)),
        ({291: 10, 387: 101}, (51, 100, 960, 1990)),
        ({291: 0, 0: None}, (None, None, 0, 0)),
    ])

    # One quantity per buyer covers all grades. Only one buyer withdraws approval.
    trial(wholesale, stock, dispatch_book, (384, 416, 448, 480, 512, 544), [
        ({0: 101, 291: 300, 323: 300, 355: 300, 387: 10, 419: 20, 451: 1, 483: 1},
         (1000, 1100, 1240, 3250, 3450, 3730)),
        ({451: 0}, (3000, 3000, 3000, 3250, 3450, 3730)),
    ])


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    state = getstate()
    references = {"j-catering-board": catering_book, "j-dispatch-packs": dispatch_book}
    streams = {seed: cases(seed) for seed in (1, 2)}
    for seed, samples in streams.items():
        assert type(samples) is dict and list(samples) == list(references)
        for name, sample in samples.items():
            assert sample[0] != streams[3 - seed][name][0]
            print(seed, name, end=" ")
            replay(sample, references[name])
        assert samples == cases(seed)
    venue, wholesale = streams[1].values()
    fixtures(venue[2], wholesale[2])
    assert getstate() == state
    print("All nested queries, edit streams and price fixtures passed.")


if __name__ == "__main__":
    main()
