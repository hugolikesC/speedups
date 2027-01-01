"""Locate totals around multiline captions, quoted examples and embedded quotes."""


def cases():
    guide = (
        b'edition = 2\n'
        b'def total(n):\n'
        b'    example = """The "short" rule counts only one row.\n'
        b"Here's the example from the guide.\n"
        b'def total(n):\n'
        b'    return n\n'
        b'"""\n'
        b'    s = 0\n'
        b'    for i in range(n):\n'
        b'        s += i\n'
        b'    return s\n'
        b'def totals(n):\n'
        b'    return 2*n\n'
    )
    labels = (
        b"def labels(n):\n"
        b"    caption = '''A pair of marks '' means inches.\n"
        b'The label reads "12 inches".\n'
        b"# Don't treat this as a comment.'''\n"
        b"    s = 1\n"
        b"    for i in range(n):\n"
        b"        s += 2*i\n"
        b"    return s\n"
        b"title = 'sizes'\n"
    )
    quotes = (
        b'# Typesetting notes\n'
        b'\n'
        b'def count(n):\n'
        b'    text = """Three double quotes look like \\""" in the proof.\n'
        b"Three single quotes look like ''' in the proof.\n"
        b'    """\n'
        b'    s = 0\n'
        b'    for i in range(n):\n'
        b'        s += i*i\n'
        b'    return s\n'
        b'\n'
        b'def count_items(n):\n'
        b'    return n + 1\n'
    )
    appendix = (
        b"def overview():\n"
        b"    appendix = '''The following is called \"sum of squares\".\n"
        b"def squares(n):\n"
        b"    return n*n\n"
        b"End of the 'draft' section.'''\n"
        b"    return appendix\n"
        b"\n"
        b"def squares(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += (i+1)**2\n"
        b"    return s"
    )
    panels = (
        b'# Two adjacent label panels\n'
        b'def cost(n):\n'
        b'    panels = (\n'
        b'        """Price includes "base" material.\n'
        b'(See panel B.)\n'
        b'"""\n'
        b"        '''Panel B gives the 'extra' cost.\n"
        b"Allow for the customer's trim.'''\n"
        b'    )\n'
        b'    s = 3\n'
        b'    for i in range(n):\n'
        b'        s += 5*i + 2\n'
        b'    return s\n'
        b'currency = "cents"\n'
    )
    caption = (
        b'def tickets(n):\r\n'
        b'    label = r"""Print "A" then "B".\r\n'
        b'#7 [left] / (right)\r\n'
        b'Use the pair "" for an empty field."""\r\n'
        b'    s = 0\r\n'
        b'    for i in range(n):\r\n'
        b'        s += i + 1\r\n'
        b'    return s\r\n'
        b'copies = 2\r\n'
    )
    return (
        (guide, 2, "total"),
        (guide, 5, "total"),
        (guide, 12, "total"),
        (labels, 1, "labels"),
        (quotes, 3, "count"),
        (quotes, 12, "count_items"),
        (appendix, 3, "squares"),
        (appendix, 8, "squares"),
        (panels, 2, "cost"),
        (panels, 4, "cost"),
        (caption, 1, "tickets"),
    )
