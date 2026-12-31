# Catering bids at a three-day music festival

`generate(seed, n)` creates a ledger of 1 to 8,192 vendor bids, holds and withdrawals. Vendors usually bid in a preferred zone of up to eight stalls. Group by the stall's zone.

Each bid joins a menu and crew by vendor, plus a service shift and equipment kit by stall. The shift selects gate appointments by zone and time slot. Neighboring stalls share appointments. Every valid combination counts once. Its score multiplies the signed bid weight by menu and shift preferences. Holds score zero. A withdrawal reverses a prior score while adding another record.

Each bid has one or more options in every branch. At most four menus, two crews, six shifts, three kits and three appointments per shift give 432 combinations per bid. Even the largest ledger admits at most 3,538,944 combinations.

The model counts alternatives independently and ignores capacity conflicts. Run `python3 -IBS -bb check.py` to verify grouped counts without expanding the joins.
