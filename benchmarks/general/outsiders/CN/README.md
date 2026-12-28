# Where to change rolls in a vinyl sign order

This application uses the CN `lines` operation to plan production. A sign
shop prints panels in installation order. Each panel has a positive length
in centimetres. Consecutive panels on one roll need a one-centimetre gap.
A roll takes as many whole panels as fit without reordering. The first roll
is already threaded. Each replacement loses a fixed length to threading.

Field 0 selects a stock profile from lengths in fields 1–3. Field 4 selects
zero loss or one of the two feed allowances in fields 5–6. All panels fit
individually with room to spare. After each edit the preview lists the
exclusive panel ends on successive rolls. For lengths 4, 3, 5, 3 and a
roll length of 9, zero loss gives ends (2, 4). Losing one centimetre on
replacements gives (2, 3, 4). The full reply also includes the final settings.

## Workloads

* **Ordinary** orders contain runs of three to six copies per design. The
  operator revises a stock profile and feed allowance, then compares other
  stock and feed choices. Dimensions reflect nominal sizes. Identical panels
  stay together in the input but a roll can end between copies.
* **Adverse** orders contain just 9 to 14 custom panels. The operator
  surveys lots of shorter rolls, entering each lot's guaranteed length and
  measured feed loss separately. Each edit needs a preview. The measurements
  vary in both dimensions, and scanning this short order costs little.

## Specialist

The specialist builds cumulative lengths once, adding one gap per panel.
Subtracting two prefix totals counts one excess gap, so a binary search
uses the available length plus one. It finds each break without visiting
every intervening panel. The specialist caches immutable plans within the
job by the selected length and actual feed loss. It processes edits in
order and retains even inactive changes in the final settings.

For N panels and Q edits, setup takes O(N) work and the dictionary takes
expected O(Q) operations. Each distinct pair producing B rolls adds
O(B log(N + 1)) search work and B stored ends. Many short rolls can favor
a scan. The model assumes uniform stock for each plan and a fixed gap.
It does not solve cutting stock with arbitrary reorderings or mixed rolls.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
