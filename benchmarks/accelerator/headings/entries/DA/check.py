from candidate import headings


def check():
    assert headings("") == ()
    assert headings("plain\n\n```\n~~~") == ()
    assert headings("####### invalid\n#no\n\t# tab\n    # too deep") == ()
    assert headings("#\n  ##\n   ###\tThree\n######") == (
        (1, ""), (2, ""), (3, "Three"), (6, "")
    )
    assert headings("   # one \t###\t\n # one\n## ###\n# a#\n# b\t##") == (
        (1, "one"), (1, "one"), (2, ""), (1, "a#"), (1, "b")
    )
    assert headings("#\r\n# yes ###\r\n##\t\r") == ((1, "yes ###\r"), (2, "\r"))
    assert headings("#\u00a0no\n\u2003# no\n# \u00a0雪\u2028# 🐈\x00\u00a0") == (
        (1, "\u00a0雪\u2028# 🐈\x00\u00a0"),
    )
    assert headings("## \udfff #\n## \ud800\t") == ((2, "\udfff"), (2, "\ud800"))
    assert headings("x # no\nno   ## no\n     # no\n   # yes") == ((1, "yes"),)
    assert headings("# title ``` ~~~\ntext ``` # ~~~\n## last") == (
        (1, "title ``` ~~~"), (2, "last")
    )
    assert headings("````lang # x\n# hidden\n```\n~~~\n```` x\n# hidden\n"
                    "   ````` \t\n## seen\n~~~never closes\n# hidden") == ((2, "seen"),)
    assert headings("   ~~~\n    ~~~\n# a\n~~~\r\n# b\n~~~\t~\n# c\n"
                    "\t~~~\n# d\n ~~~~~\t\n# shown") == ((1, "shown"),)
    assert headings("``\n~~\n`` ```\n   # visible\n```\n# hidden") == ((1, "visible"),)
    assert headings("# ok\n~~~```#\n```\n# hidden\n~~~\n# ok") == (
        (1, "ok"), (1, "ok")
    )
    run = "`" * 8192
    assert headings(run + "\n" + run[1:] + "\n# x\n" + run + "\n# y") == ((1, "y"),)
    assert headings("#" * 8192 + "\n# word\t" + "#" * 8192) == ((1, "word"),)
    first = headings("# X\n## Y")
    assert type(first) is tuple and first == ((1, "X"), (2, "Y"))
    assert first is not headings("# X\n## Y")


if __name__ == "__main__":
    check()
