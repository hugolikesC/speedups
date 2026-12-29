from candidate import headings


assert headings("") == ()
assert headings("plain text\n") == ()
assert headings("#") == ((1, ""),)
assert headings("  ##\tTitle  ##\t\n   ######") == ((2, "Title"), (6, ""))
assert headings("####### seven\n#word\n    # deep\n\t# tab\n#\r\n") == ()
assert headings("# a\r\n# b ##\r\n# c\r") == ((1, "a\r"), (1, "b ##\r"), (1, "c\r"))
assert headings("# ###\n##\tC#\t\n# C# ###\n# a\\#") == (
    (1, ""), (2, "C#"), (1, "C#"), (1, "a\\#")
)
assert headings("# x\n# x\n## y\n# x") == ((1, "x"), (1, "x"), (2, "y"), (1, "x"))
assert headings("🦊\n#\u00a0no\n# \x00漢字\u2028e\u0301\t#\n### \ud800") == (
    (1, "\x00漢字\u2028e\u0301"), (3, "\ud800")
)
assert headings("a # skip ## again\n   # \tkeep\t##\ntext #") == ((1, "keep"),)
assert headings("### first\n~~~open\n# hidden\n```\n# still hidden") == ((3, "first"),)
assert headings("   ````lang\n```\n# hidden\n```` \t`\n# hidden\n  `````\t\n# ok") == ((1, "ok"),)
assert headings("~~~\n~~~\r\n# hidden\n~~~\u00a0\n# hidden\n~~~ \t\n# ok") == ((1, "ok"),)
assert headings("    ~~~\n# a\n\t```\n# b\ninline ```\n# c") == ((1, "a"), (1, "b"), (1, "c"))
assert headings("~~~\n```\n# x\n~~~\n# a\n```\n~~~\n# y\n```\n# b") == ((1, "a"), (1, "b"))
assert headings("# ``` inline\n## ~~~\n# #1#") == ((1, "``` inline"), (2, "~~~"), (1, "#1#"))
assert headings("#" * 70000 + " X\n# end") == ((1, "end"),)
assert headings("~" * 70000 + "\n# x\n" + "~" * 70001 + "\n# y") == ((1, "y"),)
