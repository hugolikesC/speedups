"""Locate the first curing pulse reaching a requested dose and its signed excess."""


def solve(data, seed):
    target = 1 + seed % 65535
    dose = 0
    used = 0
    for x in data:
        if dose < target:
            dose += x
            used += 1
    return used, dose - target


def control(data, seed):
    needed = 1 + seed % 65535
    for used, pulse in enumerate(data, 1):
        needed -= pulse
        if needed <= 0:
            return used, -needed
    return len(data), -needed
