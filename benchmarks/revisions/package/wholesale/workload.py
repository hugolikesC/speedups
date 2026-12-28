"""Line-ending preflight for text exports of synthetic point clouds."""

from random import Random


def scan(data):
    lf = data.count(10)
    cr = data.count(13)
    pairs = data.count(b"\r\n") if lf and cr else 0
    return (len(data), lf - pairs, pairs, cr - pairs,
            data.startswith(b"\n"), data.endswith(b"\r"))


def merge(a, b):
    if not a[0]:
        return b
    if not b[0]:
        return a
    across = a[5] and b[4]
    return (a[0] + b[0], a[1] + b[1] - across, a[2] + b[2] + across,
            a[3] + b[3] - across, a[4], b[5])


def reference(data):
    lf = crlf = cr = 0
    for line in data.splitlines(keepends=True):
        if line.endswith(b"\r\n"):
            crlf += 1
        elif line.endswith(b"\n"):
            lf += 1
        elif line.endswith(b"\r"):
            cr += 1
    return len(data), lf, crlf, cr, data[:1] == b"\n", data[-1:] == b"\r"


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def point():
        return b"%06d\t%06d\t%06d" % (pick(1000000), pick(1000000), pick(1000000))

    documents = []
    for file_no in range(40):
        # Most exports come from LF or CRLF writers. One legacy writer uses CR.
        end = (b"\n", b"\n", b"\r\n", b"\r\n", b"\r")[pick(5)]
        if file_no == 19:
            end = b"\r\n"
        rows = [point() + end for _ in range(1300 + pick(501))]
        if pick(4) == 0:
            rows[-1] = rows[-1][:-len(end)]
        documents.append(b"".join(rows))

        if file_no in (4, 11, 19, 26, 33, 37):
            documents.append(bytes(bytearray(documents[-1])))

        if file_no == 19:
            # Keep one export open for corrections and small LF-only pastes.
            for edit in range(10):
                i = 1 + pick(len(rows) - 8)
                if edit in (1, 5, 9):
                    rows[i:i] = [point() + b"\n" for _ in range(2 + pick(5))]
                elif edit in (3, 7):
                    del rows[i:i + 1 + pick(3)]
                else:
                    r = rows[i]
                    y = (int(r[7:13]) + 1 + pick(50)) % 1000000
                    rows[i] = r[:7] + b"%06d" % y + r[13:]
                documents.append(b"".join(rows))
    return {"export-line-endings": (scan, merge, documents)}
