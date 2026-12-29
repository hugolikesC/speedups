from candidate import headings


def check(text, expected):
    first = headings(text)
    second = headings(text)
    assert first == second == expected, repr(text)
    assert not first or first is not second


check("", ())
check("plain\n\n\t  ~~~\n", ())
check("#\n##\t\n###  # \t###\n####\n#####\n######",
      ((1, ""), (2, ""), (3, "#"), (4, ""), (5, ""), (6, "")))
check("#title\n ####### x\n    # x\n\t# x\n#\r\n#\v\n#\u00a0x", ())
check("# a\n# a\n## a\n# a\n", ((1, "a"), (1, "a"), (2, "a"), (1, "a")))
check("# ##  \n# a###\n# a\t##\t\n## a # #\n# b ##\r\n# c\r",
      ((1, ""), (1, "a###"), (1, "a"), (2, "a #"), (1, "b ##\r"), (1, "c\r")))
check("# \x00\udfff\u2028# inner\r\t\n## 🐳\u00a0#",
      ((1, "\x00\udfff\u2028# inner\r"), (2, "🐳\u00a0#")))
check("text `inline` ~ \n# `` ~~\n# end", ((1, "`` ~~"), (1, "end")))
check("a~~~\n# b```\n    ~~~\n# c", ((1, "b```"), (1, "c")))
check("## visible\n```open\n# hidden\n~~~\n### still hidden", ((2, "visible"),))
check("\n\n# a\n~~~\n## b\n~~~\t\n# c", ((1, "a"), (1, "c")))
for spaces in ("", " ", "  ", "   "):
    for end in ("", "\n", "\ntext ```", "\na~~~"):
        check(spaces + "###\t title #\t" + end, ((3, "title"),))
        check("intro\n" + spaces + "##\t終" + end, ((2, "終"),))
    for ch, other in (("`", "~"), ("~", "`")):
        opening = spaces + ch * 4 + " lang\n"
        hidden = "# hidden\n"
        for invalid in (ch * 3, ch * 4 + "\r", other * 6, ch * 5 + " x",
                        "    " + ch * 4, "\t" + ch * 4, ch * 4 + "\u00a0"):
            page = opening + hidden + invalid + "\n" + hidden
            check(page, ())
            check(page + spaces + ch * 5 + " \t\n  # shown", ((1, "shown"),))
check(("#" * 10000) + "\n# " + "#" * 10000, ((1, ""),))
check("~" * 10000 + "\n# x\n" + "~" * 10001 + "\n# y", ((1, "y"),))
