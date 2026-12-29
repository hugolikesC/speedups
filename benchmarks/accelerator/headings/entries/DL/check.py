"""Contract examples for the heading scanner."""

from candidate import headings


def check():
    assert headings("") == ()
    assert headings("text\n\tno heading\n~~~") == ()
    assert headings("#") == ((1, ""),)
    assert headings("   ##\n   ###\tX\n######") == ((2, ""), (3, "X"), (6, ""))
    assert headings("    # no\n\t# no\n####### no\n#no\n#\r\n# yes\r") == (
        (1, "yes\r"),
    )
    assert headings("### x#\n## y ### \t\n# ###\n## z\t# #\n#\t") == (
        (3, "x#"), (2, "y"), (1, ""), (2, "z\t#"), (1, "")
    )
    assert headings("#\u00a0x\n# A\u00a0#\n# \u2028\x00🌻\t##\n# \udfff") == (
        (1, "A\u00a0#"), (1, "\u2028\x00🌻"), (1, "\udfff")
    )
    assert headings("inline # hidden\n# one\n# one\n# one") == ((1, "one"),) * 3
    assert headings("# ~~~\n# ```\ntext ```\n### tail") == (
        (1, "~~~"), (1, "```"), (3, "tail")
    )
    for mark, other in (("`", "~"), ("~", "`")):
        run = mark * 4
        opening = "   " + run + "lang # title\n"
        assert headings(opening + "# hidden\n") == ()
        for invalid in (mark * 3, other * 5, "    " + run, "\t" + run,
                        run + " info", run + "\r", run + " " + mark):
            text = opening + invalid + "\n# hidden\n  " + run + mark + "\t \n# shown"
            assert headings(text) == ((1, "shown"),)
        assert headings("    " + run + "\n## visible") == ((2, "visible"),)
    assert headings("```\n~~~\n# no\n```\n~~~\n# no\n~~~\n# yes") == ((1, "yes"),)


if __name__ == "__main__":
    check()
