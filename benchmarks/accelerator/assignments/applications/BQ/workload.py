"""Locate alternating long and short block faces along a masonry course."""

from random import Random


NAMES = ("offset_mm", "face_mm", "next_face_mm", "joint_mm")
SOURCE = """offset_mm += face_mm + joint_mm
face_mm, next_face_mm = next_face_mm, face_mm"""


def generate(seed):
    rng = Random(seed)
    offset_mm = rng.randint(-25000, 25000)
    joint_mm = rng.randint(8, 15)
    short_mm = rng.randrange(90, 141, 5)
    long_mm = 2 * short_mm + joint_mm
    if rng.randrange(2):
        return offset_mm, long_mm, short_mm, joint_mm
    return offset_mm, short_mm, long_mm, joint_mm


def direct(state, ticks):
    offset_mm, face_mm, next_face_mm, joint_mm = state
    for _ in range(ticks):
        offset_mm += face_mm + joint_mm
        face_mm, next_face_mm = next_face_mm, face_mm
    return offset_mm, face_mm, next_face_mm, joint_mm
