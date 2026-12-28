"""Ordered byte maps under point edits. Every answer is a complete snapshot."""

from functools import reduce
from math import isqrt
from random import Random


def label():
    return (
        "Robot endpoints from every starting tile after route corrections",
        "Closing stock for every opening balance after order revisions",
        "Indexed sprite previews while editing a palette swap history",
        "One archived sprite rendering with no further edits",
    )


def _unchanged(table):
    return table


def _compile(kind, context):
    # The catalog is raw application data. Build its maps anew for each job.
    if kind == "route":
        board = context
        moves = []
        for shift in (-16, 16, -1, 1):
            row = bytearray(range(256))
            for i in range(256):
                if abs(shift) == 16:
                    j = (i + shift) % 256
                else:
                    j = (i // 16) * 16 + (i + shift) % 16
                if not board[i] and not board[j]:
                    row[i] = j
            moves.append(bytes(row))
        return moves, _unchanged

    if kind == "stock":
        domain = bytes(range(256))
        moves = []
        for amount in context:
            if amount >= 0:
                # Deliveries fill to capacity.
                moves.append(domain[amount:] + b"\xff" * amount)
            else:
                # Ship only complete orders. A shortfall leaves stock intact.
                moves.append(domain[:-amount] + domain[:amount])
        return moves, _unchanged

    if kind == "sprite":
        pixels, pairs = context
        return [bytes.maketrans(pair, pair[::-1]) for pair in pairs], pixels.translate
    raise ValueError("unknown application")


def _whole(payload, compose):
    kind, context, program, edits = payload
    catalog, render = _compile(kind, context)
    steps = [catalog[x] for x in program]
    root = reduce(compose, steps)
    answers = [render(root)]
    for index, action in edits:
        new = catalog[action]
        if steps[index] != new:
            steps[index] = new
            root = reduce(compose, steps)
        answers.append(render(root))
    return tuple(answers)


def _blocks(payload, compose):
    kind, context, program, edits = payload
    catalog, render = _compile(kind, context)
    width = isqrt(len(program))
    blocks = [[catalog[x] for x in program[i:i + width]]
              for i in range(0, len(program), width)]
    summaries = [reduce(compose, block) for block in blocks]
    root = reduce(compose, summaries)
    answers = [render(root)]
    for index, action in edits:
        block_id, offset = divmod(index, width)
        block = blocks[block_id]
        new = catalog[action]
        if block[offset] != new:
            block[offset] = new
            summary = reduce(compose, block)
            if summaries[block_id] != summary:
                summaries[block_id] = summary
                root = reduce(compose, summaries)
        answers.append(render(root))
    return tuple(answers)


def _tree(payload, compose):
    kind, context, program, edits = payload
    catalog, render = _compile(kind, context)
    row = [catalog[x] for x in program]
    levels = []
    while len(row) > 1:
        if len(row) % 2:
            row.append(bytes(range(256)))
        levels.append(row)
        pairs = iter(row)
        row = [compose(a, b) for a, b in zip(pairs, pairs)]
    root = row[0]
    answers = [render(root)]
    for index, action in edits:
        replacement = catalog[action]
        for level in levels:
            if replacement == level[index]:
                break
            level[index] = replacement
            left = index & ~1
            replacement = compose(level[left], level[left + 1])
            index >>= 1
        else:
            root = replacement
        answers.append(render(root))
    return tuple(answers)


def direct(payload):
    return _whole(payload, bytes.translate)


def strong(payload):
    if len(payload[2]) <= 8:
        return direct(payload)
    return _blocks(payload, bytes.translate)


def optimized(payload):
    if len(payload[2]) <= 8:
        return direct(payload)
    return _tree(payload, bytes.translate)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def job(kind, context, choices, size, revisions):
        program = bytes(pick(choices) for _ in range(size))
        edits = tuple((pick(size), pick(choices)) for _ in range(revisions))
        return kind, context, program, edits

    board = bytearray(256)
    for band in range(4):
        board[64 * band + pick(64)] = 1
    amounts = (-1, 1, -2, 2, -3, 3, -4, 4)

    def sprite(size, revisions):
        pixels = bytes(pick(256) for _ in range(32 * 32))
        pairs = []
        for _ in range(128):
            a = pick(256)
            pairs.append(bytes((a, (a + 1 + pick(255)) % 256)))
        return job("sprite", (pixels, tuple(pairs)), len(pairs), size, revisions)

    return {
        "first": job("route", bytes(board), 4, 1024, 80),
        "second": job("stock", amounts, len(amounts), 768, 96),
        "third": sprite(512, 128),
        "adverse": sprite(4096, 0),
    }
