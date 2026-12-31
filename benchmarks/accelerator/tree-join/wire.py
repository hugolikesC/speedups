"""JT01 input and sorted weighted aggregates for the multi-table comparison."""
from struct import Struct

ROW = Struct("<iiii")
COUNT = Struct("<I")
LABEL = Struct("<i")


def pack(tables, edges, group):
    buf = bytearray(b"JT01")
    buf.extend((len(tables), group))
    for edge in edges:
        buf.extend(edge)
    for table in tables:
        buf.extend(COUNT.pack(len(table)))
        for row in table:
            buf.extend(ROW.pack(*row))
    return bytes(buf)


def unpack(raw):
    if len(raw)<6 or raw[:4]!=b"JT01":
        raise ValueError("invalid header")
    n,group=raw[4:6]
    if not (1<=n<=12 and 1<=group<=3):
        raise ValueError("invalid header")
    pos=6
    view=memoryview(raw)
    def take(k):
        nonlocal pos
        start=pos
        pos+=k
        if pos>len(raw):
            raise ValueError("truncated")
        return view[start:pos]
    edges=[]
    for c in range(1,n):
        p,a,b=take(3)
        if p>=c or not 1<=a<=3 or not 1<=b<=3:
            raise ValueError("invalid edge")
        edges.append((p,a,b))
    tables=[]
    for _ in range(n):
        count,=COUNT.unpack(take(4))
        if count>32768:
            raise ValueError("too many rows")
        tables.append(tuple(ROW.iter_unpack(take(count*16))))
    if pos!=len(raw):
        raise ValueError("extra bytes")
    return tuple(tables),tuple(edges),group


def encode(result):
    buf=bytearray()
    for k,c,s in result:
        buf.extend(LABEL.pack(k))
        buf.extend(c.to_bytes(16,"little"))
        buf.extend(s.to_bytes(16,"little",signed=True))
    return bytes(buf)


def decode(raw):
    if len(raw)%36:
        raise ValueError("incomplete record")
    return tuple((LABEL.unpack_from(raw,i)[0],
                  int.from_bytes(raw[i+4:i+20],"little"),
                  int.from_bytes(raw[i+20:i+36],"little",signed=True))
                 for i in range(0,len(raw),36))
