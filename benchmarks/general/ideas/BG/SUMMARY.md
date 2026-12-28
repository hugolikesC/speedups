# Sharing ordered replay across versions of an edited sequence

Suppose a warehouse needs the balance after each correction to its transaction log. Start with no stock, receive three units and fill as much of a four-unit order as possible. The first report shows zero on hand and one unit of unmet demand. Insert a receipt of two units at the front. Replaying the revised log leaves one unit on hand and no shortage. Delete the three-unit receipt and the shortage rises to two units. The processor must return all three reports in order along with the final log.

Two revisions can enter the same stretch of transactions with identical stock and shortage totals, then diverge again after different deliveries. The processor can compute the shared stretch once even when the final reports differ.

## How the batch works

The method in `experiment.py` takes a known queue of insertions, deletions and replacements. Each edit uses positions in the current sequence and may request a reply. If the next edit depends on that reply, end the batch there.

Split the source into pieces at edit boundaries. Each piece records the range of replies in which it appears. Deletion closes that range but leaves the piece available to earlier replies. Locate all later cuts by counting only live items. This keeps duplicate occurrences separate even when positions shift. Reading the pieces still open at the end gives the final sequence, including edits after the last reply.

Give each requested version a state slot with the same initial value. Visit the pieces in order, advancing only the states of versions that contain the current piece. Start each shared piece with an empty dictionary. Its first traversal must process every item. At offsets 0, 1, 5, 21 and so on, look up the offset and incoming state. On a miss, process the next block, starting with one item and quadrupling the block length each time. Save the piece's final state under the missed keys for later replies. A hit skips the rest of that piece. Discard the dictionary before moving to the next piece.

Each block runs exactly once per distinct entering state. The first reply with that state cannot have hit the cache earlier, since the matching reply would have reached that state too. Sparse checkpoints can delay recognition of a match. At a given checkpoint, equal states see the same remaining input within the piece.

This guarantee requires immutable inputs and hashable immutable states. Every step must be pure, deterministic and defined for all valid inputs. Include position, parser mode or other relevant history in the state. Observable object identity or hidden mutable data breaks the argument. Steps remain in order and need no associativity or commutativity.

## What the counts show

In a synthetic inventory batch of 96 requests, all 32 replies differed. Full replay took 61,168 transaction steps. An incremental baseline saved the state after every transaction, restarted at the earliest change and stopped when states agreed in the unchanged suffix. It took 59,797 steps. Sharing took 6,092 steps, plus 3,561 piece visits, 2,288 reply updates, 2,412 dictionary lookups and 547 stores. The dictionary peaked at 21 entries.

Splitting and shifting the piece list can take quadratic work in the number of edits. Each reply needs state storage, and expensive hashing can outweigh avoided steps. On 32 pixel previews in a smooth color ramp, incremental replay needed 11,423 steps and sharing needed 12,521. Permuting those same colors changed the incremental count to 46,839 and left sharing at 12,521.

## Online previews

The online variant in `trial.py` remembers up to eight transitions for each piece of 24 or more items. The tests track the cursor in a quoted import row, check whole-order fulfillment after backdated stock changes and blend a pixel after palette changes and new brush strokes. A fourth workload scatters new receipts through a ledger to stress fragmentation and frequent changes in entering state.
