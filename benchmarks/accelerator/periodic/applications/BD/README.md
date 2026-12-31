# Cartridge demand in a duplex print farm

One tick is a production slot. The state records sheets at the front press, sheets drying, sheets ready for reverse printing, finished sheets and cumulative ink consumption in microlitres for cyan, magenta, yellow and black.

Both presses run simultaneously. Each colour meter adds the front recipe times the feed, the reverse recipe times the ready batch and a fixed priming charge. Proof sheets consume front ink but leave before drying. Drying takes one slot, so reverse printing uses the design from two slots earlier, including across the schedule boundary.

The manifest repeats every four to nine slots. Initial batches can include replacement copies. After three ticks the manifest determines all queue sizes. Every further period adds fixed amounts to the counters, giving linear growth even under repeated composition.

The model assumes adequate press capacity and uninterrupted ink replenishment. It forecasts consumption without predicting cartridge changes or downtime.
