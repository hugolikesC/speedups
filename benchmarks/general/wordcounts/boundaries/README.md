# Exact edit boundaries for immutable documents

Given complete old and new snapshots, find one contiguous replacement by trimming unchanged ends. No hash, precomputed index or prior version metadata is required. The Python implementation has no external dependencies. A separate C11 backend for CPython uses the same positional API.

~~~python
import fastdiff

old = "colour = blue\n"
new = "colour = sky blue\n"
a, b, p, q = fastdiff.bounds(old, new)
assert (a, b, p, q) == (9, 9, 9, 13)
assert old[:a] + new[p:q] + old[b:] == new
~~~

Use two plain bytes objects or two plain str objects. Offsets count bytes or Unicode code points respectively. No decoding or normalization occurs. Combining characters, embedded NULs, surrogates and non-BMP characters are ordinary units. The result need not respect a grapheme, token or line boundary. For a nested edit use bounds(old, new, a, b, p, q), comparing old[a:b] with new[p:q] without first copying those intervals. Supply four plain integers in valid half-open order. Results are expressed in the original coordinates. All arguments are positional.

**bounds** maximizes the common prefix and then the remaining common suffix without overlap. This gives a shortest single replacement and fixes ambiguity by putting as much matching text on the left as possible. Equal windows have empty changed ranges at their respective right ends.

**peel** reproduces the existing word counter's earlier 32-byte block decisions, prior to seam repair. It also supports the same block rule in units of Unicode code points. The old greedy allocation can give a large suffix priority over a shorter prefix. For example

~~~python
old = b"a" * 80
new = b"a" * 63 + b"!" + b"a" * 64
assert fastdiff.bounds(old, new) == (63, 63, 63, 111)
assert fastdiff.peel(old, new) == (0, 16, 0, 64)
~~~

## Optional native implementation

Use a trusted compiler with development headers for the running GIL CPython 3.10+ on macOS or Linux. The module uses the full CPython API. It holds the GIL during the comparison. A build requires an empty output directory and produces an interpreter-specific shared library.

~~~python
from pathlib import Path
from tempfile import TemporaryDirectory
from build import build
import fastdiff

with TemporaryDirectory() as d:
    api = fastdiff.load(build(Path(d)))
    assert api.bounds(b"label", b"labels") == (5, 5, 5, 6)
~~~

Keep using fastdiff.bounds and fastdiff.peel directly when a native build is unavailable. Load only a trusted matching library. The native backend reads the existing Unicode storage and widens mixed-width comparisons without allocating an encoded document.

## Checks

Run from this directory. Supply the optional source checkout path for differential checks against speedups.words and benchmarks.general.wordcounts.incremental. The tests create synthetic documents only. No history, transfer applications, timings or Git operations are needed.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb -X dev check.py --build
python3 -I -B -S -bb -X dev check.py --build --checkout /path/to/speedups
~~~

The tests compare with scalar longest-end scans and literal block allocations. They also exercise window offsets, incompatible types, all byte values, storage-width transitions, shifted aliases, repetitive overlap, empty windows, long identical ends and unrelated changes. Every pair of block capacities is tested for one through 32 available blocks. To use an existing build pass --native FILE in place of --build.

The optional [word adapter](seams.py) uses the existing separator repair and recursive anchor rules. Call word_gaps(old, new, api.peel, words) to retain the original regions. Calling it with api.bounds instead can change regions, split decisions and recount costs. In both cases check skipped bytes, legal token cuts and the full token-count delta. Substituting raw edit bounds directly into a word counter can count partial words. See [the scan analysis and proposed measurements](ANALYSIS.md).
