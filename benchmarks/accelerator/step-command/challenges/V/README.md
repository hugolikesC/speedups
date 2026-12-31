# When adding valid counters crosses the signed limit

Write L for 2⁶³. The signed range runs from −L through L − 1. Each expected tuple comes from a counting identity.

* **creditlimit** starts one below 65,536. Adding 65,536 another 2⁴⁷ − 1 times reaches L − 1.
* **debitlimit** flips the fee sign twice per pair. Each pair deducts 32,768. The opening debit and final unpaired fee together deduct another 32,768, reaching −L.
* **lanetotals** accumulates 3,000, 3,200 and 3,100 units per tick. Each lane fits. Their combined balance reaches 31 + 9,300 × 10¹⁵.
* **latecorrection** reads the balance after 333,333,333,333,333 posting cycles. Each adds 18,000 and 17,000 with a −14,000 adjustment. The first two balances sum past L before the adjustment brings the result back into range.
* **cascadedtotals** accumulates prior values with successive multipliers 2, 1 and −4. Summing a binomial coefficient over earlier ticks raises its lower index by one. Four such sums give the quartic term.
* **matchedflows** has equal receipts and outgoings. The balance stays at seven despite opposing quadratic coefficients in the accumulated total.
* **lotpipeline** fills two fixed conversion paths. Subtracting −2⁶² from 2⁶² gives L on tick four.
* **sixteenbins** scales sixteen lots to 2⁵⁹ each. Signed sums and a one-unit adjustment produce both limits and their immediate outside neighbors. The fifth step resets all lots.

The checker composes complete periods with integer matrices, then applies any remaining steps. It compares short prefixes with literal updates and checks the 4,096-bit budget throughout matrix arithmetic.
