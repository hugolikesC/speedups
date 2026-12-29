from candidate import headings


assert headings("") == ()
assert headings("No headings\n~~ ~~~~\n") == ()
assert headings("#") == ((1, ""),)
assert headings("#\n##\t\n###   ####\n######") == (
    (1, ""), (2, ""), (3, ""), (6, "")
)
assert headings("   ### first\n #### next\n  # first\n# last") == (
    (3, "first"), (4, "next"), (1, "first"), (1, "last")
)
assert headings("    # four spaces\n\t# tab\n#x\n####### seven\n#\r\n#\u00a0") == ()
assert headings("# keep\r\n# trim ### \t\n# C##\n# a # #\n# \t #x\n") == (
    (1, "keep\r"), (1, "trim"), (1, "C##"), (1, "a #"), (1, "#x")
)
assert headings("# É🦊\x00\t###\n## \ud800\u2028# same line\n# x ###\r") == (
    (1, "É🦊\x00"), (2, "\ud800\u2028# same line"), (1, "x ###\r")
)
assert headings("# same\n# same\n## same") == ((1, "same"), (1, "same"), (2, "same"))
assert headings("# one ``` ~~~\ntext ```\n~~~ py\n# hidden\n~~~~ \t\n## two") == (
    (1, "one ``` ~~~"), (2, "two")
)
assert headings("   ````info\n```\n# a\n~~~~\n# b\n```` x\n# c\n  `````\t\n# d") == (
    (1, "d"),
)
assert headings("~~~\n~~~\r\n# a\n~~~ ~\n# b\n    ~~~\n# c\n ~~~\n# d") == (
    (1, "d"),
)
assert headings("# keep\n```lang\n# hidden\n~~~\n# still hidden") == ((1, "keep"),)
assert headings("  ```\n```\n~~~\n```\n# a\n~~~\n# b\n```\n# c\n```\n# d") == (
    (1, "b"), (1, "d")
)
assert headings("## ~~~\n  # ```\n# ``` ```\n# ~~~") == (
    (2, "~~~"), (1, "```"), (1, "``` ```"), (1, "~~~")
)
assert headings("x# y\n #\t#\t##\n# end") == ((1, "#"), (1, "end"))
assert headings("#" * 10000 + "\n# next") == ((1, "next"),)
assert headings("~" * 8192 + "\n# in\n" + "~" * 8193 + "\n# out") == ((1, "out"),)
