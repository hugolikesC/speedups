# Budget headroom for festival power strip hires

A festival planner reviews past hire tariffs against bookings from small stalls and equipment desks. Each booking records outlets needed per strip, strip quantity, rental days and the daily budget in cents per strip. Each tariff records outlet count, daily hire price, preparation fee and collection fee. All three charges are in cents per strip. Preparation and collection apply once per hire.

A tariff qualifies when its outlet count meets the request. The query adds the booking’s budget minus the quoted cost across all qualifying pairs. This signed total in cents is the numerator for mean headroom per option. Repeated tariff observations retain their weight.

Each option is priced independently. The model ignores stock limits, availability dates and electrical compatibility. It cannot select an allocation or determine a final invoice.
