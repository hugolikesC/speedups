"""Check when a generator reaches a division, skips it or consumes a reading."""


def invoice(count, base, step):
    return sum(base + step * order for order in range(count))


def window_ticks(stop, start, width):
    return sum(tick for tick in range(stop)
               if tick >= start if (tick - start) // width < 3)


def window_ticks_divide_first(stop, start, width):
    return sum(tick for tick in range(stop)
               if (tick - start) // width < 3 if tick >= start)


def sample_blocks(stop, warmup, limit, stride):
    # Only the body divides, and both filters must pass.
    return sum((tick - warmup) // stride for tick in range(stop)
               if tick >= warmup if tick < limit)


def small_orders(stop, allowance, pack):
    return sum(units for units in range(stop)
               if units <= allowance or (units - allowance) // pack < 2)


def full_crates(stop, start, size, minimum):
    return sum(items // size for items in range(stop)
               if items >= start if size > 0 and items // size >= minimum)


def feasible_loads(days, sizes, daily_limit):
    # A zero-day schedule skips the entire inner range.
    return sum(load for remaining in range(days) if remaining > 0
               for load in range(sizes) if load // remaining <= daily_limit)


def batch_sizes(stop, first, capacities):
    # Consume a capacity only when the corresponding batch is reached.
    return sum(batch for batch in range(stop)
               if batch >= first if batch // capacities.pop(0) >= 1)


def cases():
    yield invoice, (0, 17, -2), {}
    yield invoice, (27, 17, -2), {}

    # Moving the cutoff by one tick can expose the zero divisor.
    for fn in (window_ticks, window_ticks_divide_first):
        yield fn, (0, 0, 0), {}
        yield fn, (12, 12, 0), {}
        yield fn, (12, 11), {"width": 0}
        yield fn, (24, 6, 4), {}

    yield sample_blocks, (18, 18, 19, 0), {}
    yield sample_blocks, (18, 6, 6, 0), {}
    yield sample_blocks, (18, 6, 7, 0), {}
    yield sample_blocks, (18, 6, 15, 3), {}

    yield small_orders, (9, 8, 0), {}
    yield small_orders, (9, 7, 0), {}
    yield small_orders, (26, 4, 5), {}
    yield full_crates, (18, 1, 0, 2), {}
    yield full_crates, (18, 1, 3, 2), {}
    yield feasible_loads, (1, 19, 2), {}
    yield feasible_loads, (13, 0, 4), {}
    yield feasible_loads, (13, 17, 4), {}

    yield batch_sizes, (5, 5, [0]), {}
    yield batch_sizes, (5, 2, [3, 1, 4, 0]), {}
    yield batch_sizes, (5, 2, [3, 0, 4]), {}
