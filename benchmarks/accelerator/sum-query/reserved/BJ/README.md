# How many adjacent seating options can the ticket desk offer?

Before issuing final seat numbers, a theatre pools the blocks provisionally held for its customers. Every block belongs to the same price zone. A chart entry gives the section, row, first seat and number of consecutive seats. A ticket order records its number, party size and counts of adults and children.

The result counts distinct pairs of an order and a possible first seat. A party of three can start at three positions in a block of five. An exact fit still gives one choice. Identical party sizes count separately.

Each provisional block includes up to two spare seats. Fixed bookings separate blocks within a row. The calculation considers each order independently, so choices may overlap. It cannot tell the desk which placements can coexist or account for seat preferences.
