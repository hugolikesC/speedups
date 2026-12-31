"""Count printed insert area for a season of shelf displays."""


SOURCE = "sum((section[0] * section[1] - section[3]) * insert[0] * insert[1] * insert[2] for section in sections for insert in inserts if insert[3] == section[2])"


def direct(data):
    sections = data["sections"]
    inserts = data["inserts"]
    return sum((section[0] * section[1] - section[3]) * insert[0] * insert[1] * insert[2] for section in sections for insert in inserts if insert[3] == section[2])


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows per table")
    state = 1 + seed % 2147483646

    def choose(size):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * size // 2147483647

    # Rail profile code and clear insert height in millimetres.
    profiles = ((101, 25), (238, 32), (421, 38), (804, 42), (2154, 50), (6107, 60))
    mix = (0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 5)
    sections = []
    installed = []
    for _ in range(n):
        profile = profiles[mix[choose(len(mix))]]
        bays = 1 + choose(12)
        rails = 3 + choose(6)
        blocked = 0 if choose(4) else 1 + choose(min(3, bays * rails - 1))
        sections.append((bays, rails, profile[0], blocked))
        installed.append(profile)

    # A promotion targets an installed profile, sampled by section.
    # Every section carrying that profile participates in the changeover.
    widths = (90, 100, 120, 150, 180, 210, 250, 300)
    inserts = []
    for _ in range(n):
        code, height = installed[choose(n)]
        width = widths[choose(len(widths))]
        copies = 1 + choose(min(5, 900 // width))
        inserts.append((width, height, copies, code))
    return {"sections": tuple(sections), "inserts": tuple(inserts)}
