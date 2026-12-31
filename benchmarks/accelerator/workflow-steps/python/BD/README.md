# Sharing paths across deterministic walks

A single walk uses doubling checkpoints. Returning to a checkpoint reveals a cycle and its signed cost. In a batch of q queries over n states, short walks of at most n/q steps can also use checkpoints. Tiny requests take at most four direct steps.

For longer requests, follow each new stretch until reaching a recorded state. A repeat within that stretch identifies a cycle. Mark a cut after its last recorded state. A merging stretch inherits the remaining distance and cost to the same cut. Prefix differences answer local requests. Beyond the cut, divide the remaining steps into whole cycles and a final prefix.

Queries ending across several joins use a second pass. A stack visits deeper attachments first, preserving the shared path at shallower depths. Subtracting the destination’s cost to the cut gives the requested total.

Expected time and storage are O(n + q). Discovering a long stretch can cost more than replaying a short request.
