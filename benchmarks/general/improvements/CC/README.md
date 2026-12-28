# Replaying Boolean edits with signed differences

A job supplies all assignments in advance. Each answer contains the old control bit and one output **after** that assignment. The final control and output tuples are also required. For example, turning a switch on and then off can change an observation even though the final controls are unchanged.

The same problem occurs in a document editor replaying layer visibility through nested groups. Each recorded toggle can request a preview of a different group. The method works when the group rules form a fixed Boolean circuit and the edit list is independent of the previews. Feedback that determines the next edit would require a new batch boundary.

## A change at one position fills a whole interval

Choose a radix R. For one control let `a[0]` be its initial bit and `a[j+1]` its bit after edit j, including edits to other controls. Accumulate the signed differences

```
D = -a[0] + sum((a[j] - a[j+1]) * R**j for j in range(m))
```

For a block of m edits, collecting terms for each state gives

```
D = -a[m] * R**m + (R - 1) * sum(a[j+1] * R**j for j in range(m))
```

The sum on the right, with its multiplier, lies between zero and `R**m - 1`. Thus D is negative exactly when the current control is on. This holds for every prefix. Each low digit is zero or R minus one and encodes the post-edit bit. Subtraction propagates a borrow across a run of on states without visiting the intervening edits for that control.

* **Binary digits.** Start each column at minus its initial bit. Its sign supplies the old bit. Add a single power of two on a falling edge, subtract it on a rising edge and do nothing on a repeat. Mask away sign extension before evaluating the circuit.
* **Byte digits.** Initialize each byte to one. Write just one byte per edit, equal to one plus the old bit minus the new bit. Convert each row to a little-endian integer, subtract the all-ones byte pattern and the initial bit, then mask with that pattern. This leaves a zero or one in each byte. The output bytes support direct indexing without a large shift per observation.

For example, starting off and assigning on, on, off gives bytes `00 01 02` in edit order. The integer difference `0x020100 - 0x010101` is `0x00ffff`. Masking returns `0x000101`, so the three observed states are on, on, off.

## Evaluating the jobs

Rail reachability ORs enabled predecessor contributions. Kits use OR of two pairwise ANDs. Audio swaps channels by XORing a masked difference into each side. These existing circuit rules act independently at each bit position. Induction over the rules therefore gives exactly the scalar outputs in every lane. The old bit selects one row of the four possible receipts. The watched output selects a column of that row. Passing the last controls into the next block proves continuity across boundaries. For zero edits the circuit runs once on its initial bits.

The binary path caps blocks at 512 edits. For longer queues the byte path uses up to 4096 edits per block if that many available lanes cover at least four times the estimated circuit work W. W counts controls plus recipes for kits, controls plus channels and switches for audio, and controls plus events and connections for rail. These are heuristic choices. The byte path spends eight times the bit width per lane to reduce individual edit costs.

A small-state shortcut applies when W times the number of possible assignments fits within the number of edits. It memoizes the initial and subsequently visited configurations, keyed by the mask of controls differing from the initial settings. One effective edit toggles one bit in the key. A configuration fixes the entire output, including after a return to it. Prearranging each output's two receipts makes repeated observations two lookups. The size check precedes any exponential allocation. Nothing carries across jobs.

## Comparison and limits

Signed-integer replay uses suffix XOR and a column spanning the whole queue. Finite columns, the independent rival, use open intervals or a table of all assignments. Both already apply Boolean circuits to many states at once. This implementation combines that established bit-parallel technique with difference encoding, bounded blocks and demand-driven memoization. On short queues the binary variant has the same order of work as the packed alternatives.

Let K be the edit count, B the block length, r the bits per lane and L the number of integer limbs for rB bits. The binary path costs O((K + W ceil(K/B)) L) limb operations. The byte path costs O(K + W ceil(K/B) L) with fixed-size byte operations. Temporary space including replies is O(K + W L). For the memoized path, the size test bounds the stored circuit results by O(K) entries. Dictionary costs depend on the keys.

Consider K equal to two to the power q. One rail event has q connections from the origin, each with a different control. All start off. Toggle the first at every edit and observe that event. The rival's full assignment table fails its width test. Both whole-queue encodings repeatedly form powers and shift dense histories whose lengths grow with K. Their summed limb work for these operations is quadratic in K for fixed limb size. The bounded implementation takes O(K log K) work on this family, also attainable by scalar replay here.

At q equal to 12 the checked input has 4096 edits. The byte path writes 4096 event bytes into 12 initialized rows, converts the rows, evaluates 12 connections once and indexes 4096 observations. Each whole-queue packed method instead constructs 4096 position-dependent powers or suffix masks and performs 4096 individual output shifts. The byte circuit has wider operands. These work counts establish no elapsed-time advantage.

An adverse check changes a control 1031 times while watching only the rail origin. Reverse search visits zero incoming edges per observation. The bounded path evaluates all 384 edges three times, compared with a single circuit pass for whole-queue packing. Dense networks, many unchanged settings, or short jobs with cheap observations can favor existing methods. Byte conversion, copying blocks and producing the complete result all cost work.

## Verification

Run `python3 -B check.py trial.py competitor.py` with the two reviewed source files as arguments. The script compares the direct scalar result with the strong control, both previous packed approaches and the new replay. It checks exact types and order, saved answers, both visible seeds, exhaustive short edit lists, empty jobs, repeated states, batch boundaries and the adverse case.
