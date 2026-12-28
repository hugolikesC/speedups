# Audit of editable carton packing histories

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
trusted modules. The audit checks both engines against an independent
calculation. A mismatch reports the operation and exits unsuccessfully.

A line packs whole lots into cartons with 19 slots. A lot that would
overflow starts a new carton. The incoming state records occupied slots.
The ordinary workload edits a schedule of 83 lots, previews subranges
and asks what happens if the line repeats one lot. The expected journal
records the original position, size, label flag, ending fill and whether
each lot opened a carton.

The adverse tests exercise three risks.

* A different entering fill can replace a child's cached state while a
  parent still holds a previous answer. The audit changes two lots in one
  block, writes twice to the same position, edits the partial final block,
  then revisits ranges and repeated lots. It uses 20 starting fills and
  36 positions to exercise eviction.
* Label selection crosses a common split from different endpoints. An
  unmarked interval contributes `None`. Edits toggle a mark near the
  split and add another at the last position.
* Repetition can have a transient before the cycle. With two slots already
  occupied, three-unit lots waste two slots on step six and one on every
  subsequent sixth step. A closed form checks the final fill, total waste
  and sum of running waste totals through 2⁶³ − 1 visits. The last quantity
  detects errors in the order of the transient, full cycles and tail.

The run passed 199 queries, 250 repetitions, 19 replacements and five
clears per engine. All 898 saved replies across both engines passed again
after instance deletion. Comparisons check nested types, values and order.
Opaque wrappers reject equality, ordering, hashing and truth tests.

These finite examples leave other transition graphs untested. Alternating
entering states can repeatedly replace the single tag at a tree node.
Large contributions can also make stored walk prefixes expensive even
when few distinct transitions occur.
