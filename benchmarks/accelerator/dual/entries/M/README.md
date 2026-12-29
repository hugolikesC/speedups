# Reuse repeated values in an ordered two-stage map

`run(prepare, finish, items)` maps a tuple to a tuple in input order. It requires pure deterministic functions, immutable values and identity-independent results.

For example, ticket numbers 73, 71, 24, 31, 79 and 32 identify bins by integer division by ten. Formatting each bin number with two digits gives Bin 07, Bin 07, Bin 02, Bin 03, Bin 07 and Bin 03. All six tickets differ. Only three bin numbers need formatting.

## Which work can be skipped

An input hit supplies the completed answer. On a miss the map runs `prepare` and looks up its result before calling `finish`. This second lookup remains active even if the input cache is disabled. Each item finishes before the next callback begins. A callback raising `StopIteration` causes a chained `RuntimeError`. Other exceptions propagate.

Each stage keeps separate dictionaries for exact `int`, `str` and `bytes` keys. It reuses the lookup method until the type changes. Type identity checks exclude subclasses and other objects without invoking their comparison or hashing methods. Answers need no hashing or comparison.

Each active stage pins its first 4,095 distinct eligible keys and checks the most recent eligible miss in a separate slot before hashing. Hits leave that slot intact, so a cycle of 4,096 keys still fits. After the dictionaries fill, two alternating new keys can evict each other on every request.

## A sparse check for input repetition

Empty and singleton calls go straight through. Calls of 2 to 15 items enable both caches. For larger inputs, the map samples at most 129 positions before calling either function. Mixed sample types enable input tracking. A homogeneous sample enables it only when an eligible value repeats.

The sample covers a prefix of length s, every multiple of s through position 4,096 within the tuple, and the last position. Positions start at zero. The step s is a power of two near the square root of the length, capped at 64. For any period p up to 4,096 shorter than the tuple, round p up to a multiple of s and clip to the last position. The resulting sampled position and the position p places earlier in the prefix must match on a periodic input. This catches every such period for homogeneous eligible inputs. Irregular duplicates can escape the sample and incur extra calls.

## Costs and checks

Sampling, key comparisons, dictionary operations and output accumulation cost work. Long keys, integer hash collisions, frequent type changes and cheap functions can favor direct evaluation. Each stage retains at most 4,096 distinct reuse keys of unbounded byte size. Calls share no tables.

Run `python3 -B -S -bb check.py`. With 10,000 unique integers reduced modulo 4,096, the checks verify 10,000 preparation calls and 4,096 finishing calls. When both stages see 10,000 distinct values, each runs 10,000 times, matching the direct call counts. These counts measure callback work only.
