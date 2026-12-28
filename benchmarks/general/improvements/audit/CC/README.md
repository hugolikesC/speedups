# A large control bank can dominate a small Boolean circuit

An audio console replays a bank of automation controls while a preview follows four channels. Three switches route a single active signal successively from channel zero to channel three. Every assignment must return the previous control bit and the requested channel bit after the assignment. The caller also needs the full final bank and all four final channels.

## A quadratic case for bounded replay

For N equal to a power of two plus one, assign each of N controls once in increasing order, flipping its initial bit. Initial bits alternate from zero. Switches read the first, middle and last controls. All three start off. At each of those edits the preview observes the channel receiving the signal. The other edits rotate the watched channel. Every edit is effective, every old bit matters, and the final bank alone requires N entries.

The reviewed signed-difference implementation chooses binary blocks here for N above 1024. The full configuration table exceeds its budget, and the byte path would require at least four times the circuit work estimate in a block capped at 4096 lanes. Counting all N controls in that estimate excludes the byte path.

In every binary block the implementation negates all starting flags, masks every history and extracts every final flag. With B equal to the ceiling of N divided by 512, those three passes visit exactly 3NB control entries. Bounding the width of each integer therefore still permits quadratic work as the bank and queue grow together. The direct evaluator keeps one mutable list of controls. It copies only the four signals for each snapshot and checks three switches, so this family takes linear work there.

| Controls and edits | Binary blocks | Control entries in three passes | Direct switch tests | Projected switch tests |
| --- | --- | --- | --- | --- |
| 1025 | 3 | 9225 | 3075 | 12 |
| 4097 | 9 | 110619 | 12291 | 12 |
| 8193 | 17 | 417843 | 24579 | 12 |

These columns count different operations. The control visits follow from the loops and block sizes. The direct test count follows from one snapshot per effective edit. The projected count uses the number of routing passes in the demonstration. The bounded evaluator itself visits only three switches per block. None of the counts measures elapsed time.

## Keep receipt state separate from routing state

The demonstration in `audit.py` collects the three control indices read by the patch. It evaluates the patch once at the start and again after each effective assignment to that set. It still reads and updates every assigned control and indexes the requested channel for every reply. It never reuses the previous watched bit just because a control lies outside the patch.

The proof follows the ordered switches. With unchanged referenced controls and fixed inputs, the first switch produces the same pair of channels. Induction gives the same result through the remaining switches. The entire snapshot stays valid until a referenced control changes.

For K edits, N controls, P switches, M channels and C changes to referenced controls, the demonstration takes O(N + K + P + (1 + C)(P + M)) work under ordinary set lookup costs. This includes building the set, initial routing, receipt production and final answers. Frequent relevant changes in a dense patch can make scalar rerouting expensive.

A packed implementation can retain one scalar bank and allocate histories only for referenced controls. The other assignments still supply old bits and observation positions. The per-block passes would then scale with the number of referenced controls. This also applies to a scene editor that replays all layer settings while previewing one group. For assembly availability, raw controls are themselves observable outputs, so those reads and the final raw goods must be served from the scalar bank explicitly.

## Verification

Run `audit.py` with the reviewed original module followed by the reviewed bounded implementation. The independent oracle searches backward through enabled rail links, evaluates small recipes recursively with minimum and maximum, and traces audio channels backward through switches. It checks complete nested types and values immediately and after all later jobs.

The test includes empty queues and all zero-, one- and two-edit sequences for three small circuits under all four initial bit pairs. A second test inserts unused controls into each circuit and renumbers the derived goods in the assembly case. After removing the inserted final bits, the replies must agree at 512, 513, 4096 and 4097 edits. This exercises configuration reuse, binary blocks and byte blocks with the same effective circuit. The three large-bank examples complete the suite.

All 2854 jobs passed, covering 101701 assignments and 6352 retained results across the two reviewed functions and the audio demonstration. The tests cover small acyclic circuits and selected long histories. They do not establish correctness for every network.
