"""Eight fixed assignment blocks with independently derived affine rows."""


def cases():
    return (
        (
            "swapstep",
            "left, right = right, left\n"
            "left += 1",
            ("left", "right"),
            (
                (0, 1, 1),
                (1, 0, 0),
            ),
        ),
        (
            "copyfanout",
            "prior, spare, carry = count, count, prior\n"
            "count += 5\n"
            "prior += count\n"
            "spare -= carry",
            ("spare", "count", "prior", "carry"),
            (
                (0, 1, -1, 0, 0),
                (0, 1, 0, 0, 5),
                (0, 2, 0, 0, 5),
                (0, 0, 1, 0, 0),
            ),
        ),
        (
            "turnstile",
            "north,east,south,west=west,north,east,south\n"
            "lap+=1\n"
            "south+=lap\n"
            "north,lap=lap,north\n"
            "west+=lap",
            ("north", "west", "south", "east", "lap"),
            (
                (0, 0, 0, 0, 1, 1),
                (0, 1, 1, 0, 0, 0),
                (0, 0, 0, 1, 1, 1),
                (1, 0, 0, 0, 0, 0),
                (0, 1, 0, 0, 0, 0),
            ),
        ),
        (
            "pairincrement",
            "units, old = old, units\n"
            "units += old + 1\n"
            "old, units = units, units + old\n"
            "units += units\n"
            "reserve *= 2 - 2\n"
            "reserve -= units - old",
            ("units", "old", "reserve"),
            (
                (4, 2, 0, 2),
                (1, 1, 0, 1),
                (-3, -1, 0, -1),
            ),
        ),
        (
            "namesteps",
            "col10,Col1,col_1,col1=col1,col_1,col10,Col1\n"
            "col1+=1\n"
            "Col1 += col10 - -2\n"
            "col_1 *= -3\n"
            "col10 -= (Col1-col1) - (2*col_1 + 7)",
            ("col1", "col10", "Col1", "col_1"),
            (
                (0, 0, 1, 0, 1),
                (0, -6, 1, -1, 6),
                (1, 0, 0, 1, 2),
                (0, -3, 0, 0, 0),
            ),
        ),
        (
            "constantfold",
            "gross, credit = credit, gross\n"
            "credit += 1\n"
            "tax = (2 - 5) * (gross - 2 * credit) + (tax - 7) * (4 + -1)\n"
            "gross *= (7 - 3*3)\n"
            "credit -= tax - (gross - credit)",
            ("gross", "credit", "tax"),
            (
                (0, -2, 0, 0),
                (-6, 1, -3, 15),
                (6, -3, 3, -15),
            ),
        ),
        (
            "limitstep",
            "ready, used = used, ready\n"
            "ready += 1\n"
            "used *= 1000000\n"
            "balance = ready * (1000000*1000000*1000000*1000000 + 1)"
            " - 1000000 * (1000000 * (1000000 * (1000000 * ready))) + balance - used\n"
            "ready *= -1000000\n"
            "used += ready",
            ("ready", "used", "balance"),
            (
                (0, -1000000, 0, -1000000),
                (1000000, -1000000, 0, -1000000),
                (-1000000, 1, 1, 1),
            ),
        ),
        (
            "queueadvance",
            "p0,p1,p2,p3,p4,tick,hold,stock,sold,total = p1,p2,p3,p4,p0,tick,total,hold,stock,sold\n"
            "tick += 1\n"
            "p4 += tick\n"
            "total += p0\n"
            "p0,p1=p1,p0\n"
            "hold -= total\n"
            "stock += hold\n"
            "sold *= -2\n"
            "p2,p3,p4 = p4,p2,p3\n"
            "p3 += stock\n"
            "p0 += total - tick\n"
            "total += p4",
            ("p0", "p1", "p2", "p3", "p4", "tick", "hold", "stock", "sold", "total"),
            (
                (0, 1, 1, 0, 0, -1, 0, 0, 1, 0, -1),
                (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1),
                (0, -1, 0, 1, 0, 0, 1, 0, -1, 1, 0),
                (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1),
                (0, -1, 0, 0, 0, 0, 0, 0, -1, 1, 0),
                (0, -1, 0, 0, 0, 0, 1, 0, -1, 1, 0),
                (0, 0, 0, 0, 0, 0, 0, -2, 0, 0, 0),
                (0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0),
            ),
        ),
    )
