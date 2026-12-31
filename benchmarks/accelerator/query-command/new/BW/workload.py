"""Estimate the mass of wet paint for outstanding watercolour palette orders."""

SOURCE = "sum(((job[1] - job[2]) * colour[1] + job[3]) * (colour[2] - colour[3]) for job in jobs for colour in colours if colour[0] == job[0])"


def direct(data):
    jobs = data["jobs"]
    colours = data["colours"]
    return sum(
        ((job[1] - job[2]) * colour[1] + job[3]) * (colour[2] - colour[3])
        for job in jobs
        for colour in colours
        if colour[0] == job[0]
    )


def generate(seed, n):
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state % limit

    codes = []
    colours = []
    code = 1000 + draw(9000)
    remaining = n
    while remaining:
        # Leave room for at least six colours in the next palette.
        if remaining < 12:
            size = remaining
        else:
            choices = [s for s in (6, 8, 10, 12, 12, 16, 18, 24) if s <= remaining - 6]
            size = choices[draw(len(choices))]
        code += 1 + draw(4)
        codes.append(code)
        for _ in range(size):
            copies = 2 if draw(8) == 0 else 1
            empty = 250 + draw(201)
            filled = empty + 1500 + draw(901)
            colours.append((code, copies, filled, empty))
        remaining -= size

    jobs = []
    for _ in range(n):
        # Earlier releases have had more time to attract repeat customers.
        palette = codes[min(draw(len(codes)), draw(len(codes)))]
        ordered = 1 + draw(48)
        packed = draw(min(ordered, 12)) if draw(3) == 0 else 0
        spares = 1 + draw(3) if draw(5) == 0 else 0
        jobs.append((palette, ordered, packed, spares))
    return {"jobs": tuple(jobs), "colours": tuple(colours)}
