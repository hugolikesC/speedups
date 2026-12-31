# Clothes dryer progress log

A laundry dashboard follows repeated loads of the same type. A tick records one interval of warmup, bulk drying, continued drying, finishing or cooldown. Intervals have different durations. The synthetic profile specifies whole minutes, grams of condensate per minute and watt-hours per minute.

The first three counters track elapsed minutes, water collected and energy used for the open load. The fourth counts finished loads. The remaining counters hold the same three measurements across finished loads. At cooldown the logger includes the final readings before transferring the load to the archive and clearing the live counters.

A shift can start partway through a load. The schedule rotates to the next interval. Every full period contains one closure, so it restores the same live readings and adds one load to the archive. Totals grow linearly. This log assumes identical loads and excludes pauses, sensor noise and automatic changes in drying time.
