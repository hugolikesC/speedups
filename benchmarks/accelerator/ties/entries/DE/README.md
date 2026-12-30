# Refine only tied primary keys

Compute primary keys once and stably sort the input positions. A glance at the next key identifies a row that can go straight into the result. For a tie, gather every row with that primary key, including those beyond the requested cutoff. Any of them could win the last place.

A stable secondary sort preserves input order on complete ties. If only one place remains, the first minimum gives the same winner. Later groups need no secondary keys.

Even a tiny positive limit usually requires sorting all positions and storing all primary keys. Many short ties can make the extra scanning and small sorts costly, especially when secondary keys are cheap.
