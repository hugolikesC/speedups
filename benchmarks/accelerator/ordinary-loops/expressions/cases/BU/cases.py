"""Check when a generator reads a bound that also occurs in its body."""


def storage_fees(days, rate=3):
    return sum((days - arrival) * rate for arrival in range(days))


def remaining_minutes(start, closing, spacing):
    return sum(closing - minute for minute in range(start, closing, spacing))


def corrected_run(count, extra):
    original = count
    count = original + extra
    return sum(count - position for position in range(count))


def extended_deadline(deadline, extension):
    # The schedule already exists when the deadline changes.
    original = deadline
    waits = (deadline - day for day in range(deadline))
    deadline = original + extension
    return sum(waits)


def open_slots(slots, reserved):
    available = slots
    numbers = (slot + 1 for slot in range(available) if slot < available)
    available = slots - reserved
    return sum(numbers)


def repack(items, damaged):
    # An empty batch never reads the replacement divisor.
    capacity = items
    bins = (index // capacity for index in range(capacity))
    capacity = items - damaged
    return sum(bins)


def resized_panel(side, new_width):
    # Only the outer range is created before the resize.
    width = side
    offsets = (row * width + col for row in range(width) for col in range(width))
    width = new_width
    return sum(offsets)


def revised_estimate(days, revision, history):
    # Record the first estimate before changing the remaining ones.
    original = days
    estimates = (days - day for day in range(days))
    first = next(estimates, 0)
    history.append(first)
    days = original + revision
    return first + sum(estimates)


def queue_cost(jobs, price):
    return sum((jobs := jobs - 1) * price for _ in range(jobs))


def cases():
    yield storage_fees, (23,), {}
    yield storage_fees, (), {"days": 0, "rate": 7}
    yield storage_fees, (8,), {"rate": 1.5}
    yield remaining_minutes, (11, 59, 7), {}
    yield remaining_minutes, (19, -3, -4), {}
    yield remaining_minutes, (0, 8, 0), {}
    yield corrected_run, (7, 3), {}
    yield corrected_run, (4, -6), {}
    yield extended_deadline, (7, 3), {}
    yield extended_deadline, (4, -6), {}
    yield extended_deadline, (12,), {"extension": 0.5}
    yield open_slots, (12, 5), {}
    yield open_slots, (8, -2), {}
    yield open_slots, (9, 9), {}
    yield repack, (11, 7), {}
    yield repack, (4, 4), {}
    yield repack, (0, 0), {}
    yield resized_panel, (5, 3), {}
    yield resized_panel, (3, 11), {}
    yield resized_panel, (0, 1.5), {}
    yield resized_panel, (2, 1.5), {}
    yield revised_estimate, (6, 3, []), {}
    yield revised_estimate, (1, 8), {"history": [12]}
    yield revised_estimate, (5, None, []), {}
    yield queue_cost, (9, 4), {}
    yield queue_cost, (0, 4), {}
