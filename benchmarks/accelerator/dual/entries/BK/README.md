# Reusing the second stage of a map

Dispatch slips such as `a/041` and `a/038` have different serial numbers. A first function extracts the gate code `a`. A second turns it into the heading `Gate A`. Both slips need a heading at their original position. When many slips share a gate, the heading can be calculated once and copied from the output already being built.

## Choosing when to look up a result

The implementation always prepares each item. It spends no space on raw keys, which can all be unique. Fewer than eight items go straight through two nested maps, with no tables.

Larger jobs start by checking up to 16 prepared values as they are needed. When at least one in eight positions saves a call, checking continues on every position and the next window doubles up to 256 positions. Otherwise the next 32 positions run directly. Successive unproductive windows double this gap up to 256. The next check after a gap uses 16 positions. These thresholds are heuristics. Each window supplies actual answers, and earlier keys remain available across gaps.

## Exact reuse

Separate dictionaries hold exact integers, strings and bytes. This keeps text and binary keys apart even when their hashes collide. Other types, including booleans and subclasses, go straight to the second function. The dictionaries share a limit of 4096 entries. A full table can still serve hits. The next missing key starts a fresh set of entries.

The dictionary value is an output index. With space available, `setdefault` returns an earlier position on a hit and reserves the current position on a miss. Only the earlier case reads a saved answer. Results can be `None`, `False` or unhashable objects. No result is tested or used as a key.

Each position is resolved before preparing the next. Callback exceptions propagate, including `KeyError`. An explicit callback raising `StopIteration` is converted to `RuntimeError`. In the direct maps the same exception can appear as early exhaustion, so the output length is checked immediately after every direct section.

## Limits

A short repetition inside a gap can be missed. Cheap second stages may cost less than a lookup, and repeated raw inputs still pay for preparation. A stream just beyond capacity can repeatedly displace useful entries. Key sizes and collisions affect dictionary costs. Aside from the returned tuple and output list, storage consists of bounded tables and a direct section of at most 256 input references. No state survives the job.
