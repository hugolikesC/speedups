# Warehouse staffing across cart routes

A pick wave repeats a group of stops on each cart tour. Every tour covers two approach legs, full aisles and one connector between consecutive aisles. Each aisle spans its bay count times its bay pitch in metres.

Rate samples give deciseconds per metre, per first unit at a stop, per extra unit and per cart handoff. Each picker supplies 600 deciseconds per scheduled minute after breaks and setup.

Each combination of wave, layout, rates and roster contributes available time minus required time. Divide the total by the number of combinations and by 36,000 for mean spare person-hours. Surpluses can mask shortfalls. The model treats the four pools as independent and ignores congestion and uneven work distribution.
