"""Price trail drainage trips across independent jobs, crews and tool kits."""


SOURCE = "sum((crew[2] + crew[3]) * (2 * job[0] * (crew[0] + kit[2]) + job[1] * crew[1] + kit[0] + job[2] * kit[1]) + job[3] + job[2] * kit[3] for job in jobs for crew in crews for kit in kits)"


def direct(data):
    jobs = data["jobs"]
    crews = data["crews"]
    kits = data["kits"]
    return sum(
        (crew[2] + crew[3]) * (
            2 * job[0] * (crew[0] + kit[2]) + job[1] * crew[1] + kit[0] + job[2] * kit[1]
        ) + job[3] + job[2] * kit[3]
        for job in jobs for crew in crews for kit in kits
    )


def _job(draw):
    # One-way half-kilometres, total 50 m climbs, drains, road cost in cents.
    distance = 1 + draw(9)
    road_km = 3 + draw(40)
    return distance, draw(distance + 1), 1 + draw(5), 2 * road_km * 55


def _crew(draw):
    # Minutes per walking unit, extra minutes per climb and two wage rates.
    assistant = 32 + draw(19)
    return 6 + draw(4), 3 + draw(4), assistant + 5 + draw(18), assistant


def _kit(draw):
    # Heavier tools reduce clearing time and increase carrying and supply costs.
    load = draw(3)
    handling = 5 + 5 * load + draw(5)
    clearing = 24 - 6 * load + draw(6)
    return handling, clearing, load, 80 + 120 * load + draw(81)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    # Fixed integer recurrence keeps the draws independent of library versions.
    state = (seed * 2654435761) & 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (limit * state) >> 32

    return {
        "jobs": tuple(_job(draw) for _ in range(n)),
        "crews": tuple(_crew(draw) for _ in range((n + 3) // 4)),
        "kits": tuple(_kit(draw) for _ in range((n + 7) // 8)),
    }
