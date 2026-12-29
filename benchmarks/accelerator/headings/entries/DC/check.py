from candidate import headings


assert headings("") == ()
assert headings("plain text\n~~~\n") == ()
assert headings("##\n#\t\n######") == ((2, ""), (1, ""), (6, ""))
assert headings("####### too many\n#x\n    # deep\n\t# tab\n#\r\n") == ()
assert headings("   ###\tfirst\n  # next\n# next") == (
    (3, "first"), (1, "next"), (1, "next")
)
assert headings("# C###\t  \n# C### \t## \n# #\t###\n# #####") == (
    (1, "C###"), (1, "C###"), (1, "#"), (1, "")
)
assert headings("# a # ## ###\n# \t# x\t\t#\t\n# a\t #tag#  ") == (
    (1, "a # ##"), (1, "# x"), (1, "a\t #tag#")
)
assert headings("# λ\u2028雪\x00🙂 ##\r\n##\t\u00a0#\t\n#\u00a0x") == (
    (1, "λ\u2028雪\x00🙂 ##\r"), (2, "\u00a0#")
)
assert headings("   ````lang\n# a\n```\n# b\n~~~\n# c\n ````` \t\n# d") == (
    (1, "d"),
)
assert headings("# a\n~~~\n~~~`\n# b\n~~~\r\n# c\n    ~~~\n# d\n~~~\n# e") == (
    (1, "a"), (1, "e")
)
assert headings("~~~\n~~~\n```\n```\n# outside\n   ~~~~\n~~~\n# hidden") == (
    (1, "outside"),
)
assert headings("```~\n```~\n# hidden\n```\n# open\n```\n# hidden") == ((1, "open"),)
assert headings("    ~~~\n# first\n\t```\n# second\n~~\n# end") == (
    (1, "first"), (1, "second"), (1, "end")
)
assert headings("# " + "#" * 4096 + "\t " + "#" * 4097) == ((1, "#" * 4096),)
assert headings("~" * 4096 + "\n" + "~" * 4095 + "\n# hidden") == ()
assert headings("\ufeff# skip\n   # next\n\t# skip\n# \r\t") == ((1, "next"), (1, "\r"))
assert headings("\n~~~\n~~~~`\n# hidden\n  ~~~~\t\n# open") == ((1, "open"),)
assert headings("   # lead\n\n\n~\n\n## end  #\n") == ((1, "lead"), (2, "end"))
