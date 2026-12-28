"""Check stable path queries and count the cost of re-entering a known root."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


def load(repo):
    spec = spec_from_file_location("checked_pathindex", repo / "speedups" / "pathindex.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(root, base, link):
    if not isinstance(base, Path) or type(link) is not str:
        raise TypeError
    if not base.is_absolute():
        raise ValueError
    path = (base / link).resolve(strict=False)
    return path.is_relative_to(root) and path.exists()


def outcome(fn, *args):
    try:
        result = fn(*args)
    except (OSError, ValueError, RuntimeError, TypeError) as exc:
        return type(exc)
    if type(result) is not bool:
        raise AssertionError("non-boolean result")
    return result


class Anchored:
    """Test a conservative extension of the existing POSIX prefix walk."""

    def __init__(self, source, root):
        self.source = source
        self.index = source.PathIndex(root)
        self.root = self.index.root
        self.chain = self.root.parts
        self.prefix = str(self.root).rstrip("/") + "/"

    def clear(self):
        self.index.clear()

    def contains(self, base, link):
        index = self.index
        if (os.name != "posix" or type(link) is not str or
                type(base) is not type(self.root) or not base.is_absolute()):
            return index.contains(base, link)

        # The strict constructor already verified the canonical ancestor chain.
        # Parse that chain only, without cancelling any unfamiliar component.
        if link.startswith("/"):
            if link.startswith("//"):
                return index.contains(base, link)
            if link.startswith(self.prefix):
                parts = link[len(self.prefix):].split("/")
                level = len(self.chain)
            else:
                parts = link.split("/")
                level = 1
        elif base == self.root and link.startswith(("../", "./")):
            parts = link.split("/")
            level = len(self.chain)
        else:
            return index.contains(base, link)

        for pos, name in enumerate(parts):
            if not name or name == ".":
                continue
            if name == "..":
                level = max(1, level - 1)
            elif level < len(self.chain):
                if self.chain[level] != name:
                    return index.contains(base, link)
                level += 1
            else:
                # The untouched tail still needs symlink and missing-name checks.
                child = index._walk(index._start, parts[pos:])
                if child is self.source._SLOW:
                    return index.contains(base, link)
                return child is not self.source._MISSING
        if level == len(self.chain):
            return True
        return index.contains(base, link)


SECTIONS = ("part", "part-2", "part-20", "partial")


def fixture(home):
    # Padding directories keep all bounded parent traversals inside the fixture.
    parent = home / "bundle" / "edition"
    root = parent / "book"
    sibling = parent / "booklet"
    for section in SECTIONS:
        images = root / section / "images"
        images.mkdir(parents=True)
        for i in range(8):
            (images / f"item-{i}").touch()
    (root / "let").mkdir()
    sibling.mkdir()
    for target in (root / "front", root / "let" / "front", sibling / "front",
                   root / "part" / "index", root / "café", root / "a #1",
                   root / "a%20b", root / ".draft", root / "..."):
        target.touch()

    symlinks = False
    if os.name == "posix":
        try:
            (root / "alias").symlink_to("part/images", target_is_directory=True)
            (root / "away").symlink_to("../booklet", target_is_directory=True)
            (sibling / "return").symlink_to("../book/part", target_is_directory=True)
            (root / "lost").symlink_to("missing")
            (root / "cycle").symlink_to("cycle")
            symlinks = True
        except (NotImplementedError, OSError):
            pass
    return root, sibling, symlinks


def probes(root, sibling, symlinks):
    # Include redundant separators without interpreting an empty first
    # component as a request for the machine's filesystem root.
    for items in product(("", ".", "..", "part", "images", "front"), repeat=3):
        tail = "/".join(items)
        for base in (root, root / "part", root / "part" / "images"):
            yield base, "./" + tail
        yield sibling, str(root) + "/" + tail

    for base in (root, root / "part" / "..", root / "missing", root / "front",
                 sibling, root.parent):
        for link in ("", ".", "..", "front", "../book/front", "missing/../front",
                     "front/../front", "part-2//images/./item-0/", "part/../partial",
                     "../booklet/front", str(root), str(sibling / "front")):
            yield base, link

    for tail in ("front/.", "front/child", "../book/./let/front", "../booklet/front",
                 "../book-2/front", "part-20/images/../../part-2/images/item-7",
                 "missing/../front", "front/../front", "./part/../../book/front",
                 ".draft", "...", "café", "cafe\u0301", "a #1", "a%20b",
                 "nul\0name", "x" * 400):
        yield root, tail
        yield root, str(root) + "//" + tail
        yield root, str(root.parent) + "/./book/" + tail

    yield root, "/" + str(root / "front")
    yield root, "///" + str(root / "front").lstrip("/")
    yield Path("."), str(root / "front")
    yield str(root), "front"
    yield root, b"front"

    if symlinks:
        for tail in ("alias/../index", "alias/../front", "alias/item-1",
                     "away/front", "away/../book/front", "away/return/index",
                     "lost/../front", "cycle", "cycle/../front"):
            yield root, tail
            yield sibling, str(root) + "/" + tail
            yield root, "../book/" + tail
        yield root, str(sibling / "return" / "index")
        yield root / "alias", "../index"


def compare(source, root, sibling, symlinks):
    queries = list(probes(root, sibling, symlinks))
    expected = [outcome(reference, root, base, link) for base, link in queries]
    for method, index in (("public", source.PathIndex(root)), ("anchor", Anchored(source, root))):
        for phase, order in (("cold", range(len(queries))),
                             ("warm", reversed(range(len(queries)))),
                             ("reset", range(len(queries)))):
            if phase == "reset":
                index.clear()
            for i in order:
                actual = outcome(index.contains, *queries[i])
                if actual is not expected[i]:
                    raise AssertionError((method, phase, i, expected[i], actual))

    # Two incorrect shortcuts must give different results on these fixtures.
    assert not reference(root, root, str(sibling / "front"))
    assert reference(root, root, "let/front")
    if symlinks:
        assert reference(root, root, "alias/../index")
        assert not reference(root, root, "index")
    print(len(queries), "queries each in cold, reverse-warm and cleared order per method")


def refresh(source, root):
    indexes = (source.PathIndex(root), Anchored(source, root))
    target = root / "part" / "images" / "new"
    keys = (str(target), "../book/part/images/new", "./part/./images/new")
    for exists in (False, True, False):
        if exists:
            target.touch()
        elif target.exists():
            target.unlink()
        for index in indexes:
            index.clear()
            for link in keys:
                assert index.contains(root, link) is exists
    print("Refresh after creation and removal passed")


def workloads(root, sibling, symlinks):
    relative, absolute, varied = [], [], []
    for section in SECTIONS:
        for i in range(12):
            name = f"item-{i}"
            tail = f"{section}/images/{name}"
            relative.append((root, tail))
            absolute.append((root / section, str(root / tail)))
            varied.extend(((root, "../book/" + tail),
                           (root, f"./../book//{section}/./images/{name}"),
                           (root / section, str(root / tail)),
                           (root / section, str(root) + f"//{section}/images/./{name}"),
                           (root, str(root.parent) + "/./book/" + tail)))
    yield "relative", relative
    yield "absolute", absolute
    yield "mixed", varied
    yield "sibling", [(root, str(sibling / f"item-{i}")) for i in range(12)]
    if symlinks:
        yield "alias", [(root, str(root / "alias" / f"item-{i}")) for i in range(12)]


def measure(source, root, queries, anchored):
    counts = [0, 0, 0]

    def counted(fn, field):
        def wrapper(*args, **kwargs):
            counts[field] += 1
            return fn(*args, **kwargs)
        return wrapper

    # These are calls to Python methods. Do not infer system call counts.
    with patch.object(Path, "resolve", counted(Path.resolve, 0)), \
         patch.object(Path, "exists", counted(Path.exists, 1)), \
         patch.object(source._Directory, "observe", counted(source._Directory.observe, 2)):
        index = Anchored(source, root) if anchored else source.PathIndex(root)
        setup = tuple(counts)
        counts[:] = [0] * 3
        results = tuple(index.contains(base, link) for base, link in queries)
    return results, setup, tuple(counts)


def report(source, root, sibling, symlinks):
    print("Batch, requests, hits, setup, public queries, anchored queries")
    print("Counts in each triple are resolve, exists, observe")
    for name, queries in workloads(root, sibling, symlinks):
        assert len(set(queries)) == len(queries)
        expected = tuple(reference(root, base, link) for base, link in queries)
        original, first, a = measure(source, root, queries, False)
        changed, second, b = measure(source, root, queries, True)
        assert all(x is y is z for x, y, z in zip(original, changed, expected))
        assert first == second
        print(name, len(queries), sum(expected), first, a, b)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the repository root as the only argument.")
    source = load(Path(sys.argv[1]))
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
        root, sibling, symlinks = fixture(Path(tmp).resolve())
        print("POSIX", os.name == "posix", "symlinks", symlinks)
        compare(source, root, sibling, symlinks)
        refresh(source, root)
        report(source, root, sibling, symlinks)
    print("PASS")


if __name__ == "__main__":
    main()
