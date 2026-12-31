"""Mixed signs in synthetic layout transformations."""


def _grid(last):
    # Alternate signs and vary the number of digits at successive positions.
    levels = (1, 10, 101, 9999, 54321, 999999, 1000000)

    def entry(i):
        v = levels[i % len(levels)]
        return -v if i % 2 else v

    state = [entry(i) for i in range(16)]
    schedule = [[[entry(273 * k + 17 * r + c) for c in range(17)]
                 for r in range(16)] for k in range(16)]
    schedule[-1][-1][-1] = last
    return [state, schedule, 10**15]


def _pack(node):
    if type(node) is int:
        return str(node).encode("ascii")
    return b"[" + b",".join(map(_pack, node)) + b"]"


def cases():
    spaced = (b"\t[\r\n [ -0, -1000000 ],\t[ [[1000000, -1, -0],\n"
              b"[-1000000,0,1]], [[0, 1000000,-1], [1,-1000000,0]] ], -0 ]\r\n")
    paired = [[0, -1000000], [[[1000000, -1, 0], [-1000000, 0, 1]],
                             [[0, 1000000, -1], [1, -1000000, 0]]], 0]
    dense = _grid(1000000)
    head = b"[[1000000],[[[1,"
    tail = b"-1000000]]],7]"
    gap = 128 * 1024 - len(head) - len(tail)
    padded = head + (b" \t\r\n" * ((gap + 3) // 4))[:gap] + tail
    return (
        ("tiny", b"[[-1],[[[1,-2]]],1]", [[-1], [[[1, -2]]], 1]),
        ("zeros", spaced, paired),
        ("grid", _pack(dense), dense),
        ("padded", padded, [[1000000], [[[1, -1000000]]], 7]),
        ("leading", b"[[1],[[[-01,2]]],3]", None),
        ("below", b"[[-1000001],[[[1,-2]]],0]", None),
        ("above", _pack(_grid(1000001)), None),
        ("negative", b"[[-2],[[[1,3]]],-1" + b"0" * 5000 + b"]", None),
    )
