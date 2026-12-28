# Reusing calculations across queued edits by tracking field reads

An editor queues three previews. It shows page one, switches to page two, then edits page two and returns to page one at the original width. A cache keyed by the whole document misses. A cache of the last preview holds page two. The first preview remains valid if the layout depends only on the page number, its revision and the width.

A basket quote needs prices for the selected items. A calendar search can stop as soon as it finds three consecutive free slots. Tracking reads reveals which fields matter, even when a branch selects them.

## Matching versions

In `experiment.py`, each request updates existing fields and yields one reply after all its writes. The queue is fixed in advance. The algorithm copies the initial state, reserves a reply slot per request and processes up to 64 requests per block. It indexes write positions by field and keeps one bit per unanswered request.

At the earliest unanswered position, the calculation reads fields through a proxy. All later unanswered positions start as candidates. On first reading an edited field, the proxy uses the current value and later writes to find intervals of constant value. It combines intervals carrying the same value into one bit mask, even when another value intervenes. The proxy intersects the candidates with the mask for each observed value. Unedited fields need no mask.

Every surviving version agrees on the reads so far. Determinism forces the same next read or the same return. The implementation places the immutable result in every matching slot. It still applies every edit in order, including edits whose replies are already known. This preserves reply order and the final state. With grouping enabled throughout, each distinct ordered sequence of keys and values requires one execution per block. Different sequences can yield equal results.

## Costs and limits

An indexed block starts cold. Every write adds one position to the index. Each field converted to masks costs one initial interval plus one per later write. When candidates remain, each read probes the index and may require a mask intersection. Each reused answer still needs an output reference. The index is discarded at the block boundary. Skipped calculations must cover this work and the proxy overhead.

The default policy uses direct replay for blocks shorter than eight requests or averaging over four writes per request. After every four calculations, grouping stops if they filled fewer than four extra slots. In a test with four distinct values followed by a constant, the policy made all 64 calls. A cache checking only the last calculation's dependencies made five.

In a synthetic page layout test, direct replay and the last-result cache each made 64 calls for 64 replies. The default policy made 34, visiting 4,080 words against 7,680 for direct replay. It indexed 192 writes, built 71 masks and performed 60 intersections. For 64 calendar queries with dispersed edits, direct replay inspected 418 slots and grouping inspected 151. With edits in scan order, the counts were 1,663 and 1,629. These observations depend on the workload.

The calculation must terminate, be deterministic, have no side effects and observe changing state only through successful lookups. Keys and values must be plain integers. The calculation cannot retain or iterate over the mapping, inspect object identity or depend on hidden inputs. Replies must be immutable and observed by value. Feedback from replies into future edits rules out this batch design.

## Online previews

A related implementation in `trial.py` learns a decision tree as edits arrive. Nodes select fields, edges represent values and leaves store replies. The programs wrap words under changing page styles, assign arriving jobs to available workers and quantize grayscale pixels with optional error feedback. The adverse case sweeps distinct page widths to expose the cost of learning paths that never recur.
