# Budgeting backward liveness analysis for batch replay

A warehouse report needs final balances after 116 transfers, a physical count of eight bins and four more transfers. Each count replaces the earlier balance of its bin. Once a backward scan reaches all eight counts, it can discard the first 116 transfers without inspecting them.

Suppose a count sets a bin to seven and a later transfer tries to add one item from an empty bin. The transfer fails. Discarding the count because the transfer names that destination would lose the seven. The analysis keeps both balances because the source determines whether the transfer occurs and the destination can retain its value.

## Finding the necessary operations

The entire sequence must be known. A small fixed set of slots holds immutable values. Only the final requested values are observable. Each operation must be deterministic, free of external effects and defined even when irrelevant slots differ from those in a full replay. An audit log of every transfer would violate this contract.

A bit mask identifies live slots, those whose values may affect an answer. For each step in reverse order, compare it with a mask of all possible writes. If the masks do not intersect, skip the operation. Otherwise save it and compute which inputs are needed before it runs. A conservative rule removes unconditional replacements and adds every possible read, including branch conditions.

Two states agreeing on those inputs must agree on the required outputs after the step. Applying that rule backwards justifies replaying the saved operations in their original order. Reading the requested indices at the end preserves order and duplicates.

## Limiting the cost of discovery

Process consecutive blocks of up to 128 operations in forward order. Require all slots at intermediate boundaries and only the requested slots at the final boundary. Within each block, the backward pass can keep one operation per eight steps, rounded down. Each successful elimination leaves that allowance intact. If the mask empties, discard the unexamined prefix. If the allowance runs out first, execute that prefix directly before replaying the saved steps.

Each job constructs masks from output indices and operands. No cache needs warming or invalidation. The stack holds at most 16 operation references. Large masks span multiple machine words, and each retained operation needs an input mask and a stack entry. Avoided work must cover this setup, the mask tests and the extra traversal.

## Observations and guarantees

For the stocktake in `experiment.py`, the method ran 12 of 128 operations and made 24 of the 443 bin accesses required by direct replay. It also ran 12 write tests and computed 12 input masks. The final balances matched.

When only two smoothed series were requested, inspecting all 48 operations left six to execute. Limiting the scan to six inspections instead left 43. In a sequence of translucent blends, all 512 operations still ran and the analysis added 64 write tests. An opaque redraw just beyond the allowance can also leave a long prefix intact.

For any sequence of N operations, each write test either eliminates one call or consumes an allowance. The total number of calls to execute operations and test writes is therefore at most N plus one eighth of N. This bound counts calls. Their costs can differ substantially.

## Applying the rule inside an operation

The programs in `trial.py` composite a shaded backdrop behind dashboard panes, reconcile nightly prices with event rates and promotions, and format document lines under nested styles. Each position depends only on its own history and immutable inputs. A later replacement can hide the middle of an earlier range while leaving both ends visible. The planner splits a range into up to four surviving runs. With more runs it uses one enclosing interval. The adverse case applies cumulative fees with scattered single-night overrides that fragment the surviving ranges.
