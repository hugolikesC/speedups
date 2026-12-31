# Shift a counter before or after posting

The first two schedules start at 7 with a balance of −4. Adding 3 before
posting charges 10 and 13. Posting first charges 7 and 10. Reversing just
the first two operations changes the state in every example.

The two boundary schedules post twice the current counter minus two.
After k pairs their balances are 2(k + 1)² − 1 and −2(k + 1)².
Taking k + 1 equal to 2³¹ reaches both signed 64-bit endpoints exactly.

Four longer controls check distinct effects.

* In lagged, posting i adds i to a running sum. The last field collects
  the previous triangular numbers, giving cubic growth.
* In settlement, the ledger receives the initial pending amount once and
  then the sum of charges 3(5 − 4i). A final shift remains unposted.
* In carousel, every sixteen deliveries reach all bins once. A final
  rotation leaves the newest delivery in bin fifteen.
* In reconciled, four shift and refund blocks add 60, −72, −28 and 40.
  A complete period cancels. The missing final refund leaves 52 extra.

Run `python3 -IBS -bb check.py` for exact matrix and literal checks.
