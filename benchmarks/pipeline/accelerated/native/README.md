# Optional native writer for fixed scalar rows

This small CPython extension accepts a fixed tuple of unique string labels
and any number of same-width tuples of scalar values. Each call returns a
complete, sorted ASCII JSON reply with one final LF. Keep an instance per
stream. Earlier replies remain valid.

## Try it locally

From this directory, use regular GIL-enabled CPython 3.10+ on macOS or
Linux. You need matching Python development headers, a local C11 compiler
and a directory that supports hard links. On macOS the build uses
`SDKROOT` or the SDK found by `xcrun`. The compiler is taken from `CC`
or the running interpreter's configuration. Use a trusted local toolchain.

```sh
python3 -B check.py
```

The check explicitly builds into a temporary directory, imports that
extension in a fresh isolated interpreter with development mode enabled,
then removes the temporary directory. To keep a local build, use an
empty or new target directory. Importing the build helper does no work.

```sh
dest=$(mktemp -d)
python3 -B build.py "$dest"
PYTHONPATH="$dest" python3 -B - <<'PY'
from _fastrows import make
send = make(("west", "east"))
first = send.encode((17, None))
print(first)
print(send.encode((17, "ready")))
send.clear()
print(first)
PY
```

`from build import build` exposes `build(directory)`, returning the absolute
path of the extension. Reuse the same interpreter build and architecture.
Nothing is downloaded or installed. This uses the regular CPython C API,
so build again when changing Python minor versions. The macOS arm64 build
was checked on CPython 3.10.22, 3.13.18 and 3.15.3. Linux has a build path
but has not been tested here. Use the main interpreter with the standard
library. Free-threaded builds and Windows are outside this prototype.

## Contract

- Call `make(names)` with an exact tuple of distinct plain strings. Supply
  values in this original label order. Sorting uses Python string order
  before escaping. Distinct labels can have the same escaped spelling.
- Call `encode(values)` with an exact tuple. Plain strings, `None` and plain
  integers from −10¹⁸ through 10¹⁸ inclusive are accepted. Booleans, floats,
  subclasses and containers as values are rejected. Arguments are positional.
- Wrong types raise `TypeError`. Duplicate names, a width mismatch and
  out-of-range integers raise `ValueError`. A failed edit leaves the last
  complete answer usable. A recursive call while editing raises
  `RuntimeError`. Use one caller at a time.
- `clear()` drops the previous tuple and saved reply while keeping the
  label layout and scratch buffers. The extension has one checked path.

## Reuse and costs

[The writer](rows.c) caches label positions and a byte template containing
the JSON punctuation and escaped names. It remembers one validated tuple
and the last reply. Reusing that exact immutable tuple can return the
saved bytes immediately. An equal copy can still require checking every
row and comparing string contents. Matching values by equality requires
matching their exact previously validated type first.

For a change, the writer stages new scalar fragments and computes the
checked size of the replacement. It delegates string escaping to
`json.JSONEncoder().encode` and formats bounded integers in C. Once all
checks and allocation succeed, it copies the unchanged byte runs between
the replacements and writes the changes into a fresh buffer. First use
starts from the template with empty value slots.

Changed replies still cost at least their full byte length. Per-row
metadata and scratch space are linear in the number of labels. During
an edit the previous reply, new reply and temporary escaped strings
can coexist. Equal values in different rows can require separate work.
Dense edits and one-off calls may favor a direct encoder.

[The checks](check.py) compare full byte strings with a fresh Python
reference. They exercise numeric limits, Unicode and surrogate spelling,
widths from 0 to 1,024, aliases, sparse and dense edits, invalid inputs,
retained replies, reference release, resets and an interrupted edit.
They do not measure throughput.
