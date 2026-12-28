# Equipment availability for office meetings

A scheduling board shows whether each room and time slot can support a meeting. Each preview is independent and reserves nothing. The five device types, in order, are a display, a conference camera, a speakerphone, a whiteboard and a document camera.

Each item packs three flags per device, starting at the least significant bit. The first bit requests the device, the second indicates a working unit in the room and the third indicates an available loaner. A working room unit takes precedence. Higher bits above the five triples are ignored. The generated codes use only the low 15 bits. All inventory information travels with the item, so initial fields and changes are empty.

The score is the negative number of missing device types if any are unavailable. Otherwise it counts required loans. The board converts the score to a grade.

| Score | Grade | Meaning |
|---|---|---|
| Negative | 0 | Cannot supply the required kit |
| Two or more | 1 | Multiple pickups |
| One | 2 | Single pickup |
| Zero | 3 | Ready in the room |

For example, code 45 has two low triples of `101`. Both devices require loans, giving score 2 and grade 1. Code 13 replaces the second triple with `001`, leaving a required device unavailable. Its score is −1 and its grade is 0.

## Traffic

In ten ordinary planning sessions, the board compares two or three meeting profiles and then returns to the first. Each view shows 32 rooms on four floors across four time slots. Loan inventory changes between sessions and some installed equipment changes status. The 30–40 frames contain 128 items each.

The adverse stream imports 36 batches from different offices. Each batch contains 32–40 custom requests with three to five room options per request. Equipment choices and loan stocks vary independently across requests. Fewer complete codes recur, and frame lengths vary.

## Building a lookup table from the final grades

Start with one entry, grade 3 for no devices. Append a new high triple by making eight blocks from the previous table. Six triples leave every grade unchanged. Triple `001` forces grade 0. Triple `101` adds a loan, mapping grades 0, 1, 2 and 3 to 0, 1, 1 and 2. These rules hold even when the exact earlier score is unknown. Induction over the five devices gives the complete table.

The specialist uses byte translation for the loan block and concatenation for the eight blocks. It builds the 32,768-byte table once per call, then gathers the requested grades in order, including duplicates, for each incoming frame. The fallback masks higher bits if a code is outside the table's indexing range.

A general runtime could use this construction when a bounded input splits into small fields and each field has a proven update on the output categories. Two partial scores with the same category must stay equivalent after every possible next field. A sample of repeated inputs cannot establish that property. The table grows eightfold per extra device, and setup can dominate small jobs. Shared quantities or competing reservations would require different state.

Run `python3 -B check.py` to check both streams at seeds 1 and 2, every 15-bit code, hand examples, signed limits and retained replies against fresh evaluation and a separate per-device inventory count.
