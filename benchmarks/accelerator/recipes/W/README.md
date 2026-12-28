# Booking the next scene change rehearsals

A theatre has a rehearsal studio and a stage with the actual set. For each
scene change the plan specifies a target number of rehearsal minutes and a
minimum that must take place on stage. Stage minutes also count toward the
overall target. The scheduler wants up to four unfinished changes needing the
most additional quarter hours, breaking ties in show order.

The payload pairs the plan with successive pairs of complete booking diaries,
stage first. The plan contains 4 to 16 unique codes A through P in running
order. Each entry gives a code, a nonnegative integer target and an integer
stage minimum between zero and the target. Each diary is a byte string with
one byte per bookable minute. An uppercase letter means a confirmed booking,
its lowercase form a tentative hold and a dot an open minute. The planning
rule credits two tentative minutes as one, rounding down separately for each
change in each venue. It measures cumulative time and does not place bookings
or check crew availability.

Each venue has its own document pipeline. Counting each letter separately
makes summaries additive at every byte boundary. Only after merging does the
pipeline convert holds to credit. Splitting two tentative minutes across
blocks and rounding each block would lose a minute. Each scene code then
becomes a watched field containing its stage and studio credits. The job reads
only its own field and returns the two remaining minute deficits.

The larger deficit determines how many additional 15-minute blocks to request,
rounded up. For example, deficits of 31 minutes overall and 16 on stage need
three blocks, at least two on stage. The ranking returns positions. The final
report expands those positions to tuples of code, total blocks and minimum
stage blocks, dropping completed changes. The direct version recounts both
diaries and stably sorts all open requests.

Local edits replace one short interval in one diary. Unchanged regions can
retain counts, and moving a booking without changing credit leaves that
change's ranking input intact. Turnover presents new proposals for both
venues. Matching blocks, merging summaries and tracking fields can then cost
more than fresh byte counts and a small sort.

The checks compare both implementations with a calculation that allocates
mandatory stage blocks first. They also cover split holds, ties at fourth
place, empty diaries and a fully covered plan.
