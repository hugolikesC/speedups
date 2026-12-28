"""True means the first four batches average fewer than one replacement per four booking positions, suggesting sparse ranking edits. False means denser edits or no sample. Later bulk revisions can overturn the early pattern."""


def group(payload):
    initial, frames = payload
    sample = frames[:4]
    edits = sum(len(batch) for batch in sample)
    return 4 * edits < len(initial) * len(sample)
