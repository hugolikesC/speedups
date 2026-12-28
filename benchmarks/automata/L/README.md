# Word counts in an editable trail bulletin

A volunteer editor finishes a sentence, changes instructions in 12 sections,
hyphenates compound adjectives and pastes other districts' notes roughly half a
document away. The synthetic stream includes typos and backspaces. Each edit
uses byte offsets in the current bulletin.

## What counts as a word

A word is a run of ASCII letters or digits, optionally continued by more such
runs across single ASCII apostrophes or hyphens. Thus `can't` and `one-way`
each count once, while `one--way` counts twice. Underscores, zero bytes and
bytes above 127 are separators. This rule suits plain English logs. Unicode
punctuation and accented text can produce different counts from a Unicode
word breaker.

The answer is `(final_state, word_count)`. Only an alphanumeric byte arriving
from state 0 adds one. The table below gives the next state.

| Current state | Letter or digit | Apostrophe or hyphen | Other |
| --- | ---: | ---: | ---: |
| 0 outside | 1 | 0 | 0 |
| 1 after a letter or digit | 1 | 2 | 0 |
| 2 pending connector | 1 | 0 | 0 |

The empty answer is `(0, 0)`. A dangling connector leaves the preceding word
counted and preserves state 2 for a possible continuation.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["trail-report-words"]
editor = special(b"one--way", transitions, costs)
assert editor.value() == (1, 2)
assert editor.replace(4, 5, b"") == (1, 1)
assert editor.replace(7, 7, b"'") == (2, 1)
```

## Local update

The specialist assumes exactly these tables. Its bytearray keeps one class
per byte, derived from transition row 1. Call the classes S for separator, A
for alphanumeric and C for connector. Two S bytes pad each end.

Every word starts at the end of exactly one of `SA`, `SCA` or `CCA`. Each
pattern contains A only at the end, so occurrences of that pattern cannot
overlap. Three built-in `count` calls therefore give the exact score even
for chains such as `a-b-c`.

Subtract the count in the old span with two context bytes on each side, then
add it in the new span with the same context. A start strictly before the cut
cancels. Beyond the first two surviving bytes on the right, every byte still
has the same two predecessors. The final state depends only on the last two
classes and needs refreshing only if fewer than two suffix bytes survive.

A gap in the bytearray sits just after the two right context bytes. Adjacent
keystrokes can use that space while both counting windows remain contiguous.
The gap refills to 64 bytes when it would leave the range 0–128. An overwrite
of any size or a length change exceeding 64 bytes can splice directly if the
window lies entirely on one side of the gap. This keeps the typing position
available during distant pastes.

Setup takes linear time, including classification and three counting passes.
For a cut of d bytes and a paste of k bytes, the two local windows span
d + k + 8 bytes per counting pass. When at least half the file is removed,
the editor instead copies the survivors and rebuilds from the new document.
Gap movement and resizing can still take linear time.
Retained space is linear in the current length. Temporary slices may copy a
long span when the cursor jumps. Reading a saved answer takes constant time.

Run `python3 -B -bb check.py` with Python 3.10 or newer. It compares the
specialist with a bytewise table walk and a separate regular expression,
including every input byte from every state and interleaved binary edits.
