# Harbor fees by vessel call

A terminal reconciles container consignments with charges posted for each vessel call. Each manifest row gives the call number, total containers, empty containers and refrigerated loads. A refrigerated load counts as a loaded container and also incurs a power supplement.

Each charge row gives the call number and three rates in cents per container. They apply to loaded containers, empty containers and refrigeration respectively. Wharfage and crane handling contribute separate rates. Some calls also have power fees or negative contract rebates. All postings for a call apply to every consignment on that call. The query returns one net amount in cents.

The synthetic ledgers have equal row counts. Contract carriers tend to book more lots. A final wharfage charge can represent a vessel unloading with its own crane. The model omits storage duration, taxes and minimum charges.
