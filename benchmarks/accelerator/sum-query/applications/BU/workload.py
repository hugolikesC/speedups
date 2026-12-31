"""Passenger waiting time when two trains use a platform in succession."""


SOURCE = "sum((lag[2] - turn[2] + turn[0]) * turn[3] * lag[3] * profile[3] * (coach[2] + coach[3]) for turn in changeovers for profile in manifests if profile[1] == turn[1] for coach in carriages if coach[0] == profile[0] for lag in releases if lag[2] > turn[2])"


def direct(data):
    changeovers = data["changeovers"]
    manifests = data["manifests"]
    carriages = data["carriages"]
    releases = data["releases"]
    return sum(
        (lag[2] - turn[2] + turn[0]) * turn[3] * lag[3] * profile[3] * (coach[2] + coach[3])
        for turn in changeovers
        for profile in manifests if profile[1] == turn[1]
        for coach in carriages if coach[0] == profile[0]
        for lag in releases if lag[2] > turn[2]
    )


def generate(seed, n):
    """Return a deterministic timetable and weighted load and delay observations."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    state = (seed * 747_796_405 + 2_891_336_453) & 0xFFFFFFFF

    def draw(stop):
        nonlocal state
        state = (69_069 * state + 1) & 0xFFFFFFFF
        return (state * stop) >> 32

    # Each service family has up to eight scheduled platform handovers.
    changeovers = []
    for i in range(n):
        reset = 15 * (1 + draw(3))
        slack = (45, 60, 90, 120, 150, 180, 210, 240)[draw(8)]
        changeovers.append((reset, i // 8, slack, 1 + draw(7)))

    manifests = []
    carriages = []
    for start in range(0, n, 4):
        ref = start // 4
        length = min(4, n - start)
        manifests.append((ref, start // 8, length, 1 + draw(10)))
        typical = 20 + draw(66)
        for position in range(length):
            people = typical + draw(21) - 10
            seated = min(people, 64)
            carriages.append((ref, position, seated, people - seated))

    # Sample short and long overruns separately. Long delays have less weight.
    releases = []
    for ref in range((n + 1) // 2):
        band = ref % 4
        base, steps, frequency = ((300, 15, 2), (120, 12, 5),
                                  (45, 5, 12), (0, 3, 30))[band]
        delay = base + 15 * draw(steps)
        releases.append((ref, band, delay, 1 + draw(frequency)))
    return {
        "changeovers": tuple(changeovers),
        "manifests": tuple(manifests),
        "carriages": tuple(carriages),
        "releases": tuple(releases),
    }
