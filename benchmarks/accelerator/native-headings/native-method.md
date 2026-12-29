# A native scanner for heading lines

The extension implements the [reference scanner](../headings/reference.py) on text already in memory. It accepts one plain `str` in `_fastheadings.headings(text)` or a plain tuple of plain strings in `_fastheadings.batch(pages)`. Both arguments are positional. A page produces a tuple of `(level, title)` pairs. A batch returns one such tuple per page in order. It scans every occurrence of a duplicate page. Subclasses and other input types raise `TypeError`.

## Build and check

Use a trusted checkout, regular GIL-enabled CPython 3.10 through 3.15, matching Python headers and a C11 compiler. On macOS install the command line tools for the SDK. From this directory, choose a fresh empty destination and use the same interpreter for both commands.

```sh
out=$(mktemp -d)
python3 -IBS build.py "$out"
python3 -IBS check_native.py "$out"
```

The build prints the extension path. It uses the interpreter's linker configuration and requires no installation or network access. The check loads that binary and compares both APIs with the reference on exhaustive short inputs, fence combinations, long lines and seeded random pages. It also checks invalid calls, repeated recovery and input reference counts. Only run it on trusted files.

## Behavior and cost

The scanner finds LF with `memchr` on one-byte Unicode strings and searches wider strings by code point. A carriage return, a NUL and a Unicode line separator are ordinary text. Up to three leading spaces are allowed. One to six hashes must precede a space, tab or line end. A closing run of hashes is removed only when separated by a space or tab or when it fills the trimmed title.

Three or more backticks or tildes open a fence. A closer needs the same character, at least the opening width and only spaces or tabs afterward. Fence state ends at the page boundary.

Scanning takes linear work in the number of pages and characters. It creates strings only for accepted titles. Temporary storage includes a list of the current page's heading pairs while building its tuple. The complete result stays in memory. The scanner holds the GIL and keeps no cache. Compilation and extension loading have their own costs, which can outweigh savings on small requests.
