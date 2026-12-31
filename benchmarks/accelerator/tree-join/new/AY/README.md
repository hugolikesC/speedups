# Changes to local build watch lists

Two watch lists share a local build configuration. The file table covers their union. Added files carry weight one, removed files carry minus one and retained files carry zero.

Each package has a common module used by every target. It attracts three times the sampling weight of other modules when assigning additional files. Each other module serves one required target and can serve others. A module owns up to three test suites. Larger suites split into up to four shards.

A match pairs a file with a target profile and a test shard through their common module. Counts include retained files. Weighted totals by package give the change in scheduled shard runs if each watched file triggers once. Some suites require a second run.

Four targets and three profiles per target bound the combinations at 144 per file. The model assumes compatible profiles and ignores coalesced triggers and indirect dependencies.
