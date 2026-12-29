from candidate import headings


assert headings("") == ()
assert headings("plain text\r\n#\r\n###\u00a0no\n#x") == ()
assert headings("#") == ((1, ""),)
assert headings("###\n#\n######") == ((3, ""), (1, ""), (6, ""))
assert headings("# one\n ## two\n   ###\tthree\n# one") == (
    (1, "one"), (2, "two"), (3, "three"), (1, "one")
)
assert headings("    # indented\n\t# tab\n####### seven\n#\t  ") == ((1, ""),)
assert headings("## \tC#  \n# #\n# ###\t\n## a## ###\t\n# x # #") == (
    (2, "C#"), (1, ""), (1, ""), (2, "a##"), (1, "x #")
)
assert headings("# x #\r\n## x\r\t\n# \u00a0\u2003\t#\n# a\u2028b\x00\ud800") == (
    (1, "x #\r"), (2, "x\r"), (1, "\u00a0\u2003"), (1, "a\u2028b\x00\ud800")
)
assert headings("# \U0001f4e6\t界\t###\t\n# e\u0301\n# x\u3000#") == (
    (1, "\U0001f4e6\t界"), (1, "e\u0301"), (1, "x\u3000#")
)
for char in ("`", "~"):
    opening = char * 4
    wrong = ("~" if char == "`" else "`") * 5
    for bad in (char * 3, wrong, opening + "x", opening + "\r",
                opening + "\u00a0", "    " + opening, opening + "\t" + char):
        text = f"# before\n   {opening}info\n{bad}\n# hidden\n"
        assert headings(text) == ((1, "before"),)
        assert headings(text + " " + char * 6 + "\t \n## after") == (
            (1, "before"), (2, "after")
        )
    assert headings(f"x{opening}\n# shown\n{opening}\n# hidden") == ((1, "shown"),)
