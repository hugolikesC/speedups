# Closing stock under alternating deliveries

Each carton holds twelve units. Write A and B for the first two carton counts. The average delivery is 6(A + B) units per day. After any even number of days this average accounts for every delivery. After an odd number add the correction 6(A − B) once and swap the two counts for tomorrow.

Let N be average delivery minus initial demand, and G the daily increase in demand. Closing stock on day i equals initial stock plus iN minus G times the number of pairs among i days, plus the odd-day correction when applicable. Add the same accumulated growth to baseline demand when updating total requests.

For unit-days, sum these closing balances. The linear term contributes N times t(t + 1)/2 over t days. The pair counts sum to (t − 1)t(t + 1)/6. Exactly half the days rounded up receive the correction.

The formula uses a fixed number of integer operations. Operand sizes grow logarithmically with duration. It assumes backorders carry forward without clipping and the delivery pattern repeats unchanged.

Run `python3 -IBS -bb check.py path/to/workload.py`.
