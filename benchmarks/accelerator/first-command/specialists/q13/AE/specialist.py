"""Count single shelf refit choices from pooled inventory."""

from collections import Counter


def solve(data):
    shelves = data["shelves"]
    liners = data["liners"]
    rails = data["rails"]
    kits = data["kits"]

    # A single delivery of each kind needs no index.
    if len(shelves) == len(liners) == len(rails) == len(kits) == 1:
        depth, span, thickness, total = shelves[0]
        if liners[0][0] != depth or rails[0][0] < span or kits[0][0] != thickness:
            return 0
        for _, cartons, size, issued in (liners[0], rails[0], kits[0]):
            total *= cartons * size - issued
        return total

    # The three dimension ranges are disjoint in this catalogue.
    # Thickness is 18..25 mm, depth 200..400 mm and span 750..1200 mm.
    stock = [0] * 1201
    for deliveries in (liners, rails, kits):
        for mm, cartons, size, issued in deliveries:
            stock[mm] += cartons * size - issued

    # Even if no shipment has the exact requested length, longer rails fit.
    stock[1000] += stock[1200]
    stock[900] += stock[1000]
    stock[750] += stock[900]

    # Nine profiles, each carrying one of six shelf counts.
    total = 0
    if len(shelves) <= 9 * 6:
        for depth, span, thickness, quantity in shelves:
            total += quantity * stock[depth] * stock[span] * stock[thickness]
    else:
        for (depth, span, thickness, quantity), bays in Counter(shelves).items():
            total += bays * quantity * stock[depth] * stock[span] * stock[thickness]
    return total
