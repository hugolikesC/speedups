# Check only editable byte differences

This trial merges aligned replacements into immutable byte strings. Every
solver returns a tuple of complete rows in input order. Run
`python3 -B check.py` in this directory with Python 3.10 or later.

## Contract

A job is `(operation, rows)`. Each row is `(old, new, gate, info)`, with
equal-length byte strings for the first three fields. A gate byte of 0
locks a position and 1 allows a proposed replacement. The following
rules apply independently at each unlocked position.

| Operation | Additional input | Accept the proposed byte when |
| --- | --- | --- |
| `scan` | Aligned reference exposure | Its absolute error is strictly smaller |
| `proof` | `None` | Both ASCII letters are uppercase or both are lowercase |
| `order` | Pair of aligned stock and pack-size byte strings | Quantity is at most stock and divisible by the positive pack size |

For example, `("proof", ((b"Cat!", b"Bat?", b"\x01" * 4, None),))` returns
`(b"Bat!",)`. The initial uppercase replacement passes. The punctuation
change fails. The two identical positions require no decision.

## Implementations

* `direct` checks byte positions in order, skipping identical rows.
* `strong` compares 32-byte blocks with native byte equality. Within a
  differing block, `itertools.compress` enumerates unlocked positions.
* `optimized` converts a row's two versions and gate to little-endian
  integers. It computes `(old ^ new) & (gate * 255)`. Since each gate digit
  in base 256 is zero or one, multiplication expands it to zero or 255
  without carrying. A nonzero result byte therefore identifies exactly
  one changed, editable position. An all-zero result reuses the old row.
  Otherwise conversion back to the original width retains trailing zeros.
  A byte translation followed by forward searches finds sparse changes.
  When the count of set bits exceeds half the byte length, the solver
  switches to `compress` on the difference bytes. Bit count is a density
  heuristic and cannot change the selected positions.

All three validate only changed, editable positions. The optimization moves
position discovery into native array operations. Both alternatives defer
to the scalar row routine at 32 bytes or fewer. Each solver includes all
conversions and output materialization. No index survives the call.

## Costs and limits

For N total bytes and K editable differences, the packed method uses
O(N) native work and O(K) validation work, plus scalar processing of
short rows. In addition to the answers, temporary space is linear in the
widest row plus one list slot per row while assembling the tuple.
The direct loop has lower setup cost. Packed operations can
waste work on dense changes or short rows. The gate must contain literal
zero and one bytes. Replacements cannot insert or delete positions, depend
on earlier writes, or have observable validation side effects.

`cases(seed)` supplies sparse proposals for scan repair, proofreading and
order updates, followed by short order forms with dense revisions. Each
input contains the original data, a proposal, permissions and any reference
data. The checks compare every output with an independent scalar oracle
and cover empty rows, block boundaries, locked changes and saved results.
