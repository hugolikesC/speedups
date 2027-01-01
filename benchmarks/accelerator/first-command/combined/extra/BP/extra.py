"""Long-lens rental quotes and nightly archive checks for a wildlife photo desk."""

from random import Random as _Random


def _rental(seed):
    rng = _Random(seed)
    daily = 100 * rng.randint(36, 85)
    discount = 25 * rng.randint(3, 8)
    cap = rng.randint(4, 10)
    first = rng.randint(1, 6)
    last = first + rng.randint(3, 9)
    premium = 100 * rng.randint(5, 14)
    return daily, discount, cap, first, last, premium


def curve(seed, n):
    """Quote n days in cents with a capped discount and a migration surcharge."""
    daily, discount, cap, first, last, premium = _rental(seed)
    sliding = ("-", daily, ("*", discount, "x"))
    rent = ("if", "<", 0, 1, -cap, sliding, daily - cap * discount)
    # Both boundary days are in the peak window.
    peak = ("if", "<=", 1, -first - last, first * last, premium, 0)
    return n, ("+", rent, peak)


def curve_direct(seed, n):
    """Add one daily invoice line at a time."""
    daily, discount, cap, first, last, premium = _rental(seed)
    total = 0
    for day in range(n):
        total += daily - discount * min(day, cap)
        if first <= day <= last:
            total += premium
    return total


def _archive(seed):
    rng = _Random(seed)
    batch = rng.randint(16, 72) * rng.randint(120, 360)  # MiB per daily shoot
    carry = rng.randint(0, 4096)
    capacity = 1024 * rng.choice((32, 64, 128))
    read = rng.randint(6, 12)  # milliseconds per MiB
    mount = rng.randint(1800, 4600)  # milliseconds per card
    return batch, carry, capacity, read, mount


def rounded(seed, n):
    """Budget milliseconds to reread the growing field archive each night."""
    batch, carry, capacity, read, mount = _archive(seed)
    first = carry + batch
    # Images are packed sequentially. A partially filled card also needs mounting.
    costs = (read * first, read * batch, mount, 0, 0, 0, 0, 0, 0, 0)
    return n, batch, first + capacity - 1, capacity, costs


def rounded_direct(seed, n):
    """Add each shoot before checking all occupied cards."""
    batch, stored, capacity, read, mount = _archive(seed)
    total = 0
    for _ in range(n):
        stored += batch
        full, remainder = divmod(stored, capacity)
        total += read * stored + mount * (full + (remainder != 0))
    return total
