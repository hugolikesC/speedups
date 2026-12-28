# Skipping redundant tests in a decision policy

A dispatch service checks two depots in priority order, then checks courier availability. Only express orders need a courier. For standard orders the service can skip the courier check. For express orders it can move that check to the front. If no courier is available, the service can reject the order without checking either depot.

A decision tree can discover both shortcuts. Each row supplies a cheap integer context, such as the service level, and a payload. The policy sees the context and asks for Boolean test results by index. It returns an integer label. The direct baseline follows the policy and caches each answer within the row.

## Building the tree

For a recurring context, simulate every combination of test answers without inspecting a payload. Record the label and the set of tests the policy requested. Three tests require eight simulated runs. Exclusive OR is false when both bits are false or both are true. Testing only those cases would miss both true answers.

At each node, keep the combinations consistent with answers so far. If their labels agree, return that label. Otherwise consider only tests whose answers still vary and that the original policy requested on every remaining combination. Such a test always exists. Follow the policy until it first asks a question whose answer is still unknown. All preceding answers are fixed, so every remaining combination reaches that question. If the policy never asked one, the labels would agree.

Each split costs one test per remaining combination plus the costs of its two subtrees. Dynamic programming reuses solutions for identical sets of combinations and chooses the lowest total. It weights combinations equally. The actual row stays among the possibilities at every step, so the tree asks only questions direct evaluation would ask on that row. Each test runs at most once. This guarantee holds for any mix of inputs.

## Costs and limits

The implementation in `experiment.py` handles one to three tests. It tracks the first 16 contexts per job and compiles on the fifth occurrence of each. Other contexts and unsupported test counts use direct evaluation. A tree with no reduction in test count is discarded. Each tracked context retains a counter and at most seven decision nodes. The cache holds no payloads.

On 1,152 synthetic rows covering color channel clipping, dispatch and document tag selection, direct evaluation made 3,328 payload tests. The automatic method made 2,122 including warm-up. Each test scanned 128 elements, so this avoided 154,368 of 425,984 element visits. Handwritten short circuits made 2,080 tests. All three methods returned the same ordered labels.

The automatic method also required 1,152 context lookups, 45 counter updates, 72 simulated policy runs and 141 candidate splits. This approach suits recurring decisions where avoiding a few expensive scans can cover discovery and tree traversal. Five rows computing parity needed all 15 direct tests even after eight simulations. Cheap tests or short jobs can leave discovery costs unpaid. A frequent context may arrive too late to enter the cache.

Policies and tests must be pure, deterministic and total, even for hypothetical answers that never occur together. Contexts, labels and valid test indices must be built-in integers. Only the ordered labels are observable.

## Applying the same stopping rule to histories

The programs in `trial.py` ask whether an earlier state can affect the final answer. They compute closing inventory, the cursor column after wrapping words and a smoothed sensor reading with rounding. Working backward, each program maps every possible incoming state to its final value. Agreement across the map permits skipping the entire earlier history. Otherwise a bounded search falls back to forward evaluation of the remaining prefix. The adverse case pairs deliveries with equal withdrawals so the final quantity can still depend on the initial stock.
