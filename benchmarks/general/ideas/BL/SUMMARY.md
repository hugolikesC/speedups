# Using one failed test to skip several ordered rules

A parcel tariff can charge a fee, apply a discount, then check whether another fee applies. Starting at 1,000 cents, adding 100 cents before a 10% discount leaves 990 cents. Applying the discount first leaves 1,000 cents. If both fees require express service, checking the service field once can rule out both fees for a standard parcel. The discount still applies if its own tests pass.

## When sharing is safe

Process records sequentially. Each rule has a guard and an action. The guard passes if all its tests pass, including when there are no tests. Each test key must identify a Boolean function of the immutable input record. It must always return a value, have no side effects and give the same answer wherever it occurs. Tests can be statistically correlated. Their evaluation order and the identity of the first failed test must be unobservable.

An action can change the running balance or stop processing. A later guard that reads the updated balance would violate the contract. Reordering a division ahead of its zero check would also be unsafe. In both cases keep the dependent operations in sequence.

## Learning what to try first

The evaluator in `experiment.py` groups up to 32 consecutive rules in a block. Its first visit scans them in order. A dictionary shared across blocks remembers each test result for this record only. A rejection enables learning on the next visit to the block.

Each rule can now retain two failed test keys as hints. Try the most recently added key first. If the hints pass, scan the original guard. A newly discovered failure replaces the oldest key when both slots are full. Each key has a bit mask of the rules in this block that remember it.

Begin with every position live. Examine the lowest live bit. When a test fails on this record, clear every live bit in its mask. Each cleared rule requires that test, so none could run. When a guard passes, execute the action and retire just that position. This preserves duplicate occurrences, the ordered state changes and the stopping position. Past failures only guide the search.

Packing takes one reference per rule. The index stores at most two links per rule and can add two dictionary checks per guard. An edit between records rebuilds the affected boundary blocks and drops their hints. Intact blocks keep their masks as their global positions shift. Finding the edit and moving block references can take linear work in the number of blocks.

## What the counts show

In one synthetic stream, each of 96 rules had a unique test followed by one shared by 24 rules. After two records with shared failures, unique and shared failures alternated. Across 48 records including warm-up, a direct scan made 7,008 test calls. Caching results per record took 4,708 calls. Adding two hints alone took 4,712. Group clearing took 2,780 calls and examined 2,676 of the 4,608 rule occurrences. It also required 192 link registrations and 2,580 mask clears.

The pattern of failures matters. Rotating among three unique failures per rule defeated both hints. Over 48 records and 96 rules, grouping made 13,536 calls against 9,216 with caching alone. Cheap tests and frequent edits can make a simple scan preferable. These counts measure work on specific inputs. Runtime also depends on the cost of each test relative to mask maintenance.

## A version for categorical fields

When tests compare fields with a small set of possible values, `trial.py` builds a mask of accepting rules for each field value up front. It intersects the masks selected by a record and reads surviving bits in order. Edits splice the same positions in each mask and the action list.

Three programs use this index to compute parcel charges and their ledger, list map strokes in drawing order and route a support request to the first matching queue. An adverse repaint case changes rules frequently and selects many strokes, leaving substantial work to enumerate and emit them.
