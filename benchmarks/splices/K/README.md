# Checking brace nesting while editing a template

A conference organiser edits a programme with 144 sessions. The template
uses fields such as `{title_052}` and conditional sections such as
`@if(live_052){Watch {link_052}}`. The organiser changes rooms and speakers,
edits streaming rules, moves a group of sessions and wraps the programme
in a registration check. A section can be incomplete between keystrokes.
Each seed produces 100 edits and 17 temporarily unbalanced versions.

```python
from workload import cases, merge, scan, special

editor = special(b"Report {title}", scan, merge)
assert editor.value() == (0, 0, 1)
assert editor.replace(7, 8, b"") == (-1, -1, 0)
assert editor.replace(7, 7, b"{") == (0, 0, 1)

initial, scan, merge, edits = cases(1)["template-braces"]
editor = special(initial, scan, merge)
for start, stop, data in edits:
    net, low, high = editor.replace(start, stop, data)
```

## Why pieces compose

An opening brace adds one and a closing brace subtracts one. All other
bytes contribute zero, even in malformed text. The summary gives the final
balance and the lowest and highest prefix balances, including the empty
prefix. Balanced input has `net == low == 0`. For instance, `}{` has summary
`(0, -1, 0)` and fails that test. Scanning continues after an early close.

Write the left and right summaries as `(n, l, h)` and `(m, a, b)`. Every
prefix of their concatenation either lies in the left piece or extends it
by a prefix of the right piece. The latter balances all start at `n`, so
the answer is

```text
(n + m, min(l, n + a), max(h, n + b))
```

This rule computes the summary of concatenation, hence it is associative.
The empty string contributes `(0, 0, 0)` on either side. Order matters
because a closing brace can match an opening brace in an earlier piece.

## Updating the answer

The specialist keeps one integer with bit `i` set for a brace at byte
offset `i`. It stores the braces themselves in order, in groups of 32 to
128 tokens with a cached summary each. A lone group can be smaller or
empty. Other text is discarded. Offsets refer to the current document.

For an edit, counting set bits in the surviving prefix and suffix locates
the interval in the brace sequence. Shifting the suffix bits moves each
later brace to its new byte position. Even a change to ordinary text can
move a later brace without changing the current answer.

Join the two surviving boundary fragments and the new braces. If the
result has fewer than 32 braces, absorb one neighbour if available.
Split oversized groups evenly. Combining the summaries in order gives
the whole answer. The last answer is available in constant time.

## Reproduction and limits

Run `python3 -B check.py` with Python 3.10 or later. The checks cover both
streams, every three-way split of short examples, splice and undo, and two
interleaved editors handling arbitrary bytes. A separate calculation takes
the extrema of running sums over the whole document after each edit.

| Seed | Bytes across 101 versions | Brace visits in full rescans | Upper bound for the specialist |
| --- | ---: | ---: | ---: |
| 1 | 1,609,644 | 145,629 | 21,076 |
| 2 | 1,607,396 | 145,755 | 21,078 |

These figures count iterations of the Python brace loop. Both methods
visit all initial braces. Each edit involving braces adds at most the
inserted braces plus two groups of 128 old braces. Absorbing a neighbour
visits at most 31 + 128 braces. Edits touching only ordinary text add zero.

The counts exclude byte filtering, integer operations and group management.
Shifts and population counts can touch the entire bitmap. Finding a group
and folding summaries can take linear work in the group count. Dense inputs
or short documents can leave little room for savings. Storage scales with
the current bitmap and braces. The check treats every brace literally and
does not parse escapes, quotes or field names.
