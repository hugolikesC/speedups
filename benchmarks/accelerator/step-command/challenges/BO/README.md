# Simultaneous swaps with offsets

Every row reads the old counters. Applying (x, y) → (y + p, x + q) twice adds p + q to both counters. The cases use that identity, direct arithmetic and finite sums.

- **handoff** exchanges 71 and −29 and adds 6 and −4 respectively. Updating in place would give −27 for the second answer instead of 67.
- **relabel** applies a credit to two balances and then clears it. One cycle leaves (44, 13, 0). The next swap gives (16, 43, 31), so applying the credit gives (47, 12, 5). Each cycle starting with zero credit exchanges the balances with offsets −1 and 5.
- **upperlimit** adds 18,447 per pair of swaps. Dividing the signed maximum minus 12,001 by 18,447 sets the pair count and starting balance. The final swap lands on the maximum and its predecessor.
- **reversal** shifts the balances by −27,671 and 27,671 per cycle. Two extra steps exchange them with net offsets 550,000 and −450,000. Both briefly exceed signed 64-bit range before finishing at 2⁶³ − 9 and −2⁶³ + 5.
- **meter** charges the old first reading. Two charges sum to the two initial readings plus five, increasing by 24 per pair. One final charge remains.
- **shipments** adds 11 and 5 to lane counts a and b per pair. The shipment count c increases by a + b + 17 and the load by 2c + a, both using pre-pair values. Summing these differences gives quadratic and cubic totals.
- **trays** uses all 16 fields and 16 stations. Each adjacent station pair adds the lane number to the left balance and subtracts it from the right. Station 15 performs the last unpaired swap.
- **packing** combines four base-million digits, reverses those operations and exchanges the end digits with opposite corrections. Two periods restore the inputs. An odd period count and three steps leave the exchanged digits packed.

The checker independently powers complete periods with an extra constant coordinate and applies the remaining prefix. It checks short runs against literal steps. Products of maximum absolute row sums bound every intermediate dot product, including terms that cancel. All examples have bounded or polynomial growth.
