"""Advance the left edge and alternating faces of a masonry course."""


def advance(state, ticks):
    offset, face, following, joint = state
    pairs, extra = divmod(ticks, 2)
    offset += pairs * (face + following + 2 * joint)
    if extra:
        return offset + face + joint, following, face, joint
    return offset, face, following, joint
