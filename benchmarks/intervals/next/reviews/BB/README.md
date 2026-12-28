# Checking edited interval boundaries and repeated actions

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with two reviewed, trusted files. The script executes both modules. It checks each engine separately against a direct oracle and exits with an error on the first incorrect reply or unexpected exception.

The checked run passed 2,029 operations per engine. These comprised 1,404 queries, 538 repetitions, 77 replacement batches and 10 clears. The audit also checked all 1,942 saved read replies per engine again after each scenario. It requires exact types throughout each reply, the supplied identity on empty reads and `None` from both mutators. Opaque tokens reject comparison and hashing.

## Print preview

A command emits its absolute position, incoming ink and typed value. Integers shift the ink, booleans select an ink and other values leave it alone. Repeated commands keep the same source position. The oracle maintains a separate list, writes every edit in order and reconstructs every requested record individually. With seeds 1 and 2 the audit interleaves previews of an edited document and its untouched original.

The boundary cases target stale summaries. Positions 63 and 64 share a width-13 block but lie on opposite sides of the split at 64. Repeated edits there alternate between integer zero and boolean false while the reads switch between whole documents, shrinking windows and repeated commands. Later edits move to another block and the clipped last block. Nested windows also exercise edits just inside and just outside each endpoint. A separate sweep combines 17 incoming inks with 64 right endpoints to cross both range cache limits.

## Long repetitions

The second oracle composes three-colour permutations in order. For this particular state graph, two steps suffice to reach a cycle whose length divides four. At a fixed position the next four steps restore the state and apply one permutation. Six copies of any such permutation restore all three colours. The oracle can therefore remove multiples of 24 steps after the first two, even at the maximum count of 2⁶³−1. The checks vary starting states, change an item, reuse one token at different positions and revisit earlier requests after cache pressure and clearing.

## Limits

The checks cover valid calls on arrays of up to 149 items with at most 17 states. They cannot establish correctness for every scan or edit history. Long paths before a cycle can still require a scan per new state, and inserting a checkpoint into a sorted list can shift many entries. The audit measures neither runtime nor memory.
