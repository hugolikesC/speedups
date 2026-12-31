# Counting printed labels from the last cutoff

Each press run clears the small or wide queue before orders enter both queues. Each layout has fixed lane count, pitch and gap. Alignment strips add to both paper feed and waste.

Write the horizon as q whole sheets plus a prefix. For positive q, the final sheet of runs starts with the remaining suffix and ends with the prefix. Both layouts occur. Scan this rotation once, recording arrivals before each queue's last cutoff. Subtract that mark from total sheet arrivals to find the pending repeats, including orders placed during the cutoff run.

Printed repeats equal opening stock plus q sheets of arrivals plus prefix arrivals minus pending stock. The prefix total equals the sheet total less the suffix. For a shorter job scan just the prefix. A queue without a cutoff retains its opening stock and all arrivals.

Multiply printed repeats by each layout's rates and add the accumulated strips. The calculation reads at most one sheet and uses a fixed number of integer products. Temporary tuple slices hold at most one sheet of references.
