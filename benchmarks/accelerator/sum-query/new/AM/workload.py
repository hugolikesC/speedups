"""A synthetic balance study for two separate bays of a parcel carriage."""

SOURCE = "sum((car[2] + fore[2] - aft[2]) * (car[2] + fore[2] - aft[2]) * car[3] * fore[3] * aft[3] for car in carriages for fore in frontloads if fore[0] <= car[0] for aft in rearloads if car[1] >= aft[0])"


def direct(data):
    carriages = data["carriages"]
    frontloads = data["frontloads"]
    rearloads = data["rearloads"]
    return sum((car[2] + fore[2] - aft[2]) * (car[2] + fore[2] - aft[2])
               * car[3] * fore[3] * aft[3]
               for car in carriages
               for fore in frontloads if fore[0] <= car[0]
               for aft in rearloads if car[1] >= aft[0])


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected n from 1 to 8192")
    # Specify the 32-bit stream so that the sampling order is portable.
    mask = (1 << 32) - 1
    state = 1 + ((seed ^ 0xA782C125) % mask)

    def pick(stop):
        nonlocal state
        state ^= (state << 13) & mask
        state ^= state >> 17
        state ^= (state << 5) & mask
        return (state * stop) >> 32

    fleet = []
    for _ in range((n + 5) // 6):
        nominal = 50 * (18 + pick(11))
        # A fixed cabinet on one end takes up part of that bay's allowance.
        shift = 50 * (pick(5) - 2)
        bias = 200 * shift + 500 * (pick(17) - 8)
        fleet.append((nominal - shift, nominal + shift, bias, 1 + pick(6)))

    def lots(size):
        # Each survey round samples eight gross mass bands in 50 kg steps.
        bands = (8, 14, 18, 20, 22, 24, 26, 30)
        rows = []
        for i in range(size):
            kg = 50 * (bands[i % 8] + pick(3))
            arm = 5 * (48 + pick(61))
            rows.append((kg, arm, kg * arm, 1 + pick(20)))
        return tuple(rows)

    return {"carriages": tuple(fleet), "frontloads": lots(n),
            "rearloads": lots((3 * n + 3) // 4)}
