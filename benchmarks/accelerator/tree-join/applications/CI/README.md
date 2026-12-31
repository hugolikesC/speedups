# Weekly menu revisions and ingredient sourcing

A central kitchen serves six counters each day. Menu entries record signed changes in portion orders, with zero for a provisional listing. Each week features a recurring dish. The report groups entries by week.

A recipe links independently to ingredient lines and serving sizes. Each ingredient can have several supplier offers. Each supplier lists delivery slots. One match selects a menu entry, one ingredient line, one offer, one serving size and one delivery slot. Multiplying the order change by ingredient units and serving size gives the signed adjustment for that option. Offers and slots have unit weight. Alternatives count separately, so the sum describes possible adjustments across options.

Each recipe has up to six lines and two sizes. Four offers per ingredient and three slots per supplier bound matches at 144 per entry. Unquoted garnishes drop out individually. The model ignores inventory, delivery capacity and dependencies between ingredients.
