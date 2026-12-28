# Index the frozen script and maintain a tree over edited sites

A tool that previews edits to a long script might keep changing just three
rules near the beginning, middle and end. A cursor can cross half the script
on every request. A segment tree over all rules always has a path of about
log₂ n edges to repair. Once the three positions are known, a tree over
three consecutive regions needs at most two internal products per repair.

`improved(payload)` returns an ordered tuple of bytes objects for the initial
version and every replacement, including duplicates. It uses only the edits
received so far. Each rule is a deterministic function of one byte, applied
independently to every position. The source and the script length stay fixed.

## Start with local edits

The moving prefix and suffix method and the competing algebraic cursor method
supply the starting point. The implementation uses three specializations.

- For key swaps, keep the full permutation and move the nearer of two cursors.
  The left cursor carries the inverse prefix and the right carries the forward
  suffix. Neither includes its own position. A left edit swaps input columns
  selected through the inverse prefix, undoing the old pair first. A right
  edit acts on output codes selected through the suffix. Build a correction
  table by swapping its columns in reverse order, then translate the full
  permutation once. This avoids maintaining a second full inverse. The
  cursors stay ordered, so an edit cannot enter the other cursor's context.
- For clipped stock changes, a suffix is a shift s clipped to its endpoint
  outputs L and H. Prepending d adds d to s and clips the new endpoints
  to the old bounds. This works because extending the old function past
  either input endpoint leaves its output constant there. A padded ramp
  gives the table by slicing. If the initial reverse scan finds a constant
  suffix, earlier edits only update the command list until the suffix itself
  changes. Their effects can then become visible again.
- For layers, each rule is linear under XOR. The packed input plane for the
  test bit times the suffix response to the toggle bit gives the entire
  contribution of a focused rule. Each byte lane holds a zero or one before
  multiplying by a byte, so there is no carry between lanes. Saving the
  overwritten plane or column on a move also handles a bit clearing itself.

For n rules, start with n units of travel. Before a nonzero move, add the
bit length of n, capped at a total of n, then charge one unit per crossed
position. If the move would overdraw the budget, freeze the current script
before making that edit. The same request becomes the first tree update.
This decision is permanent. A single long move can fit in the initial budget.

## Make arbitrary gaps cheap to split

A table A followed by B has entries B[A[x]], computed by A.translate(B).
Associativity lets us regroup these tables without reordering any rule.

1. Split the frozen version into blocks whose width is the bit length of n.
   Compile each block by reversing swaps, folding clipped shifts or building
   eight linear responses and expanding them into a table. Put the block
   products in an immutable segment tree. A range query compiles at most
   two partial blocks and combines whole blocks in order with separate
   left and right accumulators.
2. Start a second tree with one leaf covering the entire program. A leaf
   holds one mutable command at its first index and a fixed table for the
   remaining interval. Its value is the command followed by that table.
3. An edit inside the fixed tail splits the leaf at the edited position.
   For example, changing rule 6 in a leaf covering rules 2 through 9 yields
   two heads at 2 and 6 with frozen tails 3 through 5 and 7 through 9.
   Keep the latest rule at 2. Query both tails from the frozen index.
   AVL rotations rebalance the tree and preserve the leaf sequence.
4. For a known head, look up its leaf, replace the command and recompute
   parent tables until one is unchanged or the root is reached. Always
   store the new command, even if a later clip hides the change.

Inductively, every changed site since freezing is a head. No frozen tail
can contain such a change. Splitting therefore reads exactly the right
rules from the frozen version, and the root remains the product of the
current script. Equality of a subtree's entire table implies equality in
every enclosing context. This justifies stopping early even for irreversible
rules. Equal outputs on just the current source would be insufficient.

For sources longer than the alphabet, a per-call LRU holds up to 64 exact
tables and references to immutable snapshots. A repeated table can reuse
a saved answer across intervening edits. Each miss still needs a full pass
over the source. Table conversion, hashing and comparison are additional work.

## Work and limits

For a fixed byte alphabet, initialization and any later freeze each take
O(n) work. The cursor crosses at most n plus q times the bit length of n
positions over q edits. Each first split takes O(log n) work including
the two range queries, tree descent and rebalancing. With h heads, later
changes to a head use one leaf update and O(log h) internal compositions
under ordinary constant-time dictionary lookup. Space beyond the answers
includes the command list and local cursor history, then a frozen index
of O(n / log(n + 1)) tables and O(h) dynamic nodes. Flattening a range
or combining tables touches up to 256 symbols per table operation.
Returning all snapshots can require (q + 1) times the source length in bytes.

Two examples from the checks illustrate different costs.

- The three-site case cycles through positions 0, 63 and 126 sixteen times
  in 127 rules. The single cursor crosses 31 spans of 126 steps, or 3,906
  steps. The competing key cursors cross four spans of 63 every six
  requests, or 2,016 steps. Here each specialization travels 126 steps
  before switching. Freezing compiles 19 blocks and 31 internal products,
  then queries the initial tail and two tails per split. By the sixth
  edit all three heads are present. The final 42 edits need at most 84
  internal products, plus leaf work, comparisons and output. The full
  balanced tree has seven internal products per changed leaf map.
- In each one-rule revisit case, 20 edits alternate two commands on 1,024
  source bytes. Two cache misses translate 2,048 source bytes. Each
  comparator translates 21,504 source bytes across the same 21 versions.
  This counts only input passed through the final source transformation.
  The check also verifies sharing of the two immutable answers.

These are work counts. Python allocation, cursor steps and table compositions
have different costs. Dense scattered edits split most leaves and can lose to
a full segment tree built once. A short burst of jumps followed by local
edits can pay for two setups and lose cursor locality. Simple local scripts
can favor the competing cursor, especially on right-side key edits. Long
sources with unique results can spend most of their work rendering output.

The split rule also applies to an editor for chains of grayscale tone curves.
A user can repeatedly tune a few widely separated lookup tables while the
intervening stages remain fixed. General curves need ordinary table composition
during setup. The specialized cursor algebra above requires the corresponding
rule structure. Neighborhood filters and changes in script length need
different machinery.

## Verification

Run `check.py` with the trusted original module followed by the challenge
module as its two arguments. It compares all five methods to scalar rules
on both visible seeds, manual edge cases and scattered edits. It checks
types, every saved version, truncated edit streams, hidden changes exposed
by later edits and frozen range products over all byte values.
