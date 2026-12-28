# Delayed eviction for recurring scans and lazy field indexes

Each stream keeps two independent dictionaries of capacity C. One maps source keys to final answers. The other maps intermediate integers to post results. A source hit bypasses both callbacks. A miss uses a free slot or a temporary overflow dictionary that deduplicates the rest of this frame. At C = 0 both dictionaries are temporary.

## When to retire an entry

Each full dictionary counts distinct overflow keys within each frame. After C accumulated rejections it snapshots its resident keys in a set. Requests in subsequent frames remove keys from that set. Only under renewed overflow, after at least two nonempty frames and 2C requests, can the remaining unseen entries be retired. Vacancies are filled on later requests. An empty snapshot ends observation immediately. The post dictionary counts only requests that reach it.

For a plain cycle of C + 1 keys with C positive, the first C residents all recur within 2C requests, regardless of frame boundaries. Each subsequent traversal needs at most one source computation. Two alternating nonempty frames also revisit all their resident keys within the two-frame window, even if one frame is huge. The check exercises both cases and a switch to a disjoint working set.

An O(C) snapshot requires at least C overflow computations since the previous snapshot. Hits outside observation need no recency updates. This favors scan stability. A rare recurring resident can keep a new hot key out indefinitely. A disjoint phase can incur several frames of misses before vacancies open. With cheap callbacks, little repetition or many one-off keys, dictionary and observation costs can outweigh the avoided work.

## When to build a dependency index

Watched resident computations record distinct fields read. An actual change to an unindexed field triggers a scan of those traces. Removing all readers of the changed fields leaves their reverse lists provably empty. **A runtime can start indexing just those fields at this point without backfilling surviving records.** Subsequent admissions populate the lists. After three such scans the stream indexes all surviving dependencies once, limiting scan costs when edits rotate through many fields. Eviction also unlinks readers.

All changes precede evaluation. A surviving computation sees the same values along its old read sequence, so determinism preserves its branches and result. Recomputation records any new branch. One ordered answer can be reused for equal items if every key was resident and the frame fit. Any source removal clears it. Ranking uses stable selection or sorting of positions by final value, preserving duplicates and earlier ties.

## Costs

With ordinary hashing and unit-cost integer operations, a frame of n items takes expected O(n) map work plus callbacks, traced reads and maintenance. Ranking costs O(n) for one position, O(n log k) for small k above one, or O(n log n) for larger k. Edits cost work proportional to replacements, reader lists visited and traces removed. A trace scan or promotion can cost O(C + D) for D resident key-field pairs. Sweeps add linear observation work and unlinking.

For F fields, retained logical space is O(F + C + D), with D at most CF. Partly emptied Python sets can retain allocation up to O(C) per field. Frame scratch space is O(n + F + C) beyond dependency storage. Large integers add their own arithmetic, hashing and storage costs.
