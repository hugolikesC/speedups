# Stable ranking directly from tab-separated bytes

Use a standard GIL-enabled CPython 3.10 through 3.15 with headers and a C compiler. From this directory on macOS or Linux, build and check the module for the interpreter that will load it.

```sh
python3 -IBS build.py
python3 -IBS -bb -X dev check.py
```

```python
import rankfile

a = b'2\t["Moss","other"]\tA\n'
b = b'1\t["Elm",""]\tB\n'
c = b'2\t["fern","other"]\tC\n'
assert rankfile.rank(a + b + c, limit=2) == b + c
```

Supply trusted plain bytes. Each line consists of a canonical signed 64-bit decimal integer, a compact UTF-8 JSON array of exactly two strings and a printable ASCII identifier of 1 to 40 bytes. Separate the fields with tabs and terminate every line with LF. JSON escapes may represent control characters. Each decoded string must contain only Unicode scalar values. Use `None` for all rows or a nonnegative plain integer for a maximum count. The returned bytes preserve each selected line, its LF, original escapes and spelling.

The module scans line spans and maps integers into unsigned order. For one requested result it keeps the entire minimum group. Otherwise it distributes rows by one byte at a time, starting with the low byte of each integer’s distance from the minimum. Every pass keeps the previous order within a bucket.

Only groups with several rows and a place in the result need labels. Each member of a qualifying group contributes its entire first string even when only one place remains. The decoder expands JSON escapes including paired surrogates and calls Python’s `str.casefold()`. It compares the resulting strings, then the line offsets, so equal keys preserve arrival order. It copies the chosen lines directly into the result. The second string and identifier never take part in ordering.

This specialized implementation trusts the input format. It can reject malformed input or accept it without fully checking it. It skips unused fields and can skip whole labels. Validate separately before using data from an untrusted source. The caller owns file reading, writing and any launch measurement.

Two arrays reserve 64 bytes per input row on a 64-bit Mac, plus the output, the current tied group’s folded labels, temporary decoding buffers and system sorting workspace. Nearly equal keys can reduce the number of integer passes. A single large tie still requires decoding every label. No parsed rows, labels or previous answers survive a call.
