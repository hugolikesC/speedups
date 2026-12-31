# Projecting ribbon use and printhead firings

One tick prints the waiting batch and registers the next one. The initial queue equals registered counts minus printed counts. After the first print, the completed counts equal the starting registrations. Every later print uses the preceding scan and the current design.

Divide the remaining ticks into complete schedules and a prefix. Each scan contributes once per complete schedule and once more if it falls in the prefix. Charge its labels at the following step’s dot rates, wrapping from the last step to the first. The next scan remains queued. Zero ticks preserve all seven counters.

One pass over at most eight steps uses fixed storage. Each item, carton and proof consumes one ribbon pitch. With at most 751 labels and 24 extra millimetres per tick, counts and extra travel fit in signed 64 bits through 10¹⁵ ticks. Each meter increases by at most 14,832,000 per tick. If this bound times the tick count plus the initial allowance could overflow, meter products use arbitrary precision. Larger batches require new bounds.
