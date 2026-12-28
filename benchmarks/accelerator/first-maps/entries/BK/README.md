# Football standings from fixture cards

A league board receives one printable ASCII card per club. Twelve clubs play each other twice, giving each club 22 fixtures. The eight-byte club code is followed by 22 fields, each a space and three characters. A completed fixture such as `3:1` lists the club's goals first regardless of venue. Both scores are single digits. The marker `-:-` means the fixture has yet to be played.

Each answer is a row of bytes containing the club code, games played, wins, draws, losses, goals scored, goals conceded, signed goal difference and points. A win earns three points and a draw earns one. Four results of `3:1 1:1 0:2 2:0` with the other fixtures unplayed give `L008-C07 4 2 1 1 6 4 +2 7` for club L008-C07.

The generator produces matching reports for both clubs in each fixture. A partial last division supplies only the requested cards. Up to 8192 cards need at most 683 consecutive division numbers modulo 1000. Each division uses twelve distinct club numbers, so the codes are unique within a generated batch.

## First batch

The direct conversion reads each score separately. The batch calculation takes the two columns of score digits with strided slices and packs each column into a base-256 integer. It builds two 22-byte constants inside the call.

For a win, the difference between the club digit and the opposing digit must be positive. Adding that difference to 127 gives a value from 118 to 136. Each result fits in one byte, so the packed addition and subtraction give the exact separate results without a carry or borrow between positions. Counting the high bits counts wins. Reversing the difference counts losses. The paired dashes contribute neither. Subtracting wins and losses from games played gives draws.

Every power of 256 has remainder one modulo 255. Subtracting 48 per played digit and 45 per dash from the packed column before taking that remainder yields the sum of the scores. The maximum is 22 times 9, or 198, so the sum cannot wrap.

A local dictionary computes each distinct card once. Insertion order suffices for a batch of unique cards. For duplicates, looking up every original card restores multiplicity and order. Two snapshots of one club can have different scores, so the key includes the entire card.

Both methods assume this fixed format. Wider scores would require different offsets and arithmetic bounds. On short batches the masks and dictionary can cost more than the work saved. The dictionary also uses space proportional to the number of distinct cards.

The checks cover unplayed cards, extreme and alternating results, independent totals, both seed streams through 8192 cards, permutations and repeated cards.
