# Reusing prepared keys in runs

A raw sample decides whether to collapse duplicate inputs before
preparation. Each block of up to 4,096 remaining rows prepares up to
four short sections. Their values are kept for the answer.

Mostly new samples favor direct mapping. When adjacent keys often match,
`groupby` calls `prepare` while finding runs in the unsampled rows.
One lookup per run supplies an immutable answer repeated by reference,
which can avoid rebuilding large results. Scattered repeats use a
dictionary and `itemgetter` to restore positions in bulk. All tables
are local to the call and use at most linear space.

Sampling costs extra on unique data and can miss substantial repetition.
In the negative test all raw inputs differ. Each 1,024-row section
starts with 32 distinct prepared keys. The remaining 992 positions
in every section share one key. The samples miss it completely,
so `finish` runs 3,968 times for that key alone.
