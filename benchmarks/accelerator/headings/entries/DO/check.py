from candidate import headings


def check():
    assert headings("") == headings("plain\n```\n~~~\n") == ()
    assert headings("#") == ((1, ""),)
    assert headings("\n##\n######\t末尾") == ((2, ""), (6, "末尾"))
    assert headings("   # one\n    # two\n\t# three\n####### four\n#five") == ((1, "one"),)
    assert headings("#\r\n## x\r\n### y ###\r") == ((2, "x\r"), (3, "y ###\r"))
    assert headings("# \t###\t\n## C#\n# foo# ###\n# bar###") == (
        (1, ""), (2, "C#"), (1, "foo#"), (1, "bar###")
    )
    assert headings("# text\u2028# same line\n#\u00a0skip\n# 🦊\x00\t") == (
        (1, "text\u2028# same line"), (1, "🦊\x00")
    )
    assert headings("# a\n# a\n# a") == ((1, "a"),) * 3
    assert headings("  ````py\n# a\n```\n# b\n~~~\n# c\n `````\t \n## d") == ((2, "d"),)
    assert headings("~~~x\n# h\n~~~\r\n# h\n~~~ ~\n# h\n   ~~~\n# y\n~~~\n# z") == ((1, "y"),)
    assert headings("```~\n```~\n# hidden\n```\n# shown") == ((1, "shown"),)
    assert headings("  ### tail text\r\n" + "no markers\n" * 128) == ((3, "tail text\r"),)
    assert headings("before\n#invalid\nrest") == ()
    assert headings("# last #suffix\ttext  \nclean") == ((1, "last #suffix\ttext"),)
    assert headings("   ~~~\n## hidden") == ()


if __name__ == "__main__":
    check()
