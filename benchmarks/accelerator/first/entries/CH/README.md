# One post call per distinct score needed by the job

The input is a complete job. Consecutive frames share a set of source keys
until an effective field replacement. The evaluator finishes scoring that
group before advancing its private fields. Within a group, each required key
receives one score. An edit to even an unread field starts another group.
The plain case has just one group.

Post depends solely on the score, so identical integers can share a result
even across field changes. The job collects distinct required scores once.
If they are all different it maps post directly. Otherwise a dictionary
shares the answers. For full replies, repeated source positions are restored
after both stages. For rankings, the evaluator restores score positions
earlier so each frame can be checked for ties.

## Which calls are necessary

For a ranked frame of identical items the earliest k indices win without
either callback. Identical scores from different items also prove a tie
without post. For example, with absolute value as score, the ranked frames
(-4, 4, -4) and (1, -1, 2, 2) require post only on 1 and 2. No value of
post at 4 can change the first reply.

For any score in a frame with two or more distinct scores, an unknown post
result could be strictly above or below every other result. This can change
even the first winning index. Thus for unrestricted pure callbacks each
such distinct score needs a post evaluation somewhere in the job. Full
replies require every distinct observed score. The implementation meets
these call counts without training.

## Ties across frames

When the post table fits within the largest active frame by entry count,
the evaluator collects every score tied for the job's best result. A simple
frequency estimate decides whether to try scanning for those leaders. Only
finding k actual matches authorizes stopping. Their first k positions must
win in order. Otherwise a first maximum, stable heap selection or stable
full sort ranks the frame. A run of equal score rows can share its answer.

## Costs and limits

For N positions, grouping and reconstruction use expected linear work and
O(N) temporary space in addition to fields and replies. Edits cost a scan
of the replacements. These bounds assume ordinary hashing and fixed-cost
integers and exclude callback work. A fallback on n positions takes linear
work for one winner, O(n log k) for a small heap or O(n log n) for sorting.

The complete job must fit in memory. Cheap callbacks on unique inputs can
make both grouping passes wasteful. Unrelated edits can force rescoring.
If the best scores occur mostly in one frame, other frames can pay for an
unsuccessful leader scan before ranking. Hash collisions and very large
integers can also increase the cost of grouping.
