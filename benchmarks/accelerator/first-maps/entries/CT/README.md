# Shelf order for monthly periodicals

A library is indexing back issues. Each issue has a printed title, a Roman annual volume and a decimal issue number. The archive needs a string key that sorts by filing title, then by numeric volume and issue. For example, `The North-West Review / XLIV / 7` becomes `north_west_review/044/07`. Sorting these keys puts issue 9 before issue 10 and volume IX before volume X. The batch returns keys in input order so each stays attached to its record.

The synthetic catalogue has 64 titles, volumes I through CXXVIII and issues 1 through 12. The title rule lowercases ASCII, drops a leading word The, expands an ampersand to and, and converts spaces and hyphens to underscores. The two numeric fields use three and two digits respectively. The input format uses a slash surrounded by spaces. The code assumes canonical Roman spelling, valid monthly numbers and the stated title conventions.

Each integer slot in the catalogue selects one of eight series names and eight publication types, then a volume and issue. The generator walks the 98,304 slots with a seed-dependent starting point and stride. The only prime factors of the catalogue size are two and three. The stride is one more than a multiple of six, so a full cycle visits every slot before any repeats.

## Sharing work within one import

The single-item converter reads the Roman digits from right to left, subtracting a smaller digit immediately before a larger one. For batches of eight or more, the batch converter saves a formatted prefix for each title and a formatted middle section for each distinct Roman numeral. Two different titles can share the same volume calculation, and different volumes can share a title. An additional local cache handles repeated complete labels before they need splitting.

For a new volume, the batch converter first adds all the digit values. The allowed subtractive pairs are IV, IX, XL and XC. Each changes the additive sum by twice its smaller digit. A canonical volume in this range has at most one such pair per decimal place. For example, XCIX sums to 121 before subtracting 20 and 2 to get 99. Larger numeral systems with additional subtractive pairs would need a revised rule.

All caches start empty and expire with the call. The number of saved prefixes and middle sections is bounded by 64 and 128. The complete-label cache needs space proportional to the distinct labels in the batch. A short import with little overlap can spend more on setup and lookups than it saves. Very small batches take the single-item path directly.
