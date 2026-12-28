# Shootout league qualification standings

Clubs play every other club in a group of sixteen once. Each side gets seven
attempts per match. A win earns two points and a draw earns one per side.
The qualification board orders clubs by points, then by goal difference,
then by smaller club number. Each conversion produces one integer key for
a descending sort. The batch preserves input order, including repeats.

The synthetic feed assigns each fixture a deterministic pattern of fourteen
attempts from the seed and fixture number. Both clubs receive the same
match result from opposite sides. Even a partial group request uses its
complete season. Club numbers run from 0 to 8191 and occupy the low 13
bits, which guarantees distinct records within one generated batch.

## Record and sort key

From high to low, a 37-bit record contains wins in four bits, goals scored
in eight, losses in four, goals conceded in eight and the club number in
thirteen. The single-record calculation recovers the draws from fifteen
games and scores the season. It packs points, goal difference plus 128
and the inverted club number into a 26-bit key.

For example, six wins and four losses leave five draws. With 42 goals
scored and 30 conceded, club 9 has 17 points, a goal difference of 12 and
a sort key of 36806646.

## Computing several fields together

Points equal 15 plus wins minus losses. Moving the high twelve bits down
by one twelve-bit field aligns wins with losses and goals scored with
goals conceded. Add the fixed contribution from fifteen games, the goal
offset and the maximum club number. Subtract the low 25 input bits once
to account for losses, goals conceded and club number together.

The low result lies between 0 and 8191. Either side can score at most
105 goals over the season, so the offset difference lies between 23 and
233. Neither subtraction borrows from the next field. The fixed season
length, scoring rule and goal bound are essential to this calculation.

Large batches check for an exact constant input and sample up to 512
leading records for repeats. A sample with at least one quarter duplicate
positions triggers a fresh dictionary of distinct records followed by
ordered lookup. Other batches use the arithmetic directly. A repetitive
prefix can waste memory on a mostly distinct batch. A distinct prefix can
also hide later repeats. Both routes compute the same key for every record.
