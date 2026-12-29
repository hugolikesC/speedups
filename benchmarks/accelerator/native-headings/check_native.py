"""Differential and API checks. Run only with a trusted build and trusted reference."""
import argparse
import gc
import importlib.util
from itertools import islice, product
from pathlib import Path
from random import Random
import sys
import sysconfig


def load(name, path):
    if not path.is_file() or path.is_symlink() or name in sys.modules:
        raise ValueError(f"expected a fresh local module at {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if Path(module.__file__).resolve() != path.resolve():
        raise ValueError("unexpected module origin")
    return module


def cases():
    # Include endings whose low bytes resemble LF, lone surrogates and embedded NUL.
    for ch in ("", "\x00", "\xff", "\u0a00", "\u010a", "\u2028", "\u2029",
               "\ud800", "\udfff", "\U0001000a", "\U0010ffff"):
        yield ch + "\n# " + ch + " ##\n###\t" + ch + "#\n# x\r\n"
        yield "# " + ch + " \t#\t#\n~~~" + ch + "\n# hidden\n~~~~ \t\n# end"
    for width in range(5):
        for word in product("#`~ \t\n\r\0x", repeat=width):
            yield "".join(word)
    for indent, n, suffix in product(("", " ", "  ", "   ", "    ", "\t", " \t"),
                                     range(1, 9), ("", "\r", "\t", "\v", "\f", "a",
                                                    " #", "\t###", " x# ", "\u00a0")):
        yield indent + "#" * n + suffix + "\n# after"
    for word in product("#x \t\r", repeat=5):
        yield "##\t" + "".join(word)
    for a, b, left, right, pad, tail in product("`~", "`~", (2, 3, 4, 9),
                                               (2, 3, 4, 9, 10), ("", "   ", "    ", "\t"),
                                               ("", " \t", "\r", "\0", " info")):
        yield (a * left + "info\n# one\n" + pad + b * right + tail + "\n# two\n"
               + a * 11 + "\n# three")
    yield "\n" * 8192 + "#"
    yield "a" * 131072 + "\n###### " + "#" * 65536 + "\t#"
    yield "#" * 65536 + " x\n# " + "\t" * 65536 + "x" + "#" * 65536
    yield "`" * 65536 + "\n# hidden\n" + "`" * 65535 + "\n# hidden\n" + "`" * 65536 + "\n# yes"
    yield "# a\t##\n" * 4096
    rng = Random(930581107)
    for _ in range(512):
        lines = []
        for _ in range(rng.randrange(1, 33)):
            pad = rng.choice(("", " ", "   ", "    ", "\t", "\0"))
            run = rng.choice("#`~x") * rng.randrange(10)
            tail = rng.choice(("", " ", "\t", "\r", "\f", "\u200b", " #\t"))
            tail += "".join(rng.choice((" ", "\t", "#", "`", "~", "\n", "\0",
                                       chr(rng.randrange(0x110000)))) for _ in range(rng.randrange(12)))
            lines.append(pad + run + tail)
        yield "\n".join(lines)


def exact(result, expected, index):
    if type(result) is not tuple or len(result) != len(expected):
        raise AssertionError(f"wrong result shape for page {index}")
    for pair, target in zip(result, expected):
        if (type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not int
                or type(pair[1]) is not str or pair != target):
            raise AssertionError(f"heading mismatch for page {index}")


def check_pages(native, ref):
    stream = cases()
    count = 0
    while pages := tuple(islice(stream, 128)):
        actual = native.batch(pages)
        if type(actual) is not tuple or len(actual) != len(pages):
            raise AssertionError("bad batch shape")
        for text, result in zip(pages, actual):
            target = ref.headings(text)
            exact(result, target, count)
            exact(native.headings(text), target, count)
            count += 1
    return count


def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except TypeError:
        return
    raise AssertionError("expected TypeError")


def check_api(native):
    class Text(str):
        pass

    class Pages(tuple):
        pass

    single, batch = native.headings, native.batch
    for f in (single, batch):
        reject(f)
        reject(f, "", "")
    reject(single, text="# x")
    reject(batch, pages=())
    for bad in (None, 7, b"# bytes", Text("# subclass"), (), [], object()):
        reject(single, bad)
        reject(batch, ("# first", bad, "# last"))
    for bad in (None, "# text", b"", [], iter(()), Pages(("# x",))):
        reject(batch, bad)
    if type(batch(())) is not tuple or batch(()) != ():
        raise AssertionError("empty batch")
    page = "".join(("## ", "test" * 37, "\t##\n"))
    good = (page, page, "~~~\n", page)
    bad = good + (None,)
    want = ((2, "test" * 37),)
    gc.collect()
    before = tuple(map(sys.getrefcount, (page, good, bad)))
    for _ in range(257):
        reject(batch, bad)
        answer = batch(good)
        if (answer != (want, want, (), want) or answer[0] is answer[1]
                or answer[0][0] is answer[1][0] or single(page) != want):
            raise AssertionError("duplicate, error recovery or page independence")
    del answer
    gc.collect()
    if before != tuple(map(sys.getrefcount, (page, good, bad))):
        raise AssertionError("retained input reference")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--reference", type=Path,
                        default=Path(__file__).resolve().parents[1] / "headings" / "reference.py")
    args = parser.parse_args()
    ext = "_fastheadings" + sysconfig.get_config_var("EXT_SUFFIX")
    native = load("_fastheadings", args.directory.resolve() / ext)
    ref = load("_heading_reference", args.reference.absolute())
    check_api(native)
    count = check_pages(native, ref)
    print(f"Verified {count} pages through both APIs, type rejection and repeated recovery.")


if __name__ == "__main__":
    main()
