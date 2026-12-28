# Preparing a library print run

A central print room prepares separate packets for service desks. Each
snapshot contains one complete byte ledger per desk, in the same desk
order throughout the run. A request such as `Q00027 | OPEN HOLD x6`
orders six hold slips. The ledger uses LF-terminated lines, uppercase
status and job codes, and positive quantities of one to three decimal
digits without leading zeros. Only the status word OPEN qualifies.
The supported jobs are SHELF, HOLD and ROOM.

Each desk pools its own orders before rounding. An adhesive sheet holds
24 shelf labels. A plain sheet holds four hold slips. Each room booking
also needs two full plain sheets, one sign for the door and one for the
directory. A desk pouch holds 20 sheets of either stock. The courier
can combine up to eight pouches from different desks in a tote.

A frame reply pairs the desk triples in input order with one central
triple. Each desk reports adhesive sheets, plain sheets and pouches.
The central triple reports total adhesive sheets, total plain sheets
and totes. Empty ledgers contribute zero. For example, 25 shelf labels,
five hold slips and eight room bookings fill one pouch with two adhesive
and eighteen plain sheets. One more booking requires a second pouch.

## Two ways to process the ledgers

The ordinary Python path uses a compiled byte expression and fresh
findall results. The integrated path passes the same expression to
search and sums its captured job types and quantities. Each desk's
three quantities become inputs to a calculation graph. The graph
computes slip sheets, combines them with signs, packs each desk and
totals the supplies and totes.

The application keeps the preceding search reply for comparison.
Equal hit sequences imply unchanged quantities, so only changed desks
need their captures converted again. All replacements enter the graph
together. A change from five to eight hold requests still takes two
slip sheets and can leave the downstream packing plan unchanged.

Both streams have twenty snapshots of ten desks. The local stream
updates one ticket at one desk between snapshots. The turnover stream
represents fresh batches for all desks. Repeated documents give search
an opportunity to reuse matches. With frequent changes, materializing
hits, comparing replies, building the graph and propagating edits can
cost more than fresh arithmetic. The plan assumes a fixed desk order
and consistent ledger syntax. It does not parse free-form notes.
