# Revisiting edited byte streams

The submitted cache can resume at a repeated block even when earlier input
differs. Its main risk is paying for a slice, hash and lookup on every block
while an isolated edit changes just a few actual transitions.

The independent control groups exact duplicates and uses the first stream as
a reference. For equal lengths, XOR of the big-endian byte sequences locates
edits exactly. Replay starts from a saved boundary state and stops at the
next equal state. The remaining unchanged stretch has identical transitions.
Replace the local contribution in the reference sum, or splice emitted bytes
while leaving the pending color and run length in the state. Reassemble all
answers in input order.

The trace is built only for sparse changes to a 32–8,192 byte reference,
with at most 128 differing bits and at most one differing bit per three
bytes on average. These limits bound repeated integer masking and trace
storage. Reading, hashing and converting the input still cost linear work.
The method stores one boundary per reference byte and one answer per distinct
stream. A shifted or unrelated stream may share blocks elsewhere but have
little agreement with this reference.

For independent schedules a separate sufficient test checks that the
shortest service covers the longest gap. Then there is no idle period after
the first arrival. Prefix sums of service minus gap, undoing the initial gap,
give unfinished work. Subtracting total service from the sum of those
balances gives total waiting. Byte translation tables are built inside the
call. This shortcut is specific to queues.

Across six local-edit batches, the reference plus repaired intervals account
for **2,722 byte transitions**. The distinct (incoming state, 24-byte block)
keys contain **5,976 bytes**. That is a lower bound on byte transitions for
the submitted fixed-block method, since even a bypass must process the
bytes. The counts exclude discovery, copying and output assembly. They
establish no elapsed-time advantage.

Run `python3 -B check.py PATH_TO_TRIAL_PY` to reproduce these counts and
check both seeds, 63 additional batches, exact types and saved replies.
