"""Brackets, quotation marks and apparent definitions in Python comments.

A comment ends at the physical newline. It cannot start a literal, close
a pending expression or interrupt a suite, even when it begins in column zero.
"""


def cases():
    return (
        (b"# def subtotal(n): [\n"
         b'# """ next block\n'
         b"def subtotal(n):\n"
         b"    s = 0\n"
         b"    for i in range(n):\n"
         b"        s += i\n"
         b"    return s\n"
         b"def subtotal_tax(n):\n"
         b"    return n * 2\n", 3, "subtotal"),

        (b"def tally(n):  # ] ) '''\n"
         b"    s = 0\n"
         b"    for i in range(n):\n"
         b"# def tally(n): {\n"
         b"        s += i + 1\n"
         b"# 'end' ]\n"
         b"    return s\n"
         b"flag = 1\n", 1, "tally"),

        (b"base = 2\n"
         b"def cost(\n"
         b"    n,  # ):\n"
         b'    # def cost_old(n, rate): """\n'
         b"):\n"
         b"    s = 0\n"
         b"    for i in range(n):\n"
         b"        s += 3 * i\n"
         b"    return s\n", 2, "cost"),

        (b"def amount(n):\n"
         b"    s = 0\n"
         b"    for i in range(n):\n"
         b"        s += (  # ) ]\n"
         b"# def other(n): '('\n"
         b"            i + 2\n"
         b")\n"
         b"    return s\n"
         b"limit = 9\n", 1, "amount"),

        (b"# def points(n): [ \\\r\n"
         b"def points(n):\r\n"
         b"    s = 0\r\n"
         b"    for i in range(n):\r\n"
         b"        s += i * i  # ' \\\r\n"
         b"    return s\r\n"
         b'# def more(): "{{"\r\n'
         b"unit = 1", 2, "points"),

        (b"# [ ] '''\n"
         b"def total(n):\n"
         b'    """Count units.\n'
         b"# This line is text, including its closing quotes. \"\"\"\n"
         b"    s = 0\n"
         b"    for i in range(n):\n"
         b"        s += i\n"
         b"    return s\n"
         b"def units(n):\n"
         b"    return n\n", 2, "total"),

        (b"def mark(n):\n"
         b"    return n\n"
         b"# def mark(n): ['old']\n"
         b"def mark(n):\n"
         b"    return n + 3\n", 4, "mark"),

        (b'caption = "# ["  # def add(n): """\n'
         b"def add(n):\n"
         b"    s = 0  # incomplete list [\n"
         b"    for i in range(n):\n"
         b"        s += i - 1\n"
         b"    return s", 2, "add"),

        (b"# def score(n): ( ' ]\n"
         b"def score(n):\n"
         b"    return n + 1\n", 1, "score"),

        (b"# def count(n):\n"
         b"def count_all(n):  # [(]\n"
         b"    return n * 2\n"
         b"def count(n):\n"
         b"    return n\n", 2, "count"),

        (b'# """ sample from the manual\n'
         b'example = """Example code\n'
         b"def price(n):\n"
         b"    return 2 * n  # ]\n"
         b'"""\n'
         b"def price(n):\n"
         b"    return 3 * n\n", 3, "price"),

        (b"def outer(n):\n"
         b"# def local(n): '('\n"
         b"    def local(n):\n"
         b"        return n + 2\n"
         b"    return n\n", 3, "local"),
    )
