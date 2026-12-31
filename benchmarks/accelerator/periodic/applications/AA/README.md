# Rotating full archive snapshots

One tick is a day, starting Monday morning. The seven fields track active feeds, pending records, three snapshot sizes from newest to oldest, retained records across those copies and cumulative records written since monitoring began.

Each active feed sends a weekday-specific number of records. A separate daily import adds a fixed batch. On Monday, Wednesday and Friday evenings, the archive copies the newest snapshot plus all pending arrivals, rotates the generations and drops the oldest copy. Retained volume increases by the new size less the expired size. Writes increase by the entire new size. New feeds join after Sunday’s intake.

Feed count grows linearly. Each snapshot adds at most three days of arrivals to its predecessor, so snapshot sizes and retained volume grow at most quadratically. Cumulative writes grow at most cubically. The model assumes fixed weekly rates, permanent records, full copies and no deduplication, compression or storage limit.
