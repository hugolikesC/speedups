# Checking ordered previews on a rotary label line

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` after
reviewing both modules. The audit returns a nonzero status on a mismatch.

Each instruction can print a design before moving the carousel. A report
contains the first 13 imprints in order and the number printed modulo the
sheet capacity. An imprint records the absolute instruction position, the
incoming slot and the design. The outgoing slot is a separate result.
Combining reports concatenates and truncates the previews and adds the
sheet positions modulo capacity. This operation is associative and order
matters. Silent moves can change the outgoing slot while preserving the
identical report object.

The callbacks use routing tables. The independent oracle uses movement
arithmetic on plain commands. It calculates a repeated command's final
slot directly and visits at most 13 print positions, even for the largest
count. Both engines receive unhashable immutable objects that reject
comparison, truth testing and iteration. The check compares types, values
and order with the oracle, checks mutators for `None` and revisits every
saved reply after subsequent operations.

## Stress cases

* The ordinary run expands a preview with both compatible and incompatible
  incoming states, corrects commands and tries repeated production runs.
* Feeder paths meet one another and enter a nine-slot ring at different
  rotations. With 24 labels per sheet, eight full turns leave the sheet
  position unchanged and fill the preview. Doubling that product returns
  the same object, yet one additional turn still matters. Replacing the
  command with a 25-slot rotation removes this stabilization. The stream
  also varies both endpoints over 540 requests around one cut.
* In the one-state run, early imprints hide edits in later pages. Blanking
  the early pages exposes the changed designs. Two pending batches then
  touch nine of 17 pages, including a duplicate write.

| Stream | Queries | Repeats | Replacements | Clears | Saved replies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 52 | 33 | 17 | 2 | 85 |
| Rotation | 568 | 554 | 14 | 1 | 1,122 |
| Hidden edits | 73 | 1 | 15 | 1 | 74 |

Both reviewed engines matched all 1,331 operations and 1,281 retained
replies per engine. This finite test can miss differences beyond the
preview that preserve both final slot and sheet position. Cycling through
139 instruction positions can also displace a useful cached route when
the position cache clears at 128 entries. The audit checks answers only.
