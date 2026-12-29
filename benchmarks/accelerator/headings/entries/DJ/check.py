from candidate import headings


assert headings("") == ()
assert headings("plain\n~~") == ()
assert headings("#") == ((1, ""),)
assert headings("   ######\tA\t###  \n# B\n# B\n##") == (
    (6, "A"), (1, "B"), (1, "B"), (2, ""),
)
assert headings("    # x\n\t# x\n####### x\n#x\n#\r\n##\u00a0x") == ()
assert headings("# C#\n## a###  ##\t\n###  ####\n#  ####\r") == (
    (1, "C#"), (2, "a###"), (3, ""), (1, "####\r"),
)
assert headings("intro\n# 雪\u2028# 🦊\x00\n## \ud800\t#") == (
    (1, "雪\u2028# 🦊\x00"), (2, "\ud800"),
)

assert headings("```py\n# hidden\n```\n# visible") == ((1, "visible"),)
assert headings("# before\n``` info ```\n# hidden\n```") == ((1, "before"),)
assert headings("   ~~~~\n~~~\n# x\n```\n# x\n   ~~~~~\t \n# y") == ((1, "y"),)
assert headings("x\n~~~\n~~~\r\n# x\n~~~ \t\n### y") == ((3, "y"),)
assert headings("```\n```\n~~~\n## x\n~~~\n# a\n```\n# b") == ((1, "a"),)

for char in "`~":
    for width in (3, 4, 17, 257):
        fence = char * width
        for bad in ("    " + fence, "\t" + fence, fence[:-1], fence + " text",
                    fence + " " + char, "x" + fence, fence + "\r", fence + "\v"):
            partial = "# first\n" + fence + " lang\n" + bad + "\n# hidden"
            assert headings(partial) == ((1, "first"),)
            for indent in range(4):
                close = " " * indent + fence + char * 2 + "\t "
                assert headings(partial + "\n" + close + "\n## end") == (
                    (1, "first"), (2, "end"),
                )

example = ("# comment\n## another\ncode ``` here\n~~~\n" * 1000)
assert headings("```\n" + example + "```\n# after") == ((1, "after"),)

# Opposite marks and a blank between marks invalidate the whole closer.
assert headings("~~~\n~~~`\n# x\n~~~ ~\n# y\n~~~~\n# z") == ((1, "z"),)
assert headings("```\n```~~~\n# x\n```\n#") == ((1, ""),)
assert headings("   # first\n   # second\n   # last\r") == (
    (1, "first"), (1, "second"), (1, "last\r"),
)
