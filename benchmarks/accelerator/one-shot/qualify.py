"""Check two trusted commands on generated vaults, without reading a personal vault."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

ORACLE = "bd9f12d633fecd6fd87fe20e583245910380cfa357e86515e7b832043d8fd793"
HOME = "Start Here.md"
PREFIX = "Speedups Galaxy/"


def oracle():
    raw = (Path(__file__).resolve().parents[1] / "headings" / "oracle.py").read_bytes()
    if sha256(raw).hexdigest() != ORACLE:
        raise ValueError("unrecognized line oracle")
    ns = {"__name__": "line_oracle"}
    exec(compile(raw, "<line_oracle>", "exec"), ns)
    return ns["lines"], ns["probes"]()


def grouped(lines, probes):
    """Join only at boundaries where another heading is visible outside a fence."""
    if len(probes) != 2253:
        raise ValueError("unexpected probe inventory")
    parts, expected = [], []
    for i, page in enumerate(probes):
        # Surrogate code points in two Python-only examples have no valid UTF-8 encoding.
        text = "".join("\ufffd" if 0xd800 <= ord(c) <= 0xdfff else c for c in page)
        answer = lines(text)
        parts.append(text)
        expected.extend(answer)
        visible = lines(text + "\n# sentinel") == answer + ((1, "sentinel"),)
        if not visible or len(parts) == 32 or i == len(probes)-1:
            combined = "\n".join(parts)
            if lines(combined) != tuple(expected):
                raise ValueError("probe boundary changed an answer")
            yield combined
            parts, expected = [], []


def generated(seed):
    rng = Random(seed)
    alphabet = ('\0\b\t\n\v\f\r\x1f\x7f\x85\u00a0\u200b\u2028\u2029\ufeff'
                ' !"#&<>/\\`~α̈漢字🐚\U0010ffff')
    records = {}
    for i in range(32):
        chunks = []
        for _ in range(31):
            n = rng.randrange(0x110000-0x800)
            scalar = chr(n if n < 0xd800 else n + 0x800)
            title = "".join(rng.choice(alphabet) for _ in range(15)) + scalar
            marker = rng.choice(("#", "#", "#", "`", "~", "x")) * rng.randrange(1, 9)
            chunks.append(" " * rng.randrange(6) + marker + rng.choice(("", "\t", " ", "\r")) +
                          title + rng.choice(("", " ###", "#", "\r", "\t")))
        name = HOME if not i else f"段 {i%3}/Case {i:02} {rng.choice('φ🧩夏é')}.md"
        records[name] = "\n".join(chunks)
    return records


def vaults(lines, probes):
    yield "empty", {}
    yield "blank", {HOME: "", "nested/also empty.md": "", "wrong.MD": "# skip", "a.txt": "# skip"}
    escaped = '# "a" \\path \\\\ literal \\n / <tag> & %\n## ' + "".join(map(chr, range(32)))
    escaped += '\n# \t\u2028\u2029\u0085\u200d\ufeff\0 % #\n### tail\r\n#\r\n# last\r'
    yield "paths", {
        HOME: escaped, 'A/child.md': "# nested", "A.md": "", "A-grand.md": "# first",
        'A/dir/last.md': "# end", "A/dir.md": "# before", "A/dirzz.md": "# later",
        "A0.md": "# outside", "A/.hidden.md": "## hidden", "Z.md": "# z",
        'Résumé/Étoile "β".md': escaped, "段/␀ ␉ ↵.md": "# 🌘\n# 雪\n# α̈\n# α̈",
        "a\u2028b\u2029c.md": "# x\u2028# y", "👩‍🔧/R&D.md": "# << & >>",
        "long.md": "# " + "q"*65537 + ' "close" ##\n# after',
        "broken.md": "~~~name\r\n# skip\n~~~\r\n# hidden\n~~~~\t\n# shown\n````\n# skip",
        "ignore.md.bak": "# no", "sub/readme.txt": "# no",
    }
    pages = {f"Group {i//64:02}/P{i:04}.md": text
             for i, text in enumerate(grouped(lines, probes))}
    pages[HOME] = "### same\n### same\n#\n# empty ###\n"
    yield "prior", pages
    for seed in (286739, 873127):
        yield "generated-" + str(seed), generated(seed)


def materialize(base, pages):
    folder, archive = base / "Speedups Galaxy", base / "Galaxy.zip"
    folder.mkdir()
    size = 0
    with ZipFile(archive, "x") as z:
        for i, name in enumerate(sorted(pages, reverse=True)):
            if normalize("NFC", name) != name:
                raise ValueError("noncanonical fixture name")
            raw = pages[name].encode("utf8")
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(raw)
            member = ZipInfo(PREFIX + name, (2025, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            method = ZIP_DEFLATED if i % 2 and 0 < len(raw) < 4096 else ZIP_STORED
            z.writestr(member, raw, compress_type=method)
            size += len(raw)
    return folder, archive, size + archive.stat().st_size


def expected(lines, pages, task):
    names = [HOME] if task == "Home" else sorted(n for n in pages if n.endswith(".md"))
    rows = [(name, lines(pages[name])) for name in names]
    return (json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf8")


def check(commands):
    lines, probes = oracle()
    failures, count, size = [], 0, 0
    for label, pages in vaults(lines, probes):
        with TemporaryDirectory() as tmp:
            folder, archive, stored = materialize(Path(tmp), pages)
            size += stored
            if size >= 4 * 1024**2:
                raise ValueError("fixture size limit")
            for task in ("Folder", "Zip", "Home"):
                if task == "Home" and HOME not in pages:
                    continue
                source = archive if task == "Zip" else folder
                want = expected(lines, pages, task)
                for arm, command in commands.items():
                    count += 1
                    result = subprocess.run([*command, task, str(source)], cwd=tmp, stdin=subprocess.DEVNULL,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    if result.returncode or result.stderr or result.stdout != want:
                        raw = result.stdout
                        pos = next((i for i, (x, y) in enumerate(zip(raw, want)) if x != y),
                                   min(len(raw), len(want)))
                        failures.append(f"{arm} {label} {task} exit={result.returncode} "
                                        f"stderr={len(result.stderr)} bytes={len(raw)}/{len(want)} offset={pos}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Verified {count} exact UTF-8 outputs on six generated vaults ({size} input bytes).")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: qualify.py /path/to/speedindex /path/to/lean.py")
    go, lean = (str(Path(arg).resolve(strict=True)) for arg in sys.argv[1:])
    safe = "-P" if sys.version_info >= (3, 11) else "-I"
    check({"speedindex": [go], "lean": [sys.executable, "-B", safe, "-S", "-X", "utf8", lean]})
