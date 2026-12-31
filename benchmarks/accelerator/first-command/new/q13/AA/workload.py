"""Total participant travel across a catalogue of shuttle stations."""

SOURCE = "sum(bay[1] * wave[0] * (bay[2] + bay[3] + 2 * wave[3] * (plan[1] * wave[1] + plan[2] * wave[2])) for plan in plans for bay in bays if bay[0] >= plan[0] for wave in waves)"


def direct(data):
    plans = data["plans"]
    bays = data["bays"]
    waves = data["waves"]
    return sum(bay[1] * wave[0] * (bay[2] + bay[3] + 2 * wave[3] * (plan[1] * wave[1] + plan[2] * wave[2])) for plan in plans for bay in bays if bay[0] >= plan[0] for wave in waves)


def generate(seed, n):
    state = (seed * 2654435761 + 2246822519) & 0xffffffff

    def pick(size):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * size) >> 32

    # Sample short, intermediate and long layouts. Common painted line
    # distances and standard court lengths occur more than once.
    targets = ((8, 10, 10, 12, 12), (14, 15, 15, 16, 18), (20, 20, 22, 25, 30))
    lengths = ((18, 20, 20, 22, 24), (25, 25, 28, 30, 35), (12, 14, 15, 15, 16))
    plans, bays, waves = [], [], []
    for i in range(n):
        near = (3, 4, 5, 5, 6, 7)[pick(6)]
        far = targets[i % 3][pick(5)]
        clearance = (2, 2, 3, 3, 4)[pick(5)]
        plans.append((far + clearance, near, far, clearance))

        depth = lengths[i % 3][pick(5)]
        lanes = (2, 3, 4, 4, 5, 6)[pick(6)]
        entrance = 3 + pick(18)
        exit_walk = 3 + pick(23)
        bays.append((depth, lanes, entrance, exit_walk))

        runners = 1 + pick(4)
        short_reps = 1 + pick(5)
        long_reps = 1 + pick(3)
        sets = (1, 1, 2, 2, 2, 3)[pick(6)]
        waves.append((runners, short_reps, long_reps, sets))

    # The three registers arrive in independent order.
    for rows in (plans, bays, waves):
        for i in range(n-1, 0, -1):
            j = pick(i+1)
            rows[i], rows[j] = rows[j], rows[i]
    return {"plans": tuple(plans), "bays": tuple(bays), "waves": tuple(waves)}
