# Regional ledger of generator tariff segments

A region contains grid zones. Each station belongs to one zone and contracts a tariff for its generators. Small stations are more common than large ones. Generator capacity varies with technology. Stations share up to 24 plans.

A schedule divides a day into segments of one or two four-hour blocks. Daytime and overnight segments can use different rate cards. A card lists a base credit and possibly a network fee and an incentive. Very small fleets use a shorter horizon and fewer rate options to fit the row limit.

Each region counts one entry per generator, segment and applicable tariff component. The signed score multiplies availability, capacity, duration and component points before summing. Offline stations retain their entries with zero scores. Six segments and three components per segment bound each generator at 18 entries.

The model assumes constant capacity and omits dispatch decisions, grid constraints and actual prices.
