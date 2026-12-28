# Stable top-k with a small reserve

The processor evaluates each needed source key once per frame at most. It
stores the final integer for a retained key and separately memoizes the
postprocessor by raw score. For watched inputs it records the set of fields
each key read and the reverse mapping from fields to keys. It applies the
whole batch of replacements before reevaluating any key. If every prior read
is unchanged, deterministic execution follows the same branches. Changes to
unread fields therefore cannot invalidate that result.

For an unchanged row sequence, reevaluate affected visible keys and evict
affected hidden ones. **Update dependencies even if the final value stays
equal.** For example, switching from a field worth 19 to another worth 18
leaves a threshold at 20 unchanged. Raising the second field to 20 must
still trigger an update. A production runtime can send only changed final
values to the ranking stage while committing every changed read set. It
needs no knowledge of the threshold. A batch with no visible differences
can return the previous immutable tuple, including for a full map.

## Certifying a partial update

Fresh ranking orders positions by decreasing final score, preserving input
order on ties. For a retained watched frame of length n with fields and
n ≥ 2k + 8, keep an exact sorted prefix of width w, where w is k plus
half of k rounded down and clamped to 4 through 32 extra slots. The prefix
can shrink between fresh selections. Its last pair of negative score and
position is the cutoff. Smaller pairs rank higher.

1. Ignore edits whose old and new scores are both below the cutoff score.
   Build ordered occurrence lists only when an edit could reach the prefix.
2. Remove the old entries for changed keys. Admit their new positions up
   through the old cutoff, including the position tie break. The first w
   occurrences of any one key dominate all its subsequent occurrences.
3. Keep up to w of the best remaining pairs. Every unchanged outsider was
   strictly worse than the old cutoff. Every omitted changed position is
   either worse than that cutoff or already behind w admitted positions.
   Thus if at least k pairs survive, their first k are exact and the kept
   prefix is itself exact. Otherwise select afresh.

For example, with k equal to 4, eight retained positions can absorb four
successive demotions below the cutoff with no promotions. A fifth requires
fresh selection. Dense edits also trigger fresh selection, based on the
number of potentially relevant keys and admitted positions. A changed
layout always gets a fresh map or selection.

## Costs and limits

Comparing distinct but equal input tuples can take O(n). Invalidation visits
the changes and their reverse edges. Reevaluation pays for callbacks, read
tracking and any rewiring. Equal read sets keep their existing edges. A new
layout takes an expected linear grouping pass, plus possible cache eviction.
Mapping takes O(n). Fresh ranking uses a stable sort or, for a narrow prefix,
heap selection, with worst-case costs O(n log n) and O(n log(w + 1))
respectively. A single winner without a reserve uses a linear maximum scan.

After O(n) occurrence indexing, repair filters the visible edits, then uses
binary search and O(w) list movement for one position. For multiple groups
it can binary search tied occurrence lists and sort at most 3w pairs.
Building a new answer costs O(k). Cheap callbacks, frequent layout changes,
broad dependencies or bursts of demotions can make the bookkeeping wasteful.

With capacity C and F fields the live state holds O(F + C) entries plus
read edges, at most CF. Both memo tables are individually capped at C
between frames. Overflow keeps the first C distinct source keys and compacts
the raw-score table to half capacity rounded up. Only a layout fitting C is
retained. Zero capacity preserves only the field values across frames.
Temporary storage can include O(n) frame data and a second cache of up to C
keys with their read edges. These bounds count entries, ignoring integer
width and hash table allocation slack.

The standalone checks compare full replies and retained prefixes with fresh
evaluation and full position sorting. They cover invisible branch changes,
ties, reserve exhaustion, dense updates, duplicate rows, empty maps, large
signed integers, eviction and retained answers.
