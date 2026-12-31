"""Count assignments of workshop stock to a two-lane wooden race set."""

SOURCE = "sum(ramp[3] * gate[1] * (car[1] - car[2]) * (car[1] - car[2] - 1) * (box[1] - box[2]) for ramp in ramps for gate in gates if gate[0] == ramp[0] for car in cars if car[0] < ramp[1] for box in boxes if box[0] >= ramp[2])"


def direct(data):
    ramps = data["ramps"]
    gates = data["gates"]
    cars = data["cars"]
    boxes = data["boxes"]
    return sum(ramp[3] * gate[1] * (car[1] - car[2]) * (car[1] - car[2] - 1) * (box[1] - box[2]) for ramp in ramps for gate in gates if gate[0] == ramp[0] for car in cars if car[0] < ramp[1] for box in boxes if box[0] >= ramp[2])


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 deliveries")

    state = seed % 2147483646 + 1

    def draw(stop):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * stop // 2147483647

    # The two middle sizes account for most deliveries.
    styles = (0, 1, 1, 1, 2, 2, 3)
    ramps, gates, cars, boxes = [], [], [], []
    for delivery in range(1, n + 1):
        style = styles[draw(len(styles))]
        mount = 11 + style
        lane = 36 + 4 * style
        folded = 420 + 50 * style + 20 * draw(4)
        ramps.append((mount, lane, folded, 1 + draw(10)))
        gates.append((mount, 1 + draw(12), 1 + draw(4), delivery))

        # The wheels must clear the lane walls. A snug box is acceptable.
        width = lane - 2 - 2 * draw(2)
        inside = folded + 10 * draw(3)
        cars.append((width, 6 + draw(25), draw(5), delivery))
        boxes.append((inside, 3 + draw(15), draw(3), delivery))

    return {
        "ramps": tuple(ramps),
        "gates": tuple(gates),
        "cars": tuple(cars),
        "boxes": tuple(boxes),
    }
