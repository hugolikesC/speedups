"""Estimate the time to review expense reports during a phased rollout.

Each month a clerk signs off once per office, opens each report and checks
each expense line. Offices submit equal numbers of reports, each with the
same number of lines. The plan adds offices, reports per office and lines
per report independently after each month. The answer is total seconds.
One month uses the initial volumes only. Zero months require no work.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    offices = rng.randint(1, 12)
    reports = rng.randint(3, 25)
    lines = rng.randint(2, 10)
    new_offices = rng.randint(1, 3)
    extra_reports = rng.randint(1, 5)
    extra_lines = rng.randint(1, 2)
    signoff_seconds = rng.randint(60, 180)
    open_seconds = rng.randint(10, 40)
    check_seconds = rng.randint(5, 30)
    return (n, offices, reports, lines, new_offices, extra_reports, extra_lines,
            signoff_seconds, open_seconds, check_seconds)


def total(n, offices, reports, lines, new_offices, extra_reports, extra_lines,
          signoff_seconds, open_seconds, check_seconds):
    seconds = 0
    for t in range(n):
        per_report = open_seconds + lines * check_seconds
        seconds += offices * (signoff_seconds + reports * per_report)
        offices += new_offices
        reports += extra_reports
        lines += extra_lines
    return seconds


def check(n, offices, reports, lines, new_offices, extra_reports, extra_lines,
          signoff_seconds, open_seconds, check_seconds):
    """Sum the three types of work separately using sums of powers of t."""
    s1 = n * (n - 1) // 2
    s2 = s1 * (2 * n - 1) // 3
    s3 = s1 * s1
    signoffs = n * offices + s1 * new_offices

    # The report count in month t is a + b*t + c*t*t, starting at t = 0.
    a = offices * reports
    b = offices * extra_reports + new_offices * reports
    c = new_offices * extra_reports
    openings = a * n + b * s1 + c * s2
    weighted = a * s1 + b * s2 + c * s3
    checks = lines * openings + extra_lines * weighted
    return signoffs * signoff_seconds + openings * open_seconds + checks * check_seconds
