# Closing queues in a five-day repair workshop

Monday opens with the previous Friday’s curing batch. Each shift releases yesterday’s bonded doors before replacing that batch. The two queues therefore see identical daily changes every week. The solver reads at most five shifts, saving the prefix matching the requested final weekday.

Let w count complete weeks and r count remaining days. If a queue grows by g doors weekly, its corresponding daily balances in week k exceed those in the first week by k times g, starting with week zero. Add the first week's total w times and the saved prefix once. The additional door-days equal g times the sum of 5w(w−1)/2 and rw.

For this generator, first-week closing queues never exceed 21 doors and weekly growth ranges from zero to three. Linear totals fit signed 64 bits. Through a billion weeks the quadratic correction also fits. Longer runs use big integers for that correction.

The operation count is fixed. Integer widths grow logarithmically. Different curing delays or staffing patterns require a fresh derivation.
