"""Literal filename searches in synthetic export lists and archive indexes."""

from random import Random


def cases(seed):
    rng = Random(seed)
    folder = b"exports/%06d/" % rng.randrange(1000000)

    # Pair a printed filename with a different name a pattern could select.
    pairs = (
        (b"tile[07].png", b"tile7.png"),
        (b"level[!a].svg", b"levelb.svg"),
        (b"frame[2-5].jpg", b"frame3.jpg"),
        (b"layer?.tif", b"layer4.tif"),
        (b"take*.wav", b"take014.wav"),
        (b"panel.a", b"panel-a"),
        (b"page(2).pdf", b"page2.pdf"),
        (b"part{2}.csv", b"partt.csv"),
        (b"run+1.log", b"runn1.log"),
        (br"clip\d.mov", b"clip9.mov"),
        (b"raw|edit", b"edit"),
        (b"^notes$", b"notes"),
        (b"set[.zip", b"set].zip"),
        (b"cost$5 + tax.csv", b"cost5+tax.csv"),
        (b"v1..v3.tar.gz", b"v1--v3.tar.gz"),
    )
    for literal, other in pairs:
        path = folder + literal
        cut = len(folder) + rng.randrange(1, len(literal))
        files = (folder + other, path.upper(), b"\t" + path + b"\r\n", path)
        words = (literal, other, path, path[:cut], path[cut:], path + b"\r",
                 b"/" + literal, literal + b"\n", literal)
        yield files, words

    # Unbalanced punctuation and a filename split between two documents.
    marks = (b"[", b"]", b"()", b"?", b"*", b"+", b"|", b".", b"^", b"$",
             b"\\", b"{", b"}", b"#", b"'", b'"', b"~", b"/", b"\x00", b"\n")
    yield (), marks
    yield (b"",) * 64, (b".",)
    yield (b"", b"", folder), marks
    yield (folder + b"chart[", b"v2].svg", b"chartv.svg"), (
        b"chart[v2].svg", b"[v2]", b"chart[", b"v2].svg", b"chartv.svg")
    yield tuple(folder + m + b".txt" for m in marks), marks + (b".txt", b"..txt")

    # A literal at the very end of a long listing of near matches.
    literals, plain = zip(*pairs)
    paths = tuple(folder + name for name in literals)
    for sep in (b"\0", b"\r\n"):
        line = sep.join(plain) + sep
        tail = rng.choice(paths)
        prefix = (line * (8200 // len(line) + 1))[:8200 - len(tail) - len(sep)] + sep
        files = (prefix + tail, prefix, tail[:-1], tail[-1:])
        yield files, literals + plain + paths + marks

    # Separators, invalid UTF-8 and two byte spellings of the same accent.
    entries = (b"caf\xc3\xa9[2].txt", b"cafe\xcc\x81[2].txt", b"sale\xff?.csv",
               b"sheet\x80*.csv", b"multi\nline(1).tsv", br"folder\draft[1].txt")
    separators = (b"\0", b"\n", b"\r\n", b"\t")
    yield entries, entries + marks
    yield tuple(sep.join(entries) for sep in separators), entries + tuple(
        a[-4:] + sep + b[:4] for a, b in zip(entries, entries[1:]) for sep in separators)

    # Repetitive separators and long runs of opening and closing brackets.
    for unit in (b".", b"[]", b"[+]", br"\*"):
        run = (unit * 1024)[:1024]
        files = (run * 8, run[:-1], folder + run + b".bak", b"x" + run)
        yield files, (unit, unit * 2, run, run[:-1], run[1:], run[:-1] + b"?",
                      b"x" + run[:1023], run[-1020:] + b".bak", run)

    # Similar names, missing revisions and duplicate queries across bit 63/64.
    catalog = [b"print[%03d]+(%d).pdf" % (i, rng.randrange(10)) for i in range(256)]
    rng.shuffle(catalog)
    for size in (63, 64, 65, 127, 128, 129, 255, 256):
        words = catalog[:size]
        for i in range(63, size, 64):
            words[i] = words[0]
            if i + 1 < size:
                words[i + 1] = words[0]
        files = tuple(b"\n".join(catalog[j:size:4]) for j in range(3))
        yield files + (b"", folder + words[-1]), tuple(words)
    yield tuple(folder + name for name in catalog[:64]), tuple(catalog)
