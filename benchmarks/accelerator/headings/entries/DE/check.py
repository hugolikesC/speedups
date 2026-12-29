from candidate import headings


assert headings("") == ()
assert headings("ordinary text\n~ loose\n``") == ()
assert headings("#") == ((1, ""),)
assert headings("   ######\tβ\t### ") == ((6, "β"),)
assert headings("    # deep\n\t## tab\n####### extra\n#nospace\n#\r") == ()
assert headings("  # a\n# a\n## \t#\n###\n") == (
    (1, "a"), (1, "a"), (2, ""), (3, "")
)
assert headings("# C#\n## C## \t\n### X#\t##\n# \t##\t##") == (
    (1, "C#"), (2, "C##"), (3, "X#"), (1, "##")
)
assert headings("# x ###\r\n#\u00a0no\n# \u00a0Ω\u2028# y\x00") == (
    (1, "x ###\r"), (1, "\u00a0Ω\u2028# y\x00")
)
assert headings("  ````py\n# a\n```\n# b\n~~~~\n# c\n````` \t\n## d") == (
    (2, "d"),
)
assert headings("# first\n~~~\n# x\n~~~\r\n# y\n~~~~ note\n# z") == ((1, "first"),)
assert headings("~~~```\n# a\n\t~~~\n# b\n   ~~~\t\n # c\n```\n# d") == (
    (1, "c"),
)
assert headings("inline ``` ~~~\n    ~~~\n# ```\n# ~~~\n# ok") == (
    (1, "```"), (1, "~~~"), (1, "ok")
)
assert headings("# before\n```\n```\n~~~\n~~~\n# after") == (
    (1, "before"), (1, "after")
)
for spaces in range(5):
    for level in range(1, 8):
        line = " " * spaces + "#" * level + "\ttext #"
        expected = ((level, "text"),) if spaces < 4 and level <= 6 else ()
        assert headings(line) == headings("first\n" + line) == expected
        assert headings("~~~\n" + line + "\n~~~\n" + line) == expected

for mark in ("`", "~"):
    fence = mark * 128
    page = (
        "# before\n" + fence + " language\n"
        + fence[:-1] + "\n## hidden\n"
        + fence + " x\n### hidden\n"
        + fence + mark + "\t \n# after\n"
        + fence + "\n# hidden"
    )
    assert headings(page) == ((1, "before"), (1, "after"))
    assert headings(fence + "\n" + fence) == ()
    assert headings("# ok\n" + fence + "\n" + fence) == ((1, "ok"),)
