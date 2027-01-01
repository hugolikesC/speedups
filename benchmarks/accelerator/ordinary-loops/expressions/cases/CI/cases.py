"""Check eager comprehensions, numeric result types and error ordering."""


def scheduled_cost(n, base, step):
    return sum(base + i * step for i in range(n))


def listed_cost(n, base, step):
    return sum([base + i * step for i in range(n)])


def interior_readings(n, base, step):
    return sum([base + i * step for i in range(n)][1:-1])


def extra_fees(n, free, fee):
    return sum([fee for i in range(n) if i >= free])


def count_due(n, first_due, carried):
    return sum([i >= first_due for i in range(n)], carried)


def shares_by_pool(amount, sizes):
    return sum([None if size is None else amount // size for size in sizes])


def streamed_shares(amount, sizes):
    return sum(None if size is None else amount // size for size in sizes)


def take_payments(stack, count):
    return sum([stack.pop() for _ in range(count)])


def inspect_batch(stack, ceiling):
    return all([stack.pop() <= ceiling for _ in range(len(stack))])


def cases():
    # The same progression written as a generator and as a list.
    yield scheduled_cost, (47, 13, 2), {}
    yield scheduled_cost, (13, 8), {"step": -2}
    yield listed_cost, (47, 13, 2), {}
    yield listed_cost, (13, 8), {"step": -2}
    yield listed_cost, (5, 2, -0.5), {}
    yield listed_cost, (0, 2.0, 1), {}
    yield listed_cost, (True, False, True), {}

    # Include or exclude the first floating fee, even when its value is zero.
    yield extra_fees, (8, 8, 0.0), {}
    yield extra_fees, (9, 8, 0.0), {}
    yield extra_fees, (22, 8), {"fee": 1.25}
    yield extra_fees, (22, 8, 3), {}

    # The initial balance can survive unchanged or participate in addition.
    yield count_due, (0, 3, False), {}
    yield count_due, (1, 3, False), {}
    yield count_due, (0, 1), {"carried": True}
    yield count_due, (4, 1, 0), {}
    yield count_due, (4, 1, 0.0), {}

    # Missing group sizes and empty pools fail at different stages.
    yield shares_by_pool, (120, [4, None, 0]), {}
    yield streamed_shares, (120, [4, None, 0]), {}
    yield shares_by_pool, (120, [2, 0, None]), {}
    yield shares_by_pool, (120, [3, None, 6]), {}
    yield shares_by_pool, (120, [3, 4.0, 6]), {}

    # Observe how much of each stack is consumed before a decision or error.
    yield take_payments, ([4, 3, 2.5, 1], 3), {}
    yield take_payments, ([4, 3, None, 1], 3), {}
    yield take_payments, ([4, 3, 2, 1], 0), {}
    yield inspect_batch, ([2, 4, 9], 5), {}
    yield inspect_batch, ([2, None, 9], 5), {}
    yield inspect_batch, ([2, 3, 4], 5), {}
    yield inspect_batch, ([],), {"ceiling": 5}

    # Drop the startup and shutdown readings before summing.
    yield interior_readings, (47, 13, 2), {}
    yield interior_readings, (2, 0.5, 1), {}
    yield interior_readings, (3, 0.5, 1), {}
