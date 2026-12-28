# Reuse until the first observed field changes

The input to `run` is one complete job. The implementation can see the replacement schedule before it calls either function. It uses that information to keep at most one pending removal per cached item. All setup and storage belong to that call.

## Choosing the work

A single frame shorter than 24 items goes straight to evaluation. Otherwise the planner samples up to 96 keys from each of the first two frames and the last frame, using each frame at most once. It tries reuse if at least a fifth of the sample repeats. For a longer job it also considers sparse repetition. Under roughly uniform sampling, a sample of m keys from D possible keys has about m squared divided by 2D repeats when collisions are rare. With at least four repeats, the planner uses this rough estimate to ask whether the whole job covers about D positions or more. No callback runs for this decision.

- With little evidence of reuse, the loop evaluates positions directly.
- With repeated keys and constant fields after the first replacements, one dictionary collects distinct keys across the job in encounter order. It fills the values in place using the two stages. Gathering by the original keys restores order and duplicates.
- With repeated keys and replacements averaging at most a third of the fields per later frame, the loop schedules removals as described below.
- With denser writes, the loop builds a fresh table per frame only if at least half the first sample of keys repeats within that frame. Otherwise it uses direct evaluation.

## Why one removal is enough

A pass over the replacement pairs gives every version of a field its value and the first frame when that value changes. Writing the same value keeps the version. The current frame installs all new versions before any scoring.

On a cache miss the reader records the earliest end among the versions actually read. For example, a selector might change in frame 3 and the shelf it currently selects might change in frame 9. The answer expires in frame 3 only. Its next evaluation may select a different shelf with an entirely different deadline.

Until that first change, the first read must give the same value. Determinism then forces the same next read and reply, through the end of the computation. This covers repeated reads, conditional reads and calculations that read nothing. A separate dictionary shares the post result for equal raw scores across the scheduled job because post has no field inputs.

An unchanged request can reuse its preceding tuple if nothing relevant expired. Equal final value sequences also have equal rankings. The first maximum wins a single slot. A stable descending sort of positions keeps earlier positions first for all other ties.

## Costs and counterexamples

For ordinary hash distributions the lookup work is linear in the number of positions, in addition to callback work. The schedule takes linear work and space in fields, frames and replacement pairs. Each observed read adds one deadline comparison. Each cached evaluation schedules at most one removal. Storage also includes the distinct cached keys and, on the scheduled path, distinct raw scores. Both can grow with job length. Gathering needs up to one frame of temporary values beyond the answers. Ranking n positions costs O(n log n) work and O(n) space for multiple winners. Integer size and hash collisions can increase costs.

An unrepresentative prefix can trigger a table for a mostly unique stream or miss repetition later. Even one field change per frame can invalidate every item if all scores read that field. Cheap callbacks can cost less than tracking their reuse. This approach requires the complete job for planning and discards all state on return.

The standalone check compares every frame with fresh per-position evaluation and a full sort. It covers empty and singleton cases, large signed integers, stable ties, writes on empty frames, changing branches and seeded input sequences.
