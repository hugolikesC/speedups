# Duplex print totals by schedule phase

Each slot loads the front press, moves the old feed into drying after removing proofs and sends the drying batch to the reverse press. The old reverse batch counts as completed. Each of four ink meters adds front and reverse charges plus a priming amount.

Extend the manifest backwards periodically. At the start of slot i, the reference feed is the previous load. The reference reverse batch is the load three slots earlier plus the signed proof adjustment two slots earlier.

Subtract the reference queues from the initial feed, drying and reverse counts. Each step shifts these differences one place and inserts zero. The feed difference affects front printing once. Reverse printing needs the three initial differences in reverse order, once each. All differences vanish after three steps, even for signed counts.

Count visits to each phase using full periods and the remaining prefix. Apply the corrections to phase totals before charging ink. Read final queues from the manifest, handling the first two steps explicitly. For period p this takes O(p) exact integer operations and constant auxiliary space.
