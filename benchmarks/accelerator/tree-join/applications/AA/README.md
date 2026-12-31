# Parcel checks across conveyor shifts

Each root row records one parcel by shift, conveyor run and tote. A full shift uses three to eight belts. Each run handles four to nine totes of four to ten parcels. The log can end mid-tote. Identical parcel rows remain separate.

A complete inspection bundle pairs a parcel with one run test, a stop on that belt, a sensor at the stop, a tote scan and a shift audit. Belt routes persist across shifts and can share stations. Grouping by shift counts possible bundles. Signed weights encode support or disagreement, with zero for inconclusive evidence. Their product is a synthetic interaction score.

Each key gets at least one related record. The five limits of two, four, three, three and four give at most 288 bundles per parcel. The model omits timestamps and assumes every related check applies throughout its run or shift.
