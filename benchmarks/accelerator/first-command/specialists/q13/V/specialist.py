"""Count individual cake and carton choices in the standard size ranges."""


def solve(data):
    bakes = data["bakes"]
    cartons = data["cartons"]
    if not bakes or not cartons:
        return 0

    # Direct millimetre indices avoid converting each lot to a size code.
    cakes = [0] * 91
    boxes = [0] * 96
    for height, trays, per_tray, rejects in bakes:
        cakes[height] += trays * per_tray - rejects
    for depth, sleeves, per_sleeve, damaged in cartons:
        boxes[depth] += sleeves * per_sleeve - damaged

    # The next smaller size is the tallest cake that clears this lid.
    eligible = choices = 0
    for depth in range(55, 96, 5):
        eligible += cakes[depth - 5]
        choices += eligible * boxes[depth]
    return choices
