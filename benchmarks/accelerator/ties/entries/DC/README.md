# A moving primary cutoff

For a prefix of at most 64 rows and at most a quarter of the input, the first requested rows form groups ordered by primary key. Each group preserves arrival order.

A larger key cannot qualify because the cutoff can only fall. A tie joins the last group. Each smaller key takes one place away from that group. Only when it loses its last place can the entire group be discarded.

Stable secondary sorting orders the full groups. Stable selection fills the remaining places from all boundary ties. Larger requests use stable sorts in secondary then primary order.

Descending inputs repeatedly shift the group lists. A single shared primary key can retain every row and require every secondary key.
