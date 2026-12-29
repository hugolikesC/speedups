"""Standalone checks for the heading index."""
from candidate import headings


def check():
    for text in (
        "", "body only\n", "    # too far", "\t# tab", "##no space",
        "#\r", "#######", "url#fragment\nno more", "   a #\t# title",
        "   ~~~code\n# hidden\n~~\n## hidden", "#\u00a0title",
        "#\vnot a heading", "a\u2028# not a new line",
    ):
        assert headings(text) == (), repr(text)

    assert headings("#") == ((1, ""),)
    assert headings("   ######\t ") == ((6, ""),)
    assert headings("a\n #\tC# ### \t\nbody") == ((1, "C#"),)
    assert headings("# ###\n") == ((1, ""),)
    assert headings("# ##x#") == ((1, "##x#"),)
    assert headings("\n\n  ## 界🌊\t##\ntext") == ((2, "界🌊"),)
    assert headings("~\n# \u00a0x\u00a0 #") == ((1, "\u00a0x\u00a0"),)
    assert headings("x#frag\n  ## B\n#\n## B") == ((2, "B"), (1, ""), (2, "B"))
    assert headings("####### X\n# A\r\n#\r\n# B #\r") == (
        (1, "A\r"), (1, "B #\r")
    )
    assert headings("# a\x00\ud800\u2028# b\n##\t#\t") == (
        (1, "a\x00\ud800\u2028# b"), (2, "")
    )

    assert headings("# start\n~~~\n# skip\n~~~\n# end") == (
        (1, "start"), (1, "end")
    )
    assert headings("   ~~~~ language\n~~~\n# skip\n~~~~~ \t\n  # keep") == (
        (1, "keep"),
    )
    assert headings("~~~~\n~~~~\r\n# skip\n~~~~ more\n## skip\n~~~~\n# yes") == (
        (1, "yes"),
    )
    assert headings("    ~~~\n## visible\n   ~~~\n## hidden") == (
        (2, "visible"),
    )
    assert headings("```# comment\n~~~\n# skip\n```\n# keep") == ((1, "keep"),)
    assert headings("```\n# hidden") == ()
    assert headings("`literal`\n# title\nrest") == ((1, "title"),)
    for count in range(10):
        links = "[link](page#part) other#hash\n" * count
        assert headings(links) == ()
        assert headings(links + "# title\n" + links) == ((1, "title"),)
        assert headings(links + "~~~#info\n# hidden\n" + links) == ()
        assert headings("# head\n" + links + "## tail") == (
            (1, "head"), (2, "tail")
        )
        assert headings("~~~\n" + links + "~~~\n# visible") == ((1, "visible"),)

    assert headings("# title\n" + "plain\n" * 5000) == ((1, "title"),)
    assert headings("#" * 10000 + "\n# after") == ((1, "after"),)
    assert headings("# repeated\n" * 50) == ((1, "repeated"),) * 50


if __name__ == "__main__":
    check()
