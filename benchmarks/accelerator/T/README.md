# Freight transfers across two platform halls

A parcel terminal reviews possible onward trains for each inbound consignment. Several consignments can use the same connection. A planner switches between manifests while timetable and platform bulletins arrive. Each review applies the entire bulletin first and returns one grade for every requested position, including duplicates.

## Transfer rule

An item is 32 times the inbound train number plus the outbound train number. Each direction has trains numbered 0 through 31. The 128 fields use those decimal numbers without leading zeros.

| Field prefix | Meaning |
| --- | --- |
| `arr` | Inbound arrival minute |
| `dep` | Outbound departure minute |
| `src` | Unloading platform |
| `dst` | Loading platform |

Times are minutes within one day from 0 through 1439. A time of −1 cancels that service. Platforms 0 through 7 share one hall and 8 through 15 share the other.

Handling takes six minutes, plus two minutes per platform of distance and four more minutes when crossing halls. A cancelled service or a gap under six minutes scores −1 without consulting platforms. Otherwise the score is the gap less handling time. Negative scores get grade 0. Nonnegative scores get grade 1 plus one for each complete five minutes of slack, capped at 7.

For example, an arrival at minute 100 on platform 7 and departure at 122 on platform 8 leave ten minutes after handling. The grade is 3. If the departure moves to minute 121, the grade drops to 2. The model evaluates transfer margins only. It does not allocate platform occupancy or reserve space on a train.

## Interleaved reviews

Four groups of services run two hours apart. Each of 36 reviews covers 20 to 26 consignments with six to eight eligible departures apiece. The planner often switches back to the previous group.

In ordinary operation each bulletin replaces up to three fields. Manifests persist between reviews, with an occasional booking change. During disruption, bulletins replace 16 to 32 fields and may cancel trains. The planner rebuilds each recovery manifest and can consider later services or stranded freight. This changes both the reuse pattern and the mix of transfer margins.

## Reusing connections and ordered replies

The specialist builds a 32 by 32 table of grades for the current job. Entries begin empty. Each field maps to its train, one table row or column and one bit among 64 train bits. An actual value change clears the corresponding 32 entries once per affected train per bulletin. An entry that survives has all its inputs intact. Misses fill on demand. For operating services with a gap of at least 70 minutes, the grade is always 7 because even the longest transfer takes only 40 minutes.

The specialist also saves the last reply for each exact ordered request. It records one mask of changed trains per frame. On the second appearance of a request it builds a mask of all trains in the request. This can wait because the train numbers are fixed by the items. If no intervening change mask intersects the request mask, every grade remains valid. The earlier reply already has the right order and multiplicities. Otherwise the specialist assembles a fresh reply from the table. Both paths advance the point through which the reply has been validated.

## Applying the idea to arbitrary calculations

A runtime can collect the union of fields read while producing an ordered reply, including dependencies of any cached items it used. If those fields remain unchanged, deterministic execution follows the same branches and produces the same reply. With conditional reads the runtime must preserve the dependencies from that evaluation and refresh them on recomputation, even when the final grade stays the same. An unchanged grade can hide a change of branch.

The check program independently validates this rule using the last change to each field. On ordinary seeds 1 and 2 the prior reads certify 10 and 11 of the 36 requests respectively. Of those, 9 and 10 follow changes to unrelated fields. Both disruption streams have 36 distinct requests. These counts describe opportunities to reuse a whole reply on those inputs. They do not measure execution cost.

Tuple hashing and equality still inspect items. A cold request needs storage even if it never returns. Checking a saved request scans the intervening journal, and any intersecting change forces assembly even if a later edit restored the old value. The journal and saved replies fit these short jobs. A long-running service could bound both by expiring replies whose history it has discarded. The dense connection table is practical here because the domain has only 1,024 possible pairs.
