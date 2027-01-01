"""Count paint changes using the single production rotation in the schedule."""


def total(n, initial, links, colours, clean_seconds):
    """Each batch occurs once before the first production batch repeats.

    The successor list drops the initial ID from the complete list of IDs
    and adds the first production ID. Its sum therefore identifies the end
    of the trials, even when there are none and the two IDs coincide.
    """
    size = len(links)
    batch = initial
    changes = 0
    if n >= size:
        entry = initial + sum(links) - size * (size - 1) // 2
        trials = 0
        while batch != entry:
            following = links[batch]
            changes += colours[batch] != colours[following]
            batch = following
            trials += 1

        # Counting every outgoing edge once includes the closing change.
        # Remove the trial edges to get the cost of one production rotation.
        all_changes = sum(shade != colours[dest] for shade, dest in zip(colours, links))
        rotations, n = divmod(n - trials, size - trials)
        changes += rotations * (all_changes - changes)

    # Either the whole short job or the partial rotation remains.
    for _ in range(n):
        following = links[batch]
        changes += colours[batch] != colours[following]
        batch = following
    return changes * clean_seconds
