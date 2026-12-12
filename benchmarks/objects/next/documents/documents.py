"""Flat UTF-8 exports reconstructed from reviewed public Markdown bytes."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

# Family, repository-relative source and exact SHA-256. This order is fixed.
PINS = (
    ("pages", "docs/intervals.md",
     "9cce94d3aef36da36c0d789781ccd04421e7838cd5690734d068ec3ec00b2580"),
    ("pages", "docs/flight.md",
     "f96a1a8e20c2079945f53ff5b87149158244adf52e246a66c68539e3dfe7f5f8"),
    ("pages", "docs/ranges.md",
     "08ca812e0d3d2a8cc4c1036a2380f1f538360debe1d584df61db1b3b09fd3174"),
    ("pages", "docs/adaptive.md",
     "0371943a08ee945c6bee2d0a31938df742a04f803f5deee8453e5b0cd0b06c74"),
    ("pages", "docs/tracked.md",
     "73345c2c37d81bb62f6f87fbe8ff3b8b4a953822b42053822af5295565d6092d"),
    ("pages", "docs/validated.md",
     "61b3b0768a040f92d0e6d259e9b118b3e6574b5552453d71ae65e2a743865555"),
    ("pages", "docs/batched.md",
     "bb58fc88b1b031f37f96322857615439341fb095f86e1bf1dbf86efb3f870677"),
    ("pages", "benchmarks/map-guard/SUMMARY.md",
     "95e0759dddd49958f608a5ceb7ee06835959d27a18e681e95d8d04fc76f8eafa"),
    ("pages", "benchmarks/independent-races/SUMMARY.md",
     "f8659658dc5b84c3c465d01dd6f7c18b69ae7323d3be0c4ab0000c1e678e24d7"),
    ("pages", "benchmarks/flight-transfer/SUMMARY.md",
     "c7be797dffae0711cc8f78e60834e7c569df53491b59beda6d332f2833953615"),
    ("pages", "benchmarks/map-stress/SUMMARY.md",
     "2aa3a6dfc6cfa2ae2e9772d28639eb23efa326b0bdb9efac4b00562e11f17e7c"),
    ("pages", "benchmarks/interval-transfer/SUMMARY.md",
     "26b19c2a03529628bf07b1e38b4392e76c9f08754b1a976e5ca29bab2d6aeee2"),
    ("pages", "benchmarks/filter-order/SUMMARY.md",
     "da25f48e2680588ba4ea865ee7e05b840421217b97aeba76b93cb0c84281270e"),
    ("pages", "benchmarks/sampling/SUMMARY.md",
     "79e0757c3ac2cfb2dab7ddc00e22312843637d1367df64e055d6d72d03d742a8"),
    ("pages", "benchmarks/weighted-search/SUMMARY.md",
     "a72a35f511ad7bb0df612525a0a9c1df263815ad1df553415c5f8f5be57d535e"),
    ("pages", "benchmarks/changes/SUMMARY.md",
     "009ee67326c50d1f82dc75dbfd86538954b164a3611cccc23c845cbf06db608f"),
    ("pages", "benchmarks/changes/retest/SUMMARY.md",
     "af11eb43da581c50ed7a1eb7e82d98c532caa827f27144e92fdcb908c5f25118"),
    ("pages", "benchmarks/changes/validated/SUMMARY.md",
     "b44e244f5e11614b6289c388b06cf49d0bb4807b883c8b18d713da84172a7e17"),
    ("pages", "benchmarks/batched-cache/SUMMARY.md",
     "bf39201ca879ec2cf0495ab994ce1e071bb93cbc31b88e17eca4a9483efe7925"),
    ("pages", "benchmarks/batched-cache/cycle/SUMMARY.md",
     "1228dc336e86dc483d5776a09f495178f009cfc3ea64a19621fc3152979c9ff3"),
    ("pages", "benchmarks/batched-cache/native/SUMMARY.md",
     "161e0f19ffab705ba3112c0e3d8e44cf4ded9d3f2527bc2c6051a9bfe58b9743"),
    ("pages", "benchmarks/batched-cache/native/confirmation/SUMMARY.md",
     "f0307abce5b093e33549ea34a059ad121f76aeb0fcec6dbf68bd0ac846d39f36"),
    ("pages", "benchmarks/batched-cache/native/stress/SUMMARY.md",
     "80a4a8141f59c8cbb194607731713da4d8c473e94eef441c8b2c8c16f32eb4cf"),
    ("pages", "benchmarks/weighted-search/RESULTS.md",
     "deb1b6e9367055242888aa7449d0a1ac8d07fe22a3d6f8e1d555487075ade09b"),
    ("pages", "benchmarks/batched-cache/cycle/RESULTS.md",
     "9f965f261a4eb6ae9cd3584fe1169c4d7151b9d18ca348b8159974c3d66c9cb9"),
    ("pages", "benchmarks/weighted-search/multiple/RESULTS.md",
     "cde83f45cba4580632ecb657fa311969aaa0b11c8aea04651e016df555968e97"),
    ("pages", "benchmarks/record-output/SUMMARY.md",
     "6102a8c9d198f93347e4ebfe155094f47499e9339580f4b06030e1d18a9808d9"),
    ("pages", "benchmarks/graph-edits/SUMMARY.md",
     "74941d82f6433567dc1ebed4f1550b50ca317777349c6b0235b20e4187957b28"),
    ("pages", "benchmarks/pipeline/SUMMARY.md",
     "427f00de828a917cb3cdce99466bbb2e9e7b15f591c47e9149bc878a6fa7a172"),
    ("passages", "benchmarks/changes/RESULTS.md",
     "28e64d28890de7157716ae3b907737b45da1b5c2d657d0cfe5a8cd7b8cec6aa2"),
    ("passages", "benchmarks/changes/package/RESULTS.md",
     "61295199abd43a9418fd8477fe082725a7e3dfef724fc11248182d9b1d2807e6"),
    ("passages", "benchmarks/changes/retest/RESULTS.md",
     "cad97730ae332f23f9a7d50259a1c71713ca2d9f04194b5cced1f74894400396"),
    ("passages", "benchmarks/changes/validated/RESULTS.md",
     "153781658a9bde448d16c54a717aabd25fff60999447de5574298bceb4e0569e"),
    ("passages", "benchmarks/changes/retest/budget/RESULTS.md",
     "3e8cbe9df79b4b5de373bbd59b0e0f07b68ec2ee9cd3920432b3f42e31151828"),
    ("passages", "benchmarks/changes/retest/lookahead/RESULTS.md",
     "87c979d2c51f2691785eb9fadb3259838f4cb772a5dfcaafe80d550228b25bc2"),
    ("passages", "benchmarks/graph-edits/RESULTS.md",
     "3317f51841cf5febe4b13a0009f953eac7c6e41f3be2f52dc10c41f6bfba7e2e"),
    ("passages", "benchmarks/record-output/RESULTS.md",
     "56a4b722b3e8f099bb62f5cd2ab866b676f6d28cb6528f011dc622c2fd1b2949"),
    ("passages", "benchmarks/pipeline/RESULTS.md",
     "594190e8b3befb7ab8bd2f54191d8ec49f33554fc873f9a323450cdbf63a89c3"),
    ("lines", "benchmarks/filter-order/RESULTS.md",
     "bbf8b74a71798583c347d1c14ee7d571dbf6d36ff80a9d221cc7bca7de21cf8e"),
    ("lines", "benchmarks/filter-order/matched/RESULTS.md",
     "9263e673b9ac40ec91a622c5d67138e9566603a63bfbf4326f3903fb27e4abd6"),
    ("lines", "benchmarks/batched-cache/RESULTS.md",
     "d3a2e8f279e88a187ac2d93735b56f49b769b90e6b4c955eb6f706375ee197ac"),
    ("lines", "benchmarks/batched-cache/package/RESULTS.md",
     "b38d718a53b9fffd673ce4563b136f99115d5d46be9999d5443d6b8795811811"),
    ("lines", "benchmarks/weighted-search/time/RESULTS.md",
     "bf9c70b96c254e725b96681c0f2e58cf593cd5db92d33c8ea60a103b8a7d224e"),
    ("lines", "benchmarks/weighted-search/uncertain/RESULTS.md",
     "7be63930ea71bd28d782900046bf804d7c6126815aa008c8db7d1ff361a405a8"),
    ("lines", "benchmarks/independent-races/RESULTS.md",
     "cba7b948145416312cd137a3be1ab3281333d0ae2fb3c538d8b7fb5a7ee8b912"),
    ("tables", "benchmarks/batched-cache/native/RESULTS.md",
     "59835a28f80c7115e47aeda4fda54e67691ff7af108badd43ef4754c8072f96a"),
    ("tables", "benchmarks/batched-cache/native/confirmation/RESULTS.md",
     "2d8beae778b59a41328bd5b96f1abbea2896309653033c14253059aac1707b71"),
    ("tables", "benchmarks/batched-cache/native/stress/RESULTS.md",
     "3daf5728f3d6131878d0bff8d9f7a4645efe956930262ff7d39b4b1038750e10"),
    ("tables", "benchmarks/changes/retest/clocks/RESULTS.md",
     "3db28311e1e4fc70c57516ff890863a664d394469bb81d3c3767fcaa7010c81f"),
)


def _read(root, name, pin):
    path = root / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"expected regular source {name}")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"source digest mismatch for {name}")
    return raw.decode("utf-8")


def _pages(path, text):
    title = text.partition("\n")[0].removeprefix("# ")
    yield dict(path=path, title=title, bytes=len(text.encode("utf-8")),
               lines=len(text.splitlines()), markdown=text)


def _passages(path, text):
    # Preserve every byte. End each search passage at a physical line break.
    part, first, size = [], 1, 0
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        width = len(line.encode("utf-8"))
        if width > 1024:
            raise ValueError(f"line longer than the passage budget in {path}")
        if size + width > 1024:
            yield dict(path=path, first=first, last=number - 1, body="".join(part))
            part, first, size = [], number, 0
        part.append(line)
        size += width
    if part:
        yield dict(path=path, first=first, last=first + len(part) - 1, body="".join(part))


def _lines(path, text):
    for number, line in enumerate(text.splitlines(), 1):
        if line.strip():
            yield dict(path=path, line=number, text=line)


def _cells(line):
    if not line.startswith("|") or not line.endswith("|") or "\\|" in line:
        raise ValueError("expected simple Markdown table row")
    return [s.strip() for s in line[1:-1].split("|")]


def _tables(path, text):
    # The allowlisted reports use rectangular, pipe-delimited tables.
    lines, table, i = text.splitlines(), 0, 0
    while i < len(lines):
        if not lines[i].startswith("|"):
            i += 1
            continue
        labels = _cells(lines[i])
        rule = _cells(lines[i + 1])
        if len(rule) != len(labels) or not all(re.fullmatch(r":?-+:?", x) for x in rule):
            raise ValueError(f"bad table header in {path}")
        columns, seen = [], {}
        for label in labels:
            seen[label] = k = seen.get(label, 0) + 1
            columns.append(label if k == 1 else f"{label} ({k})")
        if len(set(columns) | {"path", "table", "row"}) != len(columns) + 3:
            raise ValueError(f"column collision in {path}")
        i += 2
        table += 1
        row = 0
        while i < len(lines) and lines[i].startswith("|"):
            row += 1
            record = dict(path=path, table=table, row=row)
            record.update(zip(columns, _cells(lines[i]), strict=True))
            yield record
            i += 1


def build(root: Path) -> dict[str, list[dict]]:
    """Read exactly the selected files from a trusted local repository tree."""
    base = Path(root).resolve(strict=True)
    writers = {"pages": _pages, "passages": _passages, "lines": _lines, "tables": _tables}
    scenarios = {}
    for family, name, pin in PINS:
        text = _read(base, name, pin)
        scenarios.setdefault("documents-" + family, []).extend(writers[family](name, text))
    return scenarios


def cases() -> dict[str, list[dict]]:
    """Standard benchmark entry point, relative to this file in the public tree."""
    return build(Path(__file__).resolve().parents[4])
