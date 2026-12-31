# Trail survey totals by weather

This solver assumes CJ’s five tables, fixed join columns and weather label. It groups marker counts and weight sums by spur. Each turn carries its spur count and multiplies its score by the turn weight. Repeating that step for routes gives one pair per counter. Duplicate rows contribute separately.

The observation scan combines adjacent readings only while both the period and weather label agree. All readings in that run share the same report alternatives. Distributivity lets the solver multiply the accumulated count and score by the respective report totals once. Separate runs for a label add together before sorting by signed label.

A missing match contributes no combinations. Zero scores retain their counts. Shuffled observations can force a report lookup per row. The dictionaries use space proportional to distinct intermediate keys, including keys that no observation needs.
