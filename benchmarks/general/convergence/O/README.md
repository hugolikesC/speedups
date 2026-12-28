# Fare card inventory after a shift

A ticket machine at a bus or tram stop issues blank fare cards. Its tray
holds 160 cards. A stock report needs the final count for each independent
shift, in input order.

* Event 0 requests one card. An empty machine cannot issue one and stays empty.
* Event 1 delivers a pack of 40 cards. The attendant takes away any that do
  not fit.

Both transitions depend on the current stock. For example, an empty tray
receiving a pack and then 40 requests ends empty. The same requests followed
by the pack leave 40 cards. Summing the raw changes loses that distinction.

## Synthetic shifts

Each of 16 stations contributes three twelve-hour shifts. The station has
a typical demand level and two commuter peaks. Starting stock ranges from
64 to 160. Each half hour brings 28 to 52 requests plus 14 at peak times.
The service round falls among those requests. A visit may be missed, and a
peak visit can deliver two packs as separate events. No shift inherits the
previous shift's final count.

## Manual method

The processed suffix maps a starting stock x to x plus a shift, clipped to
a lower and upper bound. Initially the shift is zero and the bounds are
zero and 160. A reverse byte search locates the previous delivery.

Prepending k requests subtracts k from the shift. The lower bound stays
fixed because requests leave an empty tray empty. The new upper bound is
160 plus the updated shift, clipped to the previous bounds. Prepending a
delivery adds 40 to the shift. The upper bound stays fixed because a full
tray stays full. The new lower bound is the updated shift clipped to the
previous bounds.

When the bounds coincide, every possible earlier history gives the same
final count. Otherwise continue until the beginning and clip the adjusted
initial stock.

The method uses constant scratch space per shift and up to a linear scan.
It relies on these two bounded stock changes and a request for final counts
only. It cannot report missed sales, intermediate balances or arbitrary
transition tables.

Run `python3 -B check.py` to compare with chronological table lookup on
both seeds, every single transition, empty inputs and boundary histories.
