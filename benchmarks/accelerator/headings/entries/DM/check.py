"""Small exact examples for the heading index."""
from candidate import headings


assert headings("") == ()
assert headings("plain\n```\n~~~") == ()
assert headings("# only\n" + "unmarked\n" * 1000) == ((1, "only"),)
assert headings("# \t First \t##\n## First\n# First") == (
    (1, "First"), (2, "First"), (1, "First")
)
assert headings("#\n  ##\n   ######\t\n####### no\n    # no\n\t# no\n###") == (
    (1, ""), (2, ""), (6, ""), (3, "")
)
assert headings("#bad\n##\r\n#\u00a0no\n# ok\r\n# hi ###\r\n# \r") == (
    (1, "ok\r"), (1, "hi ###\r"), (1, "\r")
)
assert headings("# C#\n# a## \t\n# #\n# a # ### \t\n# \t ##\t\n# a\u00a0##") == (
    (1, "C#"), (1, "a##"), (1, ""), (1, "a #"), (1, ""), (1, "a\u00a0##")
)
assert headings("\ufeff# hidden\n## \u2603\x00\u2028# keep\n# \ud800\U0001f30c") == (
    (2, "\u2603\x00\u2028# keep"), (1, "\ud800\U0001f30c")
)
for c in "`~":
    other = "~" if c == "`" else "`"
    block = ("   " + c * 4 + "language\n# a\n" + other * 5 + "\n# b\n"
             + c * 3 + "\n# c\n" + c * 4 + "\r\n# d\n"
             + c * 5 + " extra\n# e\n    " + c * 5 + "\n# f\n")
    assert headings(block) == ()
    assert headings(block + "  " + c * 6 + "\t \n## visible\n") == ((2, "visible"),)
    assert headings(c * 3 + "\n# hidden\n" + c * 3 + "\n#") == ((1, ""),)
    assert headings("# before\n" + block + "# still hidden") == ((1, "before"),)
    assert headings("    " + c * 3 + "\n# open\n" + c * 2 + "\n# open") == (
        (1, "open"), (1, "open")
    )

sample = "# repeat\n# repeat\n###\t\n~~~\n# skip\n~~~\n##"
one = headings(sample)
assert one == ((1, "repeat"), (1, "repeat"), (3, ""), (2, ""))
assert headings(sample) == one and headings(sample) is not one
