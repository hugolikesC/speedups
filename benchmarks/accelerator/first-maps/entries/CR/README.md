# Ice hockey form cells

A standings board shows recent results beside each club. Its input feed gives the league, round, home and away club codes, the club whose row is being filled, the final score in home order and the stage that decided the game. Each fixture supplies two records. For example, the away record `L01 R01 C02-C16 A 4-2 RT` produces `L 2-4 RT  GD -2  PTS 0`.

The board uses a three-point league rule. A regulation win (RT) earns three points and a regulation loss earns zero. Overtime (OT) and shootout (SO) split the points two to the winner and one to the loser. A tied regulation score gets one deciding goal in the recorded result. The form cell puts the current club's goals first, computes its signed goal difference and displays the points earned.

## Synthetic fixtures

Each league has 16 clubs. One stays fixed while the other 15 rotate for 15 rounds, with the opposite venues for the next 15. The eight pairings in a round use different clubs. League, round, ordered pairing and side together identify each record, independently of the goals. After 480 records a new league starts. An odd request ends on a home record. The seed shifts the rotation and the integer calculation that generates the scores. Each score ranges from zero to seven including any deciding goal.

## Batch implementation

The ordinary conversion splits the record and parses the two goal counts. The batch version uses the last eight bytes as a dictionary key. They include the side, both single-digit scores, the separators and the two-letter stage. These fields determine the entire cell, so even unrelated fixtures can share the formatted bytes. On a miss, subtracting the two ASCII digit codes gives the exact margin because their zero offsets cancel. The same codes supply the displayed digits.

For at least 128 items with at most 16 distinct records in the first 32, the function also groups whole records before extracting suffixes. Updating the values of that ordered dictionary associates each unique record with its cell. Looking up every original item then restores order and multiplicity. All preparation belongs to the call. No fixture order or pairing is needed.

This approach assumes the fixed score width and spacing of this feed. It would need a different parser for double-digit scores. A small batch of distinct outcomes can spend more on dictionary setup than it saves. A repetitive prefix followed by fresh fixtures can also trigger an unnecessary full-record table. Under ordinary hashing, work is linear in the record count. The suffix dictionary grows with distinct results and sides. The optional full-record dictionary grows with distinct records.
