"""Exact press rental cost in cents, using the hours billed at each rate."""


def total(n, hours, training, regular, supervised, wear):
    """Round training up to a whole shift and pair opposite shifts for wear."""
    worked = n * hours
    if worked <= training:
        rent = worked * supervised
    else:
        # A shift starting exactly at the boundary pays the regular rate.
        boundary = training + (-training) % hours
        rent = boundary * supervised + (worked - boundary) * regular

    # The first and last shifts start at 0 and worked - hours. Each pair
    # counted inward has that same sum, so the mean start is half of it.
    # Multiply before dividing to keep odd shift counts exact.
    allowance = worked * (worked - hours) * wear // 2
    return 5_850_000 + rent + allowance
