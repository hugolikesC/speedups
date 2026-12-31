"""Hand answers for identical requests followed by a change of operation."""


def _good(label, rows, ending=b"\n", terminate=True):
    raw = ending.join(request for request, _ in rows)
    if terminate:
        raw += ending
    return label, raw, b"".join(answer + b"\n" for _, answer in rows)


def cases():
    # Both vector operations have an empty source and start their data with [1,0].
    turn = (b'["step","",[[1,0],[[[0,-1,2],[1,0,-1]],[[1,0,2],[0,1,3]]],3]]',
            b'[-1,3]')
    idle = (b'["step","",[[1,0],[[[0,-1,2],[1,0,-1]],[[1,0,2],[0,1,3]]],0]]',
            b'[1,0]')
    still = (b'["walk","",[[1,0],[5,-7],[[1,0]]]]', b'[[1,0]]')
    empty = (b'["walk","",[[1,0],[5,-7],[]]]', b'[]')
    # Departures from 0 and 1 together cost -2 per lap.
    lap = (b'["walk","",[[1,0],[5,-7],[[1,0],[0,1],[0,2],[1,3],[0,1],'
           b'[0,1000000000000000]]]]',
           b'[[1,0],[1,5],[0,-2],[0,-9],[1,5],[0,-1000000000000000]]')

    tables = (b'{"a":[[-1,4,0,0],[1,2,0,0],[1,2,0,0],[2,-5,0,0]],'
              b'"b":[[1,3,0,0],[2,-1,0,0]]}]')
    # Strict matches contribute 1, 5, 3, 3. Ties add -1, -1, -4.
    strict = (b'["sum","sum(p[1]-q[1] for p in a for q in b if p[0]<q[0])",' + tables,
              b'12')
    tied = (b'["sum","sum(p[1]-q[1] for p in a for q in b if p[0]<=q[0])",' + tables,
            b'6')
    five = (b'["ranges","sum(i*i-2*i for i in range(n))",{"n":5}]', b'10')
    two = (b'["ranges","sum(i*i-2*i for i in range(n))",{"n":2}]', b'-1')
    zero = (b'["ranges","sum(i*i-2*i for i in range(n))",{"n":0}]', b'0')

    switch = _good("switch", (turn, turn, lap, lap, strict, five, turn))
    compare = _good("compare", (five, five, tied, tied, strict, empty, idle, two, five),
                    b"\r\n", False)
    nesting = _good("nesting", (idle, idle, still, still, empty, idle), terminate=False)
    lastslot = _good("lastslot", (zero,) * 127 + (lap,), b"\r\n")

    unknown = ("unknown", b"\n".join((five[0], five[0],
                                      b'["jump","",[[1,0],[5,-7],[[1,0]]]]')), None)
    badedge = ("badedge", (strict[0] + b"\r\n") * 2
               + b'["walk","",[[1,2],[5,-7],[[1,1]]]]\r\n', None)
    incomplete = ("incomplete", (lap[0] + b"\n") * 2
                  + b'["step",""]\n' + turn[0] + b"\n", None)
    trailing = ("trailing", (turn[0] + b"\r\n") * 2
                + five[0] + b"!\r\n" + five[0], None)
    return switch, compare, nesting, lastslot, unknown, badedge, incomplete, trailing
