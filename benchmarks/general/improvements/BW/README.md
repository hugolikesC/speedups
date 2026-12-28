# Narrowing a rule search after a failed match

A Boolean decision needs one verified witness. A failed probe can also tell us which other rules could still work. The evaluator uses this information to restrict the next search, keeping all data local to one call. It preserves event order and returns one plain Boolean per event.

The starting points are the per-source witness in *Recheck a successful rule on the next event from the same source* and the lazy capability lists and byte tables in *Bounded hints and collision-safe print lookup*. This implementation uses exact source IDs, including when several producers have the same low bits. It can store one hint per successful source. The bounded alternative uses 64 slots and can lose a hint to a collision.

## Three ways to narrow the search

**Delimited fields.** A long manifest can keep a watched code at the same byte offset even as its other fields change. On records of at least 1,024 bytes, a newly discovered code is saved with its position. The next probe checks the complete field with both delimiters at that position. If the field moved, a substring search can recover it and update its position. On failure, splitting the manifest and testing membership in the watched set finds any other witness. Short records usually skip the position check. A single watched code needs only a substring search.

**Required capabilities.** If a trial machine covers some required bits, the XOR of the covered and required masks identifies exactly the missing bits. Every valid machine must contain the highest missing bit. The search builds a list for that bit on first use. This excludes the failed machine and avoids choosing a high bit common to every machine. The full subset check still decides acceptance. A demand with more bits than the largest capability count is impossible. A zero demand passes the first probe whenever a machine exists.

**Noisy marks.** The byte tables give each reference up to five positions where a particular byte value points to that reference. The evaluator verifies every candidate by counting changed pixels. Four pixel changes can affect at most four byte positions, so a match with five owned positions must have been found after probing all eight tables.

The remaining references have fewer than five positions. The bounded method scans this entire group. Here, for groups of at least 16, a second index is built on the first unresolved query. For each byte position and value, it stores a bitset of references with that byte which do **not** own the corresponding slot. An unresolved match must agree in at least four bytes. Every one of those agreements must be in an unowned slot, since an owned agreement would have led to a successful full check.

Four bitsets count agreements up to four. For each matching posting, update levels four down through two by adding the intersection of the posting and the previous level, then add the posting to level one. After each position, level j contains exactly the references with at least j agreements so far. Descending order prevents counting one position twice. Only level four needs full distance checks. Byte agreement alone never establishes acceptance.

Small groups use a scan. Jobs with fewer than five references or eight events skip table construction. After 16 consecutive failed source probes the mark evaluator skips that probe for 48 events, still saving newly discovered witnesses. It then tries the source again. All thresholds are heuristics. A change back to stable traffic during that interval can make the extra searches wasteful.

## Checked examples

Run `check.py` with a trusted original module and a trusted alternative module as its two arguments. The checks compare complete typed replies on both supplied seeds, boundary cases, mixed inputs and deliberately correlated rules. The following counts are for specific operations on constructed streams.

| Stream of 128 events | Bounded hints and byte tables | This implementation |
| --- | --- | --- |
| Two sources sharing a slot, changing 1,208-byte manifests | 128 field splits | 2 splits, 2 searches to locate the fields and 126 fixed-position checks |
| Alternating between two of 96 machines sharing bit 255 | 12,224 candidate subset tests after failed probes | 128 candidate subset tests after failed probes |
| Marks agreeing in only two byte positions | 16,256 full distance tests | 288 full distance tests |

The machine example also pays 128 initial probes on each side. The bounded search builds one list by examining 96 machines. The missing-bit search examines 96 machines for each of two lists and computes a maximum over 96 bit counts. The original capability bitset control can also handle this example efficiently.

The mark example has 128 references with four identical high bytes. Both byte-table methods leave 124 references underfilled. Each query reaches two direct candidates. The bounded search also checks a source hint and all 124 remaining references. The new search checks 32 source hints over the stream, 256 direct candidates and no survivors. It also builds the extra index, examines eight postings per unresolved query and combines packed sets. The original five-band control encounters all 128 references in its highest band on each query.

Changing the example to agree in four high bytes lets every remaining reference survive. All 15,872 residual distance checks return, alongside index construction and filtering. This is a likely loss. These counts omit costs such as allocation, dictionary access and output conversion and establish no elapsed-time advantage.

## Transfer and limits

For example, a build scheduler can try a previous worker pool for a project, then index pools by a required tool missing from that pool. The shortcut requires stable rules and a pure existential decision. It would need a separate ordering proof to select the first or cheapest match.

For m rules, capability lists can take up to 256 passes over the rules and store up to 256m references. Byte placement examines at most eight positions per reference. For r underfilled references the extra index has at most 2,048 packed sets of r bits each. Set operations cost work proportional to their integer lengths. Dense survivors can still require a linear scan. Short jobs, shifting fields, many distinct sources or a common missing capability can all favor simpler methods. Every call builds its own structures, materializes the output tuple and releases the temporary indexes.
