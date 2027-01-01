"""Price shuttle trips by adding the unused seats to the exact rider count."""

from math import gcd


def total(n, first_group, growth, trip_cents):
    seats = 12
    riders = n * (2 * first_group + (n - 1) * growth) // 2

    # For a group of size r, (-r) % seats counts empty seats on its last
    # van, including zero for an empty group or an exact number of loads.
    # In one period these counts visit each residue spaced by stride once.
    # Zero growth gives a period of one.
    stride = gcd(seats, growth)
    period = seats // stride
    cycles, tail = divmod(n, period)
    least = (-first_group) % stride
    greatest = least + seats - stride
    unused = cycles * (period * (least + greatest) // 2)

    # Each full period returns to the starting phase. At most 11 remain.
    for offset in range(tail):
        unused += (-first_group - offset * growth) % seats

    trips = (riders + unused) // seats
    return trips * trip_cents
