# Distinct input revisions can produce a single state history

The reviewed replay method returned the full expected byte history on every tested snapshot. Its main limit in this audit is that it groups events by their behavior in **all** incoming states. Two different event classes can agree at the **actual** state of a particular history. Even when every output byte stays fixed, a series of these edits can produce a new memo key and a new full trace on every revision.

## Revisions that leave every output intact

The audit constructs blocks with two adjustable events and a known state at the start of each block.

* Stock starts at 12. Both a movement of 12 and one of 24 fill the store. At capacity, adding zero or one also leaves inventory full. The final movement of −12 restores the starting level.
* A cursor at column zero stays there on either backspace or line feed. A final line feed restores column zero after ordinary characters.
* In dim mode a reading of 87 forces dim and 88 preserves it. A final reading of 87 restores dim after bright readings.

Each series has 33 complete snapshots. A reflected binary Gray code changes one second event per revision and prevents repeated keys. In the scattered series, the first event of every block also toggles, including an additional event at the end of the snapshot. All 66 edits per revision change canonical classes. Each table row below was reproduced separately on all three machines.

| Pattern | Bytes per snapshot | Distinct keys | Key bytes | Distinct trace values | Trace objects | Replay positions per revision | Certificate hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Single invisible edit | 1,025 | 33 | 33,825 | 1 | 1 | 1 | 32 |
| Scattered every 16 bytes | 1,025 | 33 | 33,825 | 1 | 33 | 1,025 | 32 |
| Scattered every 17 bytes | 1,089 | 33 | 35,937 | 1 | 33 | 81 | 32 |
| Alternating two different traces | 1,025 | 2 | 2,050 | 2 | 2 | Varies | 0 |

Key bytes sum the lengths of distinct canonical strings. They exclude the corresponding packed integers, dictionary storage and answers. Object counts use the identities of the live output strings. Object sharing is an observation, never a correctness requirement.

The replay counts follow from the changed positions and the reviewed 16-byte gap rule. At spacing 16, no equal run reaches 16 bytes, and both ends change. All 1,025 positions enter a full scan. At spacing 17, one extra edit breaks one of the 64 long gaps. All other 63 gaps can be skipped immediately because the states already match. That leaves 1,089 − 63 × 16 = 81 positions. These counts exclude the first scan, discovery, packing and answer copies. A full light scan uses a bulk addition, so its digits have a different cost from scalar transitions.

With m distinct revisions of length n, the memo can retain Θ(mn) key bytes even in the single-edit case, which shares one output object. The scattered cases can also retain Θ(mn) bytes of identical output. A cap on memo capacity would limit key storage. It would leave the repeated answer copies untouched.

## An exact test for retaining the previous answer

The alternative in `audit.py` builds one certificate from the last complete trace. At each position, take the previous and next states of that trace and record which event classes map one to the other. Only the first position uses the machine's initial state. For an equal-length input, the old trace is correct exactly when every new event belongs to its recorded set. Necessity follows from the definition of the transition. Sufficiency follows by induction from the common initial state. A changed earlier state invalidates the argument for using later positions in isolation.

All three machines admit a class ordering in which every nonempty set above is an interval. Inventory uses increasing clipped movement. Light uses dim, hold, bright. Cursor operations use backspace, reset, tab, advance. For example, at column 127 the last three classes all wrap or reset to zero. The audit verifies the interval partitions against all 39,680 combinations of incoming state and raw byte.

For class x and bounds L and H, the high bits of 128 − L + x and 128 + H − x are both set exactly when L ≤ x ≤ H. Class numbers range from 0 through 48 at most. Both expressions stay between 80 and 176, so packed byte lanes cannot carry or borrow across a boundary. The prototype translates the complete input, packs it, performs the two arithmetic operations and checks every high bit. It checks length separately because high zero bytes can disappear in a packed integer.

The prototype stores only the latest certificate and shares the previous immutable answer on a hit. On a miss it recomputes the full trace and certificate. In the 16-byte scattered case it builds 1,025 trace positions and their bounds once, then examines 32,800 bytes through the packed tests. Setup also includes a 256-entry translation and a table built from 1,225 stock, 512 cursor or 6 light transitions. The audit constructs those fixed tables once per machine. Scratch storage scales with one snapshot. The supplied snapshots and required answer tuple have separate storage costs.

This approach could help a controller simulator reviewing many recalibrations that leave the same actuator states. It requires complete visible states and a suitable class ordering. It is expensive when most histories change. Alternating between two previously seen histories gives the reviewed memo 31 hits after the first two snapshots. The one-trace prototype instead checks 32,800 bytes and rebuilds all 33,825 positions. A practical next step is to retain a small bounded memo and build a certificate only after repeated invisible edits. No elapsed speed follows from the counts.

## Validation

Run `python3 -B audit.py trial.py improved.py` with the two reviewed sources as arguments. The independent reference uses modular cursor arithmetic, direct saturation and a light threshold selected by the incoming state. The audit checks exact tuple and bytes types, complete ordered histories and saved replies across later calls.

The run covered 4,912 jobs, 27,281 snapshots and 1,068,613 input bytes. It includes 4,651 ordered pairs of short words, 243 jobs stressing replay boundaries and length changes, empty streams, cold scans covering every state and byte, and the twelve series above. Cases include deletion without insertion, memo restoration, canonical zero suffixes, tab rotations and repeated failures of offset guards. All compared replies agreed. Finite tests leave other edit sequences unproved.
