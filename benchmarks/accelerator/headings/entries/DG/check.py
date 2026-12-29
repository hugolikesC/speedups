from candidate import headings

assert headings("") == ()
assert headings("no marks\n~~~\n```") == ()
assert headings("#") == ((1, ""),)
assert headings("##\n#\t  \n######") == ((2, ""), (1, ""), (6, ""))
assert headings("text\n   ###\tTitle ### \t\n# Title\n# Title") == (
    (3, "Title"), (1, "Title"), (1, "Title")
)
assert headings("    # four\n\t# tab\n####### seven\n#bad\n#\r\n#\u00a0") == ()
assert headings("# ###\n## C#\n### A##\t###\t\n# \t# #") == (
    (1, ""), (2, "C#"), (3, "A##"), (1, "#")
)
assert headings("# x\r\n# y #\r\n# z\t\r") == (
    (1, "x\r"), (1, "y #\r"), (1, "z\t\r")
)
assert headings("plain\n# 雪☃\u2028# next\n##\t\x00\ud800\t#\n# \u00a0#") == (
    (1, "雪☃\u2028# next"), (2, "\x00\ud800"), (1, "\u00a0#")
)
assert headings(" ````lang\n# a\n```\n# b\n~~~~~\n# c\n```` x\n# d\n   `````  \t\n# e") == (
    (1, "e"),
)
assert headings("~~~\n# hidden\n~~~\r\n# still hidden\n~~~~\t\n# shown") == ((1, "shown"),)
assert headings("# before\n```\n# hidden\n    ```\n# also hidden") == ((1, "before"),)
assert headings("    ```\n# visible\n   ~~~ info\n# hidden") == ((1, "visible"),)
assert headings("x\n" + "#" * 7 + "\n# " + " " * 4096 + "x" + "\t" * 4096) == ((1, "x"),)
