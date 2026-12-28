# Bench loans and sign orders for a public garden

The exhibit office receives a complete ASCII manifest after each revision. Each row has a four-digit asset number, a space, a two-byte tag and a newline. In `0017 At`, asset 17 is a tray booked for exhibit A. The other kinds are `b` for a bench and `s` for an existing sign. The owner is A through P or `-` for an unassigned item. Each asset appears once. Reports depend on the assignments, so reordering rows has no effect.

Exhibits share space in adjacent pairs AB, CD and so on. Each bench holds up to six trays from a single exhibit. An exhibit fills its own benches first and may borrow only whole benches its partner leaves empty. Each occupied bench needs one sign for the exhibit using it. Orders cover the shortfall against existing signs. Each snapshot is a plan, so an order does not add signs to later snapshots.

One reply per snapshot lists all sixteen exhibits alphabetically. Each entry gives **own benches used, benches borrowed, trays still waiting, signs to print**. With seven trays, one bench and one sign, A can borrow B's only bench and order one sign while B is idle. Once B needs its bench, A has one tray waiting and no sign order.

## How the operations fit together

The direct path splits complete rows into serials and tags, counts the tags and solves the pairs from scratch. The document scanner counts complete tags in arbitrary fragments and keeps the first and last byte. Tag initials and endings are disjoint. At a join the only possible missing tag consists of the left final byte and right first byte. Empty fragments contribute nothing. This lets the reducer keep counts for unchanged regions.

The first count vector initializes the queries. Each later vector supplies only changed counts as absolute replacements. A shortage triggers a question about the partner's spare benches. An occupied bench triggers a read of sign stock. A partner's tray edit can therefore change the print order next door. Each frame requests the entire plan.

Local revisions retag nearby assets. Turnover replaces assignments throughout the manifest. Finding reusable regions, merging 48 counts and tracking dependencies can dominate a fresh split and a short calculation, especially with widespread edits.
