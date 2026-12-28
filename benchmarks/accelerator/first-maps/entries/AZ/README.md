# Hockey standings from eighteen game results

A fixture board receives one completed 18-game record per team. Each record is a nonnegative 36-bit integer. The lowest pair of bits describes the first game. Every following pair describes the next game.

| Bits | Result | Points |
| --- | --- | --- |
| 00 | Regulation loss | 0 |
| 01 | Overtime loss | 1 |
| 10 | Overtime win | 2 |
| 11 | Regulation win | 3 |

The board needs a descending sort key for each record, in input order. The league compares total points, then regulation wins, then total wins. The key is 10,000 times points plus 100 times regulation wins plus total wins. Both win counts fit in two decimal places. An exact tie stays tied. For example, a regulation win and seventeen regulation losses give 30101. One overtime win, one overtime loss and sixteen regulation losses give 30001.

## Computing the key

`convert` reads the games one at a time. `fast` splits the record into two masks. The high bit of each pair identifies a win and contributes two points. The low bit contributes one point. Shifting the high bits down by one position puts both masks in alignment. Their intersection marks regulation wins. Counting the set bits in the three masks gives all the terms of the key. Each high bit contributes 20001 because it counts toward both points and total wins.

For batches of at least 32 records, the function counts occurrences of the middle record. If all records match, it computes one result. If the sample repeats, it caches complete results for this call only. Otherwise it evaluates the masks directly. All routes preserve order and multiplicity. The count costs a linear scan, and one repeated record can trigger a cache for an otherwise diverse batch. A unique middle record can also hide repeats elsewhere. The cache uses space proportional to distinct records.

## Synthetic records

The generator advances by an odd stride modulo 2 to the power 36. Since the stride and modulus are coprime, each seed gives a full cycle before any record repeats. Both the starting point and stride vary with the seed. The records represent independent board entries. They need not form a mutually consistent league schedule. Every slot represents a played game, so zero bits count as a regulation loss.
