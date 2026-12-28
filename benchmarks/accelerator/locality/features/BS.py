"""True means fewer than one record edit per four queued shots across the first
three revisions after the initial plan, or as many as are available. False
means denser edits or no revisions. A single layer edit can affect every shot.
"""


def group(payload):
    edits = queued = 0
    for layers, scenes, shots, queue in payload[1][1:4]:
        edits += len(layers) + len(scenes) + len(shots)
        queued += len(queue)
    return 4 * edits < queued
