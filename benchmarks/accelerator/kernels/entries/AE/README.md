# Sharing a postprocessing step only when scores repeat

Build a stream with `make(score, post, initial, k, capacity)` and pass each frame to `apply(items, changes)`. The stream applies every replacement first. A plain score takes one item. A watched score also receives a field reader. With no k the reply contains the final value at every position. With k it contains the winning positions, ordered by decreasing final value and then increasing position.

## Bound the extra lookups by observed reuse

Evaluate the score once for each distinct source key needing work. A separate dictionary maps exact score values to post results, so different keys can share the second step. Start with up to eight dictionary probes. During this evaluation only misses grow the dictionary. Its growth therefore gives the exact number of misses without a counter update on every hit.

After probing m values, continue only when at least one quarter have hit. Probe at most another m values and check again. If the test fails, map the post function directly over the rest of the score iterator. This uses the same current frame without replaying any score call.

Let h count the hits observed during this evaluation. Every extension starts with m ≤ 4h and ends with at most 2m probes. Thus at most the larger of 8 and 8h scores go through the memo. This bound excludes cache maintenance. An empty memo and 257 distinct scores cause eight probes and 257 post calls. If all 257 scores are equal, one post call suffices. A prefix with few hits can hide reuse farther along, and small groups may spend their entire evaluation probing.

## Stop changes at the last observable difference

Each resident source key stores its final value. In watched mode it also subscribes to each field it actually read. If those field values stay unchanged, deterministic execution follows the same path even when earlier reads control later ones. A changed field invalidates its subscribers. Recomputing a key replaces all its subscriptions, even if its final value stays equal.

For example, changing a selector may switch a key from one field to another while both scores fall below a hidden threshold. The next edit to the newly selected field still has to reach this key. The kernel compares actual post results and never assumes that two equal outputs establish an interval of equal answers.

When the ordered items repeat, identical final values preserve the previous reply. For ranking, changes strictly below the old cutoff are also invisible. If a value reaches or leaves a tie at the cutoff, the kernel builds a set of keys through the last winning position on demand. A changed key absent from that set occurs only later, so every copy still loses the tie provided neither value exceeds the cutoff. These checks leave all winning positions and their values intact. The saved vector remains a valid example of the current ranking even if losing values have since changed. A new vector exactly matching that example can reuse the same answer.

## Costs and limits

With capacity C and F fields, the stream retains at most C source keys, C post inputs and one ordered frame of at most C positions. Source overflow keeps the first C distinct current keys. Post overflow keeps the most recently inserted entries up to half capacity rounded up. Zero capacity discards all frame data. There are O(F + C) persistent entries plus dependency links, up to O(FC) in dense cases. Temporary indexes can cover a whole frame.

A fresh n-position frame takes expected linear dictionary work plus callbacks, dependency maintenance and up to O(n log n) for sorting. Costs also depend on integer sizes and hash collisions. Invalidating fields visits their subscribers and removes the affected keys' old links. Comparing frame tuples or building the cutoff prefix can scan the whole frame. Broad changes, many dependencies and repeated cache eviction can outweigh reuse.

The transferable rule is to budget memo probes separately at each pure stage and propagate changes only after comparing that stage's visible outputs. Run `python3 -B check.py` for direct differential checks, branch changes, threshold ties, retained results and storage bounds.
