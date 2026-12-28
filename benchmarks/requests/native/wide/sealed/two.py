"""Cheapest shipping charge to each region for one available unit."""
from random import Random

PRODUCTS = 512
LANES = PRODUCTS * 17
OPEN = LANES + 64


def compute(q, read, ask):
    item, slot = divmod(q, 17)
    start = item * 17
    if slot < 8:
        if not read(OPEN) & (1 << slot):
            return 0
        return max(0, read(start + slot) - read(start + 8 + slot))
    if slot == 8:
        allowed = read(start + 16)
        mask = 0
        for depot in range(8):
            if allowed & (1 << depot) and ask(start + depot):
                mask |= 1 << depot
        return mask
    sources = ask(start + 8)
    best = None
    for depot in range(8):
        if sources & (1 << depot):
            fee = read(LANES + 8 * (slot - 9) + depot)
            if fee is not None and (best is None or fee < best):
                best = fee
    return best


class _Shipping:
    def __init__(self, initial):
        self.data = list(initial)
        self.stock = [None] * PRODUCTS
        self.rates = [None] * 8

    def apply(self, edits, requests):
        data, stock, rates = self.data, self.stock, self.rates
        for i, value in edits.items():
            if data[i] == value:
                continue
            data[i] = value
            if i < LANES:
                item, slot = divmod(i, 17)
                if slot < 16 and stock[item] is not None:
                    depot = slot % 8
                    p = 17 * item + depot
                    if data[p] > data[p + 8]:
                        stock[item] |= 1 << depot
                    else:
                        stock[item] &= ~(1 << depot)
            elif i < OPEN:
                rates[(i - LANES) // 8] = None
        result = []
        active = data[OPEN]
        for q in requests:
            item, slot = divmod(q, 17)
            start = q - slot
            if slot < 8:
                qty = data[q] - data[q + 8] if active & (1 << slot) else 0
                result.append(qty if qty > 0 else 0)
                continue
            mask = stock[item]
            if mask is None:
                mask = 0
                for j in range(8):
                    if data[start + j] > data[start + j + 8]:
                        mask |= 1 << j
                stock[item] = mask
            mask &= active & data[start + 16]
            if slot == 8:
                result.append(mask)
                continue
            region = slot - 9
            table = rates[region]
            if table is None:
                table = rates[region] = [...] * 256
            fee = table[mask]
            if fee is ...:
                # Different products can have the same set of available depots.
                fee = None
                remaining = mask
                base = LANES + 8 * region
                while remaining:
                    high = remaining.bit_length() - 1
                    candidate = data[base + high]
                    if candidate is not None and (fee is None or candidate < fee):
                        fee = candidate
                    remaining ^= 1 << high
                table[mask] = fee
            result.append(fee)
        return tuple(result)


def special(initial, count, compute):
    return _Shipping(initial)


def cases(seed: int):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def lane(i):
        return 225 + 85 * abs(i // 8 - i % 8) + pick(45) if pick(9) else None

    data = []
    for _ in range(PRODUCTS):
        units = [pick(28) if pick(3) else 0 for _ in range(8)]
        data.extend(units)
        data.extend(pick(k + 1) for k in units)
        data.append(255 if pick(3) else pick(256))
    data.extend(lane(i) for i in range(64))
    data.append(255)

    frames = []
    offset = pick(16)
    for t in range(112):
        start = 32 * ((t // 3 + offset) % 16)
        edits = {}
        for _ in range(12 + pick(24)):
            item = start + pick(32) if pick(2) else pick(PRODUCTS)
            depot = pick(8)
            if pick(3):
                edits[item * 17 + 8 + depot] = pick(14)
            else:
                edits[item * 17 + depot] = pick(28)
        if t % 7 == 3:
            i = pick(64)
            edits[LANES + i] = lane(i)
        if t % 13 == 4:
            edits[OPEN] = 255 ^ (1 << pick(8))
        if t % 13 == 10:
            edits[OPEN] = 255
        if t % 5 == 0:
            edits[(start + pick(32)) * 17 + 16] = pick(256)
        first = pick(8)
        regions = [(first + j) % 8 for j in range(2 + pick(4))]
        page = [17 * item + 9 + r for r in regions for item in range(start, start + 32)]
        for _ in range(3):
            base = 17 * (start + pick(32))
            page.extend((base + 8, base + pick(8), base + 9 + first))
        frames.append((edits, () if t % 27 == 1 else tuple(page)))
    return {"delivery-quotes": (tuple(data), LANES, compute, frames)}
