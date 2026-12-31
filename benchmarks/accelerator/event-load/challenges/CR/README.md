# Staircases in scheduled load

Each reservation includes its start tick and excludes its end. In `relay` a handover changes six units to five. In `rebate` two credits exactly offset a standing charge before a smaller positive reservation begins.

In `terraces` the rising and falling steps widen by one and two ticks respectively. Level 7k therefore lasts 3k ticks below the peak. The `descent` case adds a negative unit at equal intervals. In `pipeline` immediate replacements keep seven jobs active for 83 ticks.

The `rollover` jump crosses both signed 32-bit limits. In `landings` two opposite staircases give each level eight ticks, plus eleven idle ticks for zero. In `notches` each credit expires one tick early. The checker reconstructs loads between distinct boundaries and verifies the signed integral.
