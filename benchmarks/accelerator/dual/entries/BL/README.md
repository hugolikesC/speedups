# Reuse a label across distinct records

Suppose each tray holds 50 consecutively numbered cards. The first stage
finds the tray, and the second renders its label. Cards 51 and 100 both
produce tray 2. Once the program has rendered `Tray 02`, it can return
that text for either card while the entry remains available.

The callbacks must be pure and deterministic on immutable values. Every
item goes through `prepare` in order. Only its result can become a lookup
key. This avoids indexing unique records and leaves expensive repeated
work in the first stage untouched.

## Allocate tables as needed

The first eligible result occupies a single recent entry. A second
different key creates the front array. Each slot holds a type, key,
finished value and address. Integers supply their own address. Strings
and bytes use their Python hash. The address selects a slot by remainder.

The first collision creates a second array for displaced entries. A hit
there moves to the front, and the displaced front entry moves to its own
back slot. The array lengths are consecutive odd numbers, so addresses
one front length apart spread across the back array. Both arrays together
hold at most 4080 entries. The recent entry then refers to a front entry.
Collisions in both arrays can evict useful work.

## Exact hits and direct evaluation

Only exact integers, strings and bytes enter the index. Every hit needs
the same exact type before any equality comparison, including for the
recent entry. Other values pass straight to `finish`. No lookup tests the
truth of a finished result. A hit can therefore return `False` or `None`.

When fewer than one in eight positions in a 64-item block reuse an answer,
the next stretch runs through nested maps. These stretches grow to at most
512 positions before the program checks for reuse again. A burst of repeats
can pass unnoticed. Cheap callbacks can also cost less than maintaining
the index.

Both routes resolve each position before preparing the next. A short
map output reveals a callback that raised `StopIteration`. Both routes
report that error as `RuntimeError`. Other exceptions propagate directly.
