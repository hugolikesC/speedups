# Sharing work in a two-stage map

A print shop loads 32 sheets per tray. The tickets `33-ochre` and `64-cream` identify different jobs, yet both prepare to the integer 2. A formatter can share the label `2 trays` between them. An exact repeat of a ticket can also skip the tray calculation.

## Choosing what to keep

Jobs of up to 24 items use nested maps directly. On longer jobs, the mapper processes 24 real positions with both lookups enabled. Each stage that recorded at least two hits stays active for up to 168 more positions. If only the prepared values repeat, this continuation omits source lookups.

When neither stage qualifies, the remaining positions before the next check run through nested maps. Checks initially start 96 positions apart. The spacing doubles up to 768 on continued misses. Even a single hit brings the spacing back to 96. A long distinct prefix therefore leaves opportunities to detect later repetition. Every position contributes its answer immediately, including those used to make the decision.

## Correctness and costs

Each dictionary accepts just one exact type at a time, chosen from int, str and bytes. Other values bypass that dictionary. This keeps equal numbers of different types separate and avoids comparisons between text and bytes. Each entry stores the first output position recorded for its key. An earlier index points to a completed result, which can be reused by determinism without inspecting the result. A newly inserted index belongs to the current position, so processing continues to the next stage.

Each item finishes before the next starts. A callback raising StopIteration becomes a RuntimeError. Direct spans detect this by checking their output length. Other errors propagate, including KeyError.

Each stage holds at most 2048 keys and clears its dictionary before a window could exceed that limit. An inactive stage retains fewer than 96 keys between checks. Direct spans copy at most 744 input references. The output uses linear storage. Large keys can still take substantial space. Short repetitive runs can fall between checks, and hashing, type checks and resets can outweigh savings on cheap functions.
