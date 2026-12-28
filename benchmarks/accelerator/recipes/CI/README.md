# Local league fixture spotlight

A league results board has room for six fixtures. Each refresh must show the complete current records, even when the leading positions stay the same. A venue switch matters before kickoff. Once play starts, a close game takes priority.

## Rules

Each fixture is an immutable tuple containing its permanent position, home and away club numbers, published period and venue, current period and venue, phase, home goals and away goals. Periods increase through the season. Periods and goal counts are integers from 0 through 99. The opening schedule is in position order. Each batch contains at most one complete replacement per position, in any order.

The board shows fixtures in the following order.

1. Live games favor a smaller absolute goal difference, then an earlier kickoff.
2. Scheduled games with a changed period or venue favor an earlier kickoff.
3. Other scheduled games also favor an earlier kickoff.
4. Final results favor a later kickoff, then a smaller goal difference.

Smaller permanent positions break remaining ties. The board applies the whole batch before displaying a frame. An empty batch displays the current selection.

## How the operations fit together

The map key is the phase, current period and one additional fact. For scheduled games that fact is whether the booking changed. For live and final games it is the goal difference in absolute terms. The priority calculation uses only those facts. It assigns the four classes separate bands of 10,000 points, with base 100 separating the two ordering fields inside each class.

The initial mapped scores seed the ranking index. Each subsequent map result supplies an absolute score for the matching fixture position. Only changed priorities go to the index. All records still update in the display table. Two tied games can share a calculation and occupy separate board positions. A score changing from 2–2 to 3–3 leaves the priority unchanged but updates the visible goals.

The ordinary Python version keeps scores and uses a stable sort. It can keep the old order when every changed priority stayed strictly below the previous cutoff on both sides of the update. It gathers fresh records on every refresh.

## Feeds and limits

Both feeds start with 32 clubs playing a single round robin over 31 rounds. Each round has two kickoff periods at eight venues. Local coverage follows six periods with a venue exchange, kickoff, two score reports and final results. The turnover feed imports 18 weekly result sheets. Each also republishes six upcoming rounds with eight flexible bookings per round reassigned among their published slots.

Repeated periods and margins allow reuse, but forming the key already does part of the scoring work. The remaining arithmetic is cheap. Broad schedule changes can also require substantial index maintenance. The checker compares both paths with an independent ordering of the complete records, including ties, changed bookings and unchanged margins.
