"""Compare three ways to update a shop's order as prices and quantities change."""

import argparse
from functools import partial
from statistics import median
from time import perf_counter_ns

from speedups.nested import NestedQueries


def order(n, revisions):
    # Local packs contain six units. Wholesale packs contain ten. Prices are cents.
    unit = [65 + 29 * i % 130 for i in range(n)]
    local = tuple(6 * p for p in unit)
    wholesale = tuple(10 * (p - 8) for p in unit)
    quantities = tuple(8 + 11 * i % 20 for i in range(n))
    initial = local + wholesale + quantities + (0,) * n  # last block is rush flags

    def view(i):
        # Two panels ask for the same total. Preserve both answers.
        return (2*n + i, 3*n, 3*n + 1, 3*n + 2, 3*n + 2)

    steps = [({}, view(0))]
    for revision in range(revisions):
        cycle, i = divmod(revision, n)
        steps.extend([
            ({3*n + i: 1}, view(i)),  # rush orders must use local stock
            ({n + i: wholesale[i] - 15 - 5 * (cycle % 7)}, ()),  # silent price feed
            ({2*n + i: 10 * (1 + (cycle + i + 1) % 3)}, view(i)),
            ({3*n + i: 0}, view(i)),  # compare both suppliers again
        ])
    return initial, steps


def nested(make, initial, steps):
    n = len(initial) // 4
    lines = range(2*n, 3*n)

    def compute(q, read, ask):
        if q < n:
            return read(q) * ((read(2*n + q) + 5) // 6)
        if q < 2*n:
            return read(q) * ((read(n + q) + 9) // 10)
        if q < 3*n:
            i = q - 2*n
            local = ask(i)
            return local if read(3*n + i) else min(local, ask(n + i))
        if q == 3*n:
            return sum(map(ask, lines))
        if q == 3*n + 1:
            return 0 if ask(3*n) >= 50_000 else 1295
        return ask(3*n) + ask(3*n + 1)

    engine = make(initial, 3*n + 3, compute)
    return [engine.apply(edits, requests) for edits, requests in steps]


def direct(initial, steps, rolling=False):
    """Handwritten controls know each input affects just one line."""
    data = list(initial)
    n = len(data) // 4

    def price(i):
        units = data[2*n + i]
        local = ((units + 5) // 6) * data[i]
        if data[3*n + i]:
            return local
        bulk = ((units + 9) // 10) * data[n + i]
        return min(local, bulk)

    if rolling:
        lines = list(map(price, range(n)))
        subtotal = sum(lines)
    outputs = []
    for edits, requests in steps:
        for k, value in edits.items():
            data[k] = value
            if rolling:
                i = k % n
                new = price(i)
                subtotal += new - lines[i]
                lines[i] = new
        if not requests:
            outputs.append(())
            continue
        if not rolling:
            lines = list(map(price, range(n)))
            subtotal = sum(lines)
        delivery = 1295 if subtotal < 50_000 else 0
        total = subtotal + delivery
        outputs.append((lines[requests[0] - 2*n], subtotal, delivery, total, total))
    return outputs


def verify(name, rows, expected):
    if len(rows) != len(expected):
        raise AssertionError(f"{name} returned the wrong number of batches")
    for i, (got, want) in enumerate(zip(rows, expected)):
        if type(got) is not tuple or any(type(v) is not int for v in got) or got != want:
            raise AssertionError(f"{name}, batch {i}, expected {want!r}, got {got!r}")


def measure(methods, expected):
    # The correctness run warmed every method. Rotate which goes first.
    runs = {name: [] for name in methods}
    names = list(methods)
    for _ in range(2 * len(names)):
        for name in names:
            run = methods[name]
            start = perf_counter_ns()
            rows = run()
            elapsed = perf_counter_ns() - start
            runs[name].append(elapsed)
            verify(name, rows, expected)
            del rows
        names.append(names.pop(0))
    print(f"Median ms per complete order history, including setup ({2 * len(names)} runs)")
    for name, times in runs.items():
        print(f"  {name:22} {median(times) / 1_000_000:9.3f}")


def money(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=int, default=32, help="order lines, 1 to 1000")
    parser.add_argument("--revisions", type=int, default=12, help="four-edit cycles, 1 to 100")
    parser.add_argument("--binary", help="also run a trusted library built by speedups.fastqueries")
    parser.add_argument("--time", action="store_true", help="time warmed runs with fresh setup")
    args = parser.parse_args()
    if not 1 <= args.items <= 1000 or not 1 <= args.revisions <= 100:
        parser.error("choose 1 to 1000 items and 1 to 100 revisions")
    inputs = order(args.items, args.revisions)
    methods = {
        "Full recalculation": partial(direct, *inputs),
        "Updated subtotal": partial(direct, *inputs, rolling=True),
        "Checked Python": partial(nested, NestedQueries, *inputs),
    }
    if args.binary is not None:
        from speedups.fastqueries import load
        try:
            native = load(args.binary)
        except (ImportError, OSError, ValueError, RuntimeError) as error:
            parser.error(str(error))
        methods["Checked native"] = partial(nested, native, *inputs)

    expected = methods["Full recalculation"]()
    for name, run in list(methods.items())[1:]:
        verify(name, run(), expected)
    print(f"{args.items} items, {len(expected) - 1} edits, {args.revisions} silent price updates")
    print("First item from initial to rush, new quantity and normal delivery")
    print("  " + " -> ".join(money(row[0]) for row in expected[:5] if row))
    _, subtotal, delivery, total, _ = expected[-1]
    print(f"Final subtotal {money(subtotal)} + delivery {money(delivery)} = {money(total)}")
    print(f"All {sum(map(len, expected))} answers agree across {', '.join(methods)}.")
    if args.time:
        measure(methods, expected)


if __name__ == "__main__":
    main()
