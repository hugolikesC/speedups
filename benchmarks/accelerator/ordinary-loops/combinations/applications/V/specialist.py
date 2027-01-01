"""Sum the monthly review times by pairing months around the midpoint.

For month t let z = 2*t - (n - 1). The month opposite it has coordinate
-z, so the linear and cubic terms cancel. The sum of z squared over this
sequence is n*(n**2 - 1)/3. Doubling the three linear factors keeps the
midpoint integral even when it falls halfway between two months.
"""


def total(n, offices, reports, lines, new_offices, extra_reports, extra_lines,
          signoff_seconds, open_seconds, check_seconds):
    if n < 2:
        per_report = open_seconds + lines * check_seconds
        return n * offices * (signoff_seconds + reports * per_report)

    # Twice each quantity at the midpoint, and the increase in review
    # seconds per report from one month to the next.
    span = n - 1
    sites = 2 * offices + span * new_offices
    forms = 2 * reports + span * extra_reports
    seconds = 2 * open_seconds + (2 * lines + span * extra_lines) * check_seconds
    increase = extra_lines * check_seconds

    # Eight times the monthly cost is the product of the doubled
    # office count and the quadrupled cost per office. Keep even powers.
    constant = sites * (4 * signoff_seconds + forms * seconds)
    quadratic = sites * extra_reports * increase + new_offices * (
        forms * increase + extra_reports * seconds
    )
    return n * (3 * constant + (n * n - 1) * quadratic) // 24
