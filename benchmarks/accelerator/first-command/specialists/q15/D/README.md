# One pass over the washer roster

Split a positive service time into whole rosters followed by a nonempty prefix. Scan at most one roster. Count waiting mugs before adding returns and apply each water charge once. Save the prefix costs and the number of mugs off each shelf at its last interval.

The initial tall queue is empty. Every roster washes both sizes, starting with regular mugs and ending with tall ones. Later rosters therefore begin with identical queues. Let d be the signed change in regular mugs waiting from the first start to the next. The first wash clears that difference. Each extra roster costs the first roster’s totals plus 15d mug-minutes and d regular rinses.

Only a prefix ending at the first wash needs d added to its drying count. Conserved stock determines clean counts. The shortcut uses constant extra storage and relies on this basket order and immediate returns.
