# Six checks of the installed algorithms

Each audit compares complete answers on constructed inputs, then explores one way to avoid work. The counts refer to the named operations. An avoided regular expression call, multiplication or join need not be worth more than the new test that avoids it. These experiments make no elapsed-time claim.

| Module | Main finding | Where the shortcut can fail to help |
| --- | --- | --- |
| [Guarded search](AH/README.md) | One literal check shared across patterns reduced 608 regex calls to 96 in a mixed batch. It also used 120 literal searches and 144 guard checks. | A late valid opener can force repeated searches. |
| [Word frequencies](AP/README.md) | An aligned comparison can avoid splitting a common repeated phrase at a distant copy. | The same offset can be useless after an insertion. |
| [Ordered top results](BU/README.md) | A bound can delay sorting work while the winners stay fixed. | Uniform ties or changes among winners can require both the bound and the original work. |
| [Path lookups](BZ/README.md) | Some absolute links into the known directory can reuse a verified component prefix. | Similar sibling names and symbolic links require care. |
| [JSON replies](AF/README.md) | Identical values with new IDs allowed a prototype to reuse assembled byte strings. | Every distinct complete reply still needs its output bytes. |
| [Interval queries](BG/README.md) | Combining simultaneous arrivals and departures reduced 1,025 depth entries to two on the regular handoff example. | The nested example retained all 260 entries. Counts of distinct bookings must be handled separately. |

The six scripts passed on CPython 3.10.22, 3.13.18 and 3.15.3. To reproduce, start in a trusted repository root on POSIX with a writable checkout. The path test creates and removes its own temporary tree. No downloaded packages are needed.

~~~sh
for code in AF AH AP BG BU BZ
do
  python3 -I -B -S "benchmarks/general/package-reviews/$code/audit.py" "$PWD" || exit 1
done
~~~

These prototypes inspect details of the reviewed revision. An improvement to the package may change their operation counts. Their behavior on small or adversarial inputs helps identify which methods warrant a full comparison.
