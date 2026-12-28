# Reusing periods and unchanged final scores

The stream handles full maps and stable top k positions with either plain or field-dependent callbacks. Each instance owns its fields and caches. Answers are immutable tuples.

## How a frame is processed

For a new sequence of at least 16 keys, try up to four reappearances of the first key at distances up to 64 and at most half the length. Cheap comparisons can reject a candidate. Accept distance p only if every position from p onward equals the position p steps earlier. Tuple slices verify this exactly, with a count for p equal to one. This proves repetition by induction, including any partial final block. On failure use the whole frame.

Resolve each distinct key in that block once. Remember its final value and, for watched keys admitted to the cache, every distinct field read. On a real field change visit the reverse index to invalidate affected keys. Unchanged reads imply the same decisions and hence the same subsequent reads. Apply all replacements before reevaluation. Install fresh dependencies even if the final value stays equal. A separate least recently used cache maps raw scores to final values.

When the ordered input repeats, refresh just the invalidated active keys. A branch may switch from reading one field to reading another while both scores stay below a hidden threshold. If every final value stays equal, reuse the entire reply. For ranking, a changed value strictly below the previous kth score both before and after the edit cannot affect a winner. This shortcut requires every changed value to pass that test. A tie at the boundary triggers rebuilding. For different inputs, equal frame lengths and identical final value blocks also prove equal replies.

A full map expands the block with tuple repetition and a clipped tail. For ranking, a single winner or enough tied maxima can settle a small request directly. A full score vector of at least 32 entries can itself reveal a period even with unique keys. Otherwise rank the available block by stable descending sort. For each equal-score group, emit offsets in ascending order within each cycle, clipping the last cycle. This preserves global position order across ties. Stop at k positions.

## Costs and limits

With n positions and a block of p positions, period discovery takes O(n) comparisons at worst. Resolving the block takes O(p) expected dictionary operations plus callback costs. A repeated input can still require O(n) equality work. Charge separately for changed fields, their reverse lists, all dependency edges removed or installed, and cache evictions. A fresh map takes O(n) output work. After probing, sorting a block of b scores and expanding winners takes O(b log b + k). Near periods can waste linear scans and slices. Cheap callbacks, broad invalidation and irregular keys can make caching unprofitable. Integer and string costs depend on their sizes.

For capacity C and F fields, retained storage is O(F + C + C F) references including both dependency directions. Keep at most C source entries and C raw-score entries between frames. Protect the first C distinct active keys during eviction, which can miss a frequently used suffix. Retain ordered data only for frames fitting C. Temporary slices, invalidations and work tables take O(n + C) extra space plus new dependency records for up to C keys. With zero capacity only field values carry over between frames.

A production runtime can separate dependency updates from reply invalidation. Compare final values after refreshing the read trace, and propagate only changes that can affect the requested output. This works without knowing the postprocessing threshold or assuming monotonicity.
