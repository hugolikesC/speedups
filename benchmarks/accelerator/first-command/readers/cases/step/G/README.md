# Signed zero in schedule files

Two compact one-counter jobs, `idle` and `signed`, encode identical values.
The second uses `-0` everywhere, including the tick count. A formatted
export, `spaced`, mixes all four legal whitespace characters with signed
limits and the largest tick count. The `full` job fits sixteen counters
and sixteen matrices into exactly 128 KiB, with whitespace before its
final `-0`.

Fixed-width formatting can introduce invalid zero prefixes. In `doubled`
the state contains `00`. In `extended` a matrix entry has a minus sign
and 65,536 zeros. In `padded` the last tick token becomes `01` without
changing file length. Removing each redundant prefix restores a valid
document. In `overflow` a negative power of ten parses as an integer
but exceeds the state magnitude limit. The checks compare complete
decoded lists without advancing the schedule.
