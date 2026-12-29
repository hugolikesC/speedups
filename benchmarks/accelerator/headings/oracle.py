"""Independent literal-line heading oracle and fixed, untimed qualification inputs."""


def lines(text):
    rows = []
    fence, width = "", 0
    for raw in text.split("\n"):
        line = raw.lstrip(" ")
        if not line or len(raw) - len(line) > 3:
            continue
        char = line[0]
        if char not in "#`~":
            continue
        n = 1
        while n < len(line) and line[n] == char:
            n += 1
        if fence:
            if char == fence and n >= width and not line[n:].strip(" \t"):
                fence = ""
        elif char != "#":
            if n >= 3:
                fence, width = char, n
        elif n <= 6 and (n == len(line) or line[n] in " \t"):
            title = line[n:].strip(" \t")
            end = len(title)
            while end and title[end-1] == "#":
                end -= 1
            if not end or title[end-1] in " \t":
                title = title[:end].rstrip(" \t")
            rows.append((n, title))
    return tuple(rows)


def probes():
    pages = [
        "", "", "\n", "\n\n", "# same\n# same\n", "# same\n# same\n",
        "\r# a\r\n#\r\n# b #\r\n# c #\n", "\t# a\n \t# b\n  # c\n    # d",
        "## ###\n## # #\n# x#\n# # # #\t", "# \ud83d\udce7\n# 📧", "# one\u2028# two\u2029# three",
        "\ufeff# title\n# \0 #\n# \ud800\n## \udfff", "# 𐀀🐚\tα̈ #\n# 漢字\t#",
        "\n".join(["````lang", "# one", "```", "# two", "~~~", "# three",
                   "```` info", "# four", "   `````\t", "# five"]),
        "# " + "#" * 8192 + "x\n# " + "#" * 8192 + "\n",
        " " * 8192 + "# far\n" + "`" * 8192 + "x\n# fenced",
        "~~~\n" + ("~" * 4096 + "!\n") * 4 + "~~~\n# restored",
        "##\t" + ("  #\t" * 2048) + "x\n" + "\n" * 1024 + "# end",
        "a" * 32768 + "\n# last",
    ]
    endings = ("", " ", "\t", "\r", "\t ##  ", "\t#x#", " a#",
               " à ##", "\N{NO-BREAK SPACE}x", "\v", "\f", " 🧪 #\t")
    for indent in ("", " ", "  ", "   ", "    ", "\t"):
        for level in range(1, 9):
            for tail in endings:
                item = indent + "#" * level + tail
                pages.extend((item, item + "\n# next\n", "\n" + item))
    parts = ["", "# a", "##\tb#", "## #", "######", "#######", "```x`",
             "~~~", " ~~", "  ```", "   ````", "    ```", "```\r", "~~~\t",
             " ```` x", "~~~\t~", "  ~~~~~", "\t# skip", "# 👣 #", "é", "#\r"]
    for marker in ("`", "~"):
        for n in (2, 3, 4, 7, 32):
            for m in (2, 3, 4, 7, 32):
                for tail in ("", "\t ", "\r", " text", "\v"):
                    pages.append(marker*n + "info\n# hidden\n   " + marker*m + tail +
                                 "\n# candidate\n" + marker*(n+1) + "\n# end")
    state = 395779
    for _ in range(256):
        block = []
        for _ in range(41):
            state = (1664525*state + 1013904223) & 0xffffffff
            block.append(parts[state % len(parts)])
        pages.append("\n".join(block))
    return tuple(pages)
