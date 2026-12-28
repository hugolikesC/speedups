# Warehouse occupancy updates for remote displays

This application uses the paint operation of trial AK to combine assignments to 128 bin indicators. Displays reconnect at different points in an event log. A display needs one patch that carries every assignment since its last acknowledged position, including explicit clears.

## Contract

The input is a tuple containing the string `paint`, a tuple of events and a tuple of half-open intervals. Each event contains two unsigned 128-bit integers. The mask selects the bins being reported. The corresponding bits in the second integer give the new occupancy values. A later report for a bin replaces its previous value.

The endpoints count events already consumed. An interval (a, b) includes event indices a through b − 1, with 0 ≤ a ≤ b ≤ the log length. For each nonempty interval, return the union of its masks and the final occupied bits among those bins, in a pair. Unreported bits are zero in the second field and must be left alone on the display. An empty interval returns `None`. Keep the original request order and all repeated results.

For example, a report of mask 3 and value 3 marks bins 0 and 1 occupied. A later report of mask 1 and value 0 clears bin 0. The combined pair is (3, 2). The mask records that bin 0 received an assignment even though its final bit is zero.

## Traffic

The simulated rack starts empty. One bin changes per event. The controller normally reports that bin or its entire bank of 16 bins. Both streams contain the same number of events, between 288 and 384.

* In ordinary operation, ten displays synchronize at the ends of six dispatch rounds. A display may miss a round or have received some live events already. Requests appear in display order within each cutoff. A successful catch-up advances the display's cursor.
* In adverse operation, displays poll independently after gaps of up to 60 events. The controller also reports a full rack snapshot every eighth event. Cutoffs differ from poll to poll, and a backward scan needs at most eight events per request.

These requests follow acknowledgements and publication cutoffs. There is no requirement that the ranges share a common event. Reports can cover distant bins together and a single snapshot can supersede the entire prior history.

## Specialist

Group consecutive requests with the same end. For each group with multiple requests, sort their indices by decreasing start and extend a suffix backward. Only bits absent from its coverage mask can be supplied by an earlier report. Once the mask is full, all longer suffixes have the same answer. A single request goes straight to the backward scan. Nonconsecutive groups remain independent, even when their cutoffs coincide.

For a group of k requests the specialist uses O(k log(k + 1)) ordering work and scans at most the longest interval once. It uses O(k) temporary space plus the ordered output. The log and request queue must be available for the call. Separate groups can revisit events. Frequent full snapshots and short intervals leave little scanning work to share.

## Check

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer and the reviewed AK trial file. The check compares all methods with forward replay on seeds 1 and 2 and small examples involving clears, empty intervals, repeated cutoffs, boundary bits and full coverage.
