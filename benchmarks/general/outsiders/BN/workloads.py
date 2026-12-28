"""Deterministic snapshot selection for batches of simulation steps."""

from math import gcd
from random import Random


def label():
    return (
        "Select simulation snapshots under a staged recording policy",
        "Select simulation snapshots with the rate adjusted after each step",
    )


def cases(seed):
    draw = Random(seed).random

    def below(n):
        return int(draw() * n)

    def blocks(trace):
        return tuple(bytes(trace[i:i + 32]) for i in range(0, len(trace), 32))

    staged, adaptive = [], []
    for _ in range(8):
        carry = below(100)
        fixed = bytearray()
        variable = bytearray()
        for segment in range(3):
            if segment:
                # No snapshots while the solver rebuilds its mesh.
                gap = bytes(4 + below(9))
                fixed.extend(gap)
                variable.extend(gap)
            burst = 15 + below(26), (50, 75, 100)[below(3)]
            steady = 68 + below(49), (5, 10, 15, 20, 25)[below(5)]
            for length, rate in (burst, steady):
                fixed.extend(bytes((rate,)) * length)
                adjustment = 0
                for _ in range(length):
                    adjustment = max(-8, min(8, adjustment + below(7) - 3))
                    variable.append(max(1, min(100, rate + adjustment)))
        staged.append((carry, blocks(fixed)))
        adaptive.append((carry, blocks(variable)))
    return {
        "ordinary": ("dither", 100, tuple(staged)),
        "adverse": ("dither", 100, tuple(adaptive)),
    }


def _cycle(quantum, rate):
    """Index the phases of the repeating mask for one positive rate."""
    unit = gcd(quantum, rate)
    size = quantum // unit
    step = rate // unit
    offsets = [0] * size
    mask = bytearray(size)
    state = 0
    for i in range(size):
        offsets[state] = i
        state += step
        if state >= size:
            state -= size
            mask[i] = 255
    return unit, tuple(offsets), bytes(mask)


def special(payload):
    """Expand constant-rate blocks by phase. Stream mixed blocks directly."""
    operation, quantum, jobs = payload
    if operation != "dither":
        raise ValueError(operation)
    cycles = {}
    answers = []
    for carry, pages in jobs:
        mask = bytearray()
        for page in pages:
            if not page:
                continue
            rate = page[0]
            length = len(page)
            if length < 8 or page[-1] != rate or page.count(rate) != length:
                for amount in page:
                    if amount == 0:
                        carry = 0
                    else:
                        carry += amount
                    if carry >= quantum:
                        carry -= quantum
                        mask.append(255)
                    else:
                        mask.append(0)
            elif rate == 0:
                mask.extend(bytes(length))
                carry = 0
            elif rate == quantum:
                mask.extend(b"\xff" * length)
            else:
                cycle = cycles.get(rate)
                if cycle is None:
                    cycle = cycles[rate] = _cycle(quantum, rate)
                unit, offsets, pattern = cycle
                start = offsets[carry // unit]
                stop = start + length
                copies = (stop + len(pattern) - 1) // len(pattern)
                mask.extend((pattern * copies)[start:stop])
                carry = (carry + length * rate) % quantum
        answers.append((carry, bytes(mask)))
    return tuple(answers)
