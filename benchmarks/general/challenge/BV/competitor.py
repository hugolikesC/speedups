"""Maintain ordered byte mappings with application-specific small leaves."""

from functools import reduce


def _moves(board, identity):
    # Construct toroidal shifts. A wall cancels both directions on each
    # incident edge, including the edges wrapping around the board.
    up = identity[-16:] + identity[:-16]
    down = identity[16:] + identity[:16]
    left = identity[-1:] + identity[:-1]
    right = identity[1:] + identity[:1]
    left[::16] = identity[15::16]
    right[15::16] = identity[::16]
    for i, wall in enumerate(board):
        if wall:
            above, below = (i - 16) & 255, (i + 16) & 255
            west = (i & 240) | ((i - 1) & 15)
            east = (i & 240) | ((i + 1) & 15)
            down[above], up[below] = above, below
            right[west], left[east] = west, east
            up[i] = down[i] = left[i] = right[i] = i
    return up, down, left, right


def _inventory(amounts, identity):
    return [identity[n:] + b"\xff" * n if n >= 0
            else identity[:-n] + identity[:n] for n in amounts]


def _swaps(word, identity):
    # Prepending a transposition exchanges the two INPUT entries of the
    # suffix map. Traverse the operations backwards to keep their order.
    result = identity.copy()
    for a, b in reversed(word):
        result[a], result[b] = result[b], result[a]
    return result


def _heap(leaves):
    # In a compact heap with m leaves the leftmost leaf is at the first
    # power of two >= m. Rotate once so an in-order walk reads the program.
    m = len(leaves)
    first = 1 << (m - 1).bit_length()
    cut = 2 * m - first
    nodes = [None] * m + leaves[cut:] + leaves[:cut]
    for i in range(m - 1, 0, -1):
        j = 2 * i
        nodes[i] = nodes[j].translate(nodes[j + 1])
    return nodes, first, cut


def competitor(payload):
    kind, context, program, edits = payload
    size = len(program)
    sprite = kind == "sprite"
    if sprite:
        pixels, pairs = context
        swaps = list(map(tuple, pairs))
        render = pixels.translate
        if not edits:
            # A single render needs neither a catalog of maps nor an index.
            palette = list(range(256))
            for code in reversed(program):
                a, b = swaps[code]
                palette[a], palette[b] = palette[b], palette[a]
            return (render(bytes(palette)),)
        identity = bytearray(range(256))
        words = [list(map(swaps.__getitem__, program[i:i + 4]))
                 for i in range(0, size, 4)]
        leaves = [_swaps(word, identity) for word in words]
    else:
        identity = bytearray(range(256))
        render = bytes
        if kind == "route":
            maps = _moves(context, identity)
        elif kind == "stock":
            maps = _inventory(context, identity)
        else:
            raise ValueError("unknown operation")
        # Price the entire pair table against just the initial pair products.
        packed = len(maps) ** 2 <= size // 2
        if packed:
            products = [[a.translate(b) for b in maps] for a in maps]
            leaves = [products[a][b] for a, b in zip(program[::2], program[1::2])]
            if size & 1:
                leaves.append(maps[program[-1]])
        else:
            leaves = list(map(maps.__getitem__, program))
        if not edits:
            return (bytes(reduce(bytearray.translate, leaves)),)
        codes = bytearray(program)

    nodes, first, cut = _heap(leaves)
    m = len(leaves)
    answer = render(nodes[1])
    outputs = [answer]
    for index, code in edits:
        if sprite:
            slot, offset = divmod(index, 4)
            word = words[slot]
            replacement = swaps[code]
            if word[offset] == replacement:
                outputs.append(answer)
                continue
            word[offset] = replacement
            updated = _swaps(word, identity)
        else:
            if codes[index] == code:
                outputs.append(answer)
                continue
            codes[index] = code
            if packed:
                slot = index >> 1
                j = index & ~1
                updated = products[codes[j]][codes[j + 1]] if j + 1 < size else maps[code]
            else:
                slot = index
                updated = maps[code]

        pos = first + slot if slot < cut else m + slot - cut
        while updated != nodes[pos]:
            nodes[pos] = updated
            if pos == 1:
                answer = render(updated)
                break
            pos >>= 1
            j = pos * 2
            updated = nodes[j].translate(nodes[j + 1])
        outputs.append(answer)
    return tuple(outputs)
