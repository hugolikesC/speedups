from candidate import headings


def check(text, expected):
    assert headings(text) == expected, repr(text)
    # Shift every marker to the other position in its pair.
    assert headings("# prefix\n" + text) == ((1, "prefix"),) + expected, repr(text)


check("", ())
check("plain\ntext\n", ())
check("#", ((1, ""),))
check("  ######\t \t", ((6, ""),))
check("   ##\n# \n###\n####\n#####\n######", tuple(
    (n, "") for n in (2, 1, 3, 4, 5, 6)
))
check("    # x\n\t# y\n####### z\n#bad\n##\r\nx # title\n#\u00a0z", ())
check("# one\n# one\n   ###\t two ##  \n# one", (
    (1, "one"), (1, "one"), (3, "two"), (1, "one")
))
check("# C#\n## ###\n# a#  ##\t\n# #a###\t\n# x\t## \t", (
    (1, "C#"), (2, ""), (1, "a#"), (1, "#a###"), (1, "x")
))
check("# \r\n## title ###\r\n#\t a \r", ((1, "\r"), (2, "title ###\r"), (1, "a \r")))
check("## \U0001f30c\x00\t#\n# \ud800\u2028# z\n# x\u00a0##", (
    (2, "\U0001f30c\x00"), (1, "\ud800\u2028# z"), (1, "x\u00a0##")
))
check("   ~~~~lang\n# x\n~~~\n### y\n~~~x\n  ~~~~~\t \n# yes", ((1, "yes"),))
check("```info\n# no\n~~~\n## no\n```\r\n# still no\n``` \n# ok", ((1, "ok"),))
check("```\n```\n~~~\n~~~~\n## open\n``` no close\n# hidden", ((2, "open"),))
check("    ```\n## a\n\t~~~\n# b\n ``\n## c", ((2, "a"), (1, "b"), (2, "c")))
check("```~~\n```~\n# no\n ```\n# yes", ((1, "yes"),))
check("# visible\n~~~\n# hidden\n~~~~ more\n# hidden", ((1, "visible"),))
check("~~~\n    ~~~\n# no\n\t~~~\n# no\n~~~\t\n###### ok", ((6, "ok"),))
check("~" * 5000 + "\n# no\n" + "~" * 5001 + "\n# end", ((1, "end"),))
check("# " + "x" * 5000 + " " + "#" * 5000, ((1, "x" * 5000),))
