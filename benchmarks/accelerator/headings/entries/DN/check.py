from candidate import headings


def check():
    assert headings("") == ()
    assert headings("title\n---\ntext") == ()
    assert headings("#") == ((1, ""),)
    assert headings("   ######\n##\t\t\n# ###\t") == ((6, ""), (2, ""), (1, ""))
    assert headings("####### x\n#x\n    # x\n\t# x\n #\r\n#\u00a0x") == ()
    assert headings("# old\r\n## a ##\r\n# \r") == (
        (1, "old\r"), (2, "a ##\r"), (1, "\r")
    )
    assert headings(" ## x## \t\n   ## x\t### \t\n# x # #\n## x##") == (
        (2, "x##"), (2, "x"), (1, "x #"), (2, "x##")
    )
    assert headings("# 🐟\u2028# e\u0301\n## \x00\ud800\t#\n# \u00a0#") == (
        (1, "🐟\u2028# e\u0301"), (2, "\x00\ud800"), (1, "\u00a0#")
    )
    assert headings("inline ```\n    ~~~\n# yes\n# yes\n~~~") == ((1, "yes"), (1, "yes"))
    assert headings("````lang\n# x\n~~~\n```\n# y\n  `````\t\n # z") == ((1, "z"),)
    assert headings("   ~~~\n~~~ \r\n# x\n~~~~ info\n# y\n~~~\n## z") == ((2, "z"),)
    assert headings("# a\n```\n# b\n~~~\n# c\n") == ((1, "a"),)
    assert headings("# ```\n## ~~~\n### last") == ((1, "```"), (2, "~~~"), (3, "last"))
    assert headings("# final text\n" + "no marks\n" * 2000) == ((1, "final text"),)
    assert headings("~~~\n~~~\n# a\n" + "more\n" * 2000) == ((1, "a"),)
    for spaces in range(5):
        for level in range(1, 8):
            line = " " * spaces + "#" * level + "\tA ### "
            want = ((level, "A"),) if spaces <= 3 and level <= 6 else ()
            for prefix in ("", "\n", "a\n", "```\n```\n", "~~~\n~~~\n"):
                assert headings(prefix + line) == want
                assert headings(prefix + line + "\n") == want


if __name__ == "__main__":
    check()
