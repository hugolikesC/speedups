"""Tab-indented totals whose continued expressions reach the left margin."""


def cases():
    return (
        (
            b"def total(n):\n"
            b"\ts = 0\n\tfor i in range(n):\n"
            b"\t\ts += (\ni * i\n+ 1\n)\n\treturn s\n\n"
            b"def total_cost(n):\n\treturn 2 * n\n",
            1, "total",
        ),
        (
            b"# Daily weights\n\n"
            b"def weighted(\nn,\nrate=2,\n):\n"
            b"\tamount = 0\n\tfor i in range(\nn\n):\n"
            b"\t\tamount += i * rate\n\treturn amount",
            3, "weighted",
        ),
        (
            b"factor = 5\n"
            b"def distance(n):\n"
            b"\ts = 0\n\tfor i in range(n):\n"
            b"\t\ts += i * \\\n3 + \\\n2\n\treturn s\n"
            b"label = 'distance'\n",
            2, "distance",
        ),
        (
            b"def even(n):\n\ts = 0\n"
            b"\tfor i in range(n):\n\t\tif (\ni % 2 == 0\n):\n"
            b"\t\t\ts += i\n\n# End of the loop\n\treturn s\n"
            b"def odd(n):\n\treturn n % 2\n",
            1, "even",
        ),
        (
            b"def prior(x):\r\n\treturn x\r\n\r\n"
            b"def hours(n):\r\n\ts = 0\r\n\tfor i in range(n):\r\n"
            b"\t\ts += (i + 1) * \\\r\n8\r\n\treturn s\r\n"
            b"days = 7\r\n",
            4, "hours",
        ),
        (
            b"# Tapered blocks\n"
            b"def volume(n):\n\tresult = 0\n\tfor i in range(n):\n"
            b"\t\tresult += (i + 1) * (\n"
            b"# Width at the top (inclusive)\n(n - i) * (\ni + 2\n)\n)\n"
            b"\treturn result\n\nheight = 3\n",
            2, "volume",
        ),
        (
            b"def net(n):\n"
            b'\t"""Add the current row.\n\nRows start at zero.\n"""\n'
            b"\ts = 0\n\tfor i in range(n):\n\t\ts += i\n"
            b"\treturn (\ns\n)\n# Footer\n",
            1, "net",
        ),
        (
            b"title = 'Units'\n"
            b"def units(n):\n\ts = 0\n\tfor i in range(n):\n"
            b"\t\ts += (1 if i < 5 else\n2)\n"
            b"\treturn s  # Keep the total",
            2, "units",
        ),
        (
            b"def outer(n):\n\tdef inner(k):\n"
            b"\t\treturn (\nk + 1\n)\n\treturn inner(n)\n",
            2, "inner",
        ),
        (
            b'notes = """Example from a worksheet\n'
            b'def sample(n):\n\treturn n + 1\n"""\n'
            b"def sample(n):\n\treturn n - 1\n",
            2, "sample",
        ),
        (
            b"def count_all(n):\n\treturn n\n\n"
            b"def count(n):\n\treturn n + 1\n",
            1, "count",
        ),
        (
            b"# Sum of offsets\n"
            b"def offset(n):\n\ts = 0\n\tfor i in range(n):\n"
            b"\t\ts += (\ni + 3\n)\n\treturn s\n",
            6, "offset",
        ),
    )
