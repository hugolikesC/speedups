"""Two-table JSON fixtures for varied token spacing and integer limits."""


def _pad(length):
    pattern = b" \r\t\n\r\n\t "
    return (pattern * (length // len(pattern) + 1))[:length]


def _striped():
    # Put the first key's escape introducer at byte 4095 and the first
    # minus sign at byte 8191. The breaks are between input blocks only.
    raw = bytearray(b"{" + _pad(4093) + b'"')
    raw.extend(br'\u0062lue" : [ [')
    raw.extend(_pad(8191 - len(raw)))
    raw.extend(b'-1000000,1000000,\r-0,\n0 ] ],\t"red"\r:\n[')
    gaps = (b"", b" ", b"\t", b"\r", b"\n", b"\r\n", b"\n \t\r", b" " * 13)
    rows = []
    for i in range(4096):
        row = [i, -i, 0, (i % 19) - 9]
        rows.append(row)
        if i:
            raw.extend(gaps[(i + 2) % len(gaps)] + b",")
        fields = [str(value).encode("ascii") for value in row]
        if i % 2:
            fields[2] = b"-0"
        tokens = (b"[", fields[0], b",", fields[1], b",", fields[2], b",", fields[3], b"]")
        for j, token in enumerate(tokens):
            raw.extend(gaps[(i + j) % len(gaps)])
            raw.extend(token)
    raw.extend(b"]" + _pad(65537) + b"}\n")
    return bytes(raw), {"blue": [[-1000000, 1000000, 0, 0]], "red": rows}


def cases():
    rows = [[i - 8192, 1000000 - i, i % 7, -1000000 + i] for i in range(16384)]
    packed = b",".join(b"[%d,%d,%d,%d]" % tuple(row) for row in rows)
    striped, expected = _striped()
    return (
        ("empty", b'{"red":[],"blue":[]}', {"red": [], "blue": []}),
        ("tabs", b'\t{\r"blue"\n:\t[ ], "r\\u0065d":\r\n[[-0, -2,\t3,\r4],\n[0,-2,3,4]]\n} ',
         {"red": [[0, -2, 3, 4], [0, -2, 3, 4]], "blue": []}),
        ("packed", b'{"red":[' + packed + b'],"blue":[[0,0,0,0]]}',
         {"red": rows, "blue": [[0, 0, 0, 0]]}),
        ("striped", striped, expected),
        ("vertical", striped[:-1] + b"\v", None),
        ("leading", b'{ "blue": [],\n "red": [[-01,\t2,3,4]] }', None),
        ("unclosed", b'{"red":[],\r"blue": [ [1,2,3,4]' + _pad(4097) + b"}", None),
        ("underflow", b'\r\n{"blue":[[1,2,3,\t-1000001]], "red":[]}\t', None),
    )
