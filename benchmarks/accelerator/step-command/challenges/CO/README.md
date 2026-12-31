# Counter updates that need the old row

Every first tick gives a different answer if a reader overwrites fields from left to right. The first three controls stop at that tick.

* **crossing** swaps two counts with offsets of 4 and −5, giving (−5, 12).
* **reset** replaces the first count with 7. The second still uses the original −1,000,000 and the third uses both old counts, giving (7, −1000000000009, −1899877).
* **shared** adds the old sum plus five to each of the first two fields and removes twice that amount from the third. The sum stays fixed, so the first change of (14, 14, −28) repeats.

## Long controls

* **ceiling** adds 18,448 every two ticks. Starting at the remainder of the signed maximum modulo 18,448 less 9,223 makes the last unpaired increment land exactly on the maximum.
* **floor** subtracts 18,700 from the first count per pair and restores the second. The final swap deducts 12,000 from the first count and places the signed minimum in the second field.
* **successive** increases the first count by two and accumulates old counts down a chain. Summing each binomial coefficient over earlier ticks raises its order by one, producing a cubic total.
* **phase** adds three and one to the first two fields per pair and subtracts twice the old second field from the third. After q pairs and one final tick, the third field is 6 − 14q − q².
* **carousel** rotates sixteen counters left. A deposit reaching slot i after t ticks came from phase (i + t − 1) modulo 16. The first thirteen phases occur once more than the others.

The checker composes exact homogeneous matrices and checks products and partial sums against the 4,096-bit limit. Literal walks cover short prefixes only.
