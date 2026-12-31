# Weekly plant-watering calendar

A facilities desk counts scheduled plant-watering visits as it closes calendar days. Each of four to eighteen sites has a repeating appointment pattern. The first seven fields count bookings due today through six days ahead. The last field counts visits scheduled on days already closed. The calendar can open on any weekday after up to 52 whole weeks.

Each tick adds today's bookings to the total and moves them to the same weekday next week. Every seven ticks restore the original queue. Over t days each initial booking count contributes at most ceil(t / 7) times to the total. The transformation has zero offsets and all its coefficients fit in 48 bits through 10^15 days. Daily counts stay below 19.

The check compares the literal loop with whole weeks and a partial week. The schedule assumes fixed bookings and counts planned visits regardless of attendance. Holidays and cancellations would require calendar edits.
