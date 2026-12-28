# Exposed commas in a shipment manifest

A manifest viewer counts field separators as a file arrives and as operators
repair descriptions. A missing quote can change how commas thousands of rows
away are read. The result after every edit is `(final_state, separator_count)`
for the complete byte stream.

## Dialect

An unescaped `"` toggles quoting, even in the middle of a field. A backslash
escapes exactly one following byte inside or outside quotes. Only an unescaped
comma outside quotes adds one. All other bytes, including newlines and arbitrary
binary data, are ordinary. A newline never resets quoting. This is a lexical
count. Validating field positions and row widths is outside its scope.

| State | Position | Next byte escaped |
| --- | --- | --- |
| 0 | Outside quotes | No |
| 1 | Inside quotes | No |
| 2 | Outside quotes | Yes |
| 3 | Inside quotes | Yes |

The scanner starts in state 0. A pending escape consumes any byte literally
and clears its own bit. The returned state preserves unfinished quotes and
escapes at end of input. Edit offsets are byte positions in the current file.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["manifest-commas"]
log = special(b'a,"b,c",d,e', transitions, costs)
assert log.value() == (0, 3)
assert log.replace(2, 3, b"") == (1, 2)
assert log.replace(2, 2, b'"') == (0, 3)
assert log.replace(11, 11, b"\\") == (2, 3)
assert log.replace(12, 12, b",") == (0, 3)
```

## How the specialist works

`special` implements these exact tables. Each block maps its four possible
entry states to exit states and separator counts. Starting without a pending
escape, the scanner masks backslash pairs first, then escaped quotes and
commas. NUL serves as an ordinary placeholder. A remaining terminal backslash
indicates a pending escape. Splitting at the remaining quotes gives alternating
outside and inside spans. Starting quoted swaps the counts and flips the exit
quote bit.

An incoming escape changes the interpretation of the first non-backslash,
which then clears the escape bit. A quote swaps the two starting
interpretations. A comma adjusts only the outside count, adding one after an
odd number of leading backslashes and subtracting one after an even number.
Other bytes leave the same result. A block consisting entirely of backslashes
toggles the escape bit for odd length and scores zero. The empty block
preserves every starting state.

A movable block sits between two stacks. The left stack caches the actual
answer through each prefix. The right stack caches suffix answers for all four
entry states. Joining blocks uses the first exit state to select the next row
and adds the counts. Moving the active block reuses these maps. A quote edit
can therefore select a different suffix answer without rescanning distant
blocks.

Setup and persistent space are linear in file size. `value()` is constant time.
Blocks hold 512 to 2,048 bytes unless the whole file is smaller. The scanner
rebuilds at most two boundary fragments plus the replacement, borrowing a
neighbor for a short block. For `k` inserted bytes this sends at most `k + 4096`
bytes to `_summary`, including any borrowed bytes. This bound measures input
volume. Amortized edit work is `O(k + B + t)` with `B = 1024` and `t` blocks
moved or discarded. A distant jump can visit every block. Masking and
splitting use temporary space linear in block length.

## Reproduce

Run `python3 -B -bb check.py` with Python 3.10 or later. The two synthetic
streams each have 75 edits. They complete a truncated row, add a header,
quote descriptions, escape inch marks and repair handling instructions.
The checks compare every reply with a byte-by-byte table walk, independently
count the effect of open quotes on later rows, exercise interleaved binary
edits and verify all four incoming states across arbitrary block splits.
