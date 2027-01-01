"""Sum rack fitting costs by charging each tray removal to a suffix."""


def solve(n, a, b, d, c):
    # The rack generator has 3 <= -a <= 9, 0 <= b < d and n-1 <= d.
    # With k omitted trays the charge is c[0] - c[2]*k + c[5]*k*k.
    total = n * c[0]
    change = c[5] - c[2]
    second = 2 * c[5]
    step = -a
    last = n - 1
    limit = step * last

    # Removal k+1 applies exactly when step*x > b + k*d. Equality
    # keeps the tray. At most nine thresholds reach the final rack.
    threshold = b
    while threshold < limit:
        total += (last - threshold // step) * change
        change += second
        threshold += d
    return total
