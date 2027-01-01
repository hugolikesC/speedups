"""Measure net displacement and total microfilm travel from held shuttle commands."""


def solve(data, seed):
    speed = 1 if seed % 2 else -1
    position = 0
    travel = 0
    for x in data:
        if x == 70:
            speed = 1
        elif x == 66:
            speed = -1
        elif x == 80:
            speed = 0
        elif x == 87:
            speed = 8
        position += speed
        travel += -speed if speed < 0 else speed
    return position, travel


def control(data, seed):
    import re
    rates = {70: 1, 66: -1, 80: 0, 87: 8}
    rate = 1 if seed & 1 else -1
    start = net = distance = 0
    for match in re.finditer(rb"[FBPW]", data):
        end = match.start()
        movement = (end - start) * rate
        net += movement
        distance += abs(movement)
        start = end
        rate = rates[data[start]]
    movement = (len(data) - start) * rate
    return net + movement, distance + abs(movement)
