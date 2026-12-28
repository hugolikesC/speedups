# Bike-share coverage on a city grid

Target S uses the `log` operation to count qualifying IDs in fixed rows. Here a row lists the bike stations within walking distance of a map cell. The cell is marked when at least eight of those stations are open and each has at least three bicycles. These thresholds define a synthetic planning rule.

The generator places 64 stations near block centers in a square district 1,600 metres across. The map has 256 cell centers, 100 metres apart. A station belongs to a cell if the sum of its horizontal and vertical distances from the center is at most 550 metres. Adjacent cells often share stations. A station appears only once per cell. This set structure differs from an event history where the same category can occur repeatedly.

## Two uses of the same map

* **Ordinary** starts with the current inventory. Each of 24 reporting intervals attempts one to three bicycle transfers. A transfer needs different open stations, a bicycle at the origin and space at the destination. Stations hold up to eight bicycles. Each accepted transfer reports both endpoints in order.
* **Adverse** compares the initial map with one proposal to close the eight stations along an avenue. There is just one revision over which to recover any indexing cost.

A report contains the bicycle count capped at four and a closure flag. The cap preserves the threshold decision. Later reports for the same station override earlier ones. The reply is a tuple of complete maps, initially and after every batch, in row order. Each map uses one byte per cell, either zero or one. Changes in stock can leave the entire map unchanged.

## Specialist and limits

The specialist builds a membership bit mask per area and a mask of currently qualifying stations inside each call. It counts set bits in each intersection. It reuses the previous map when the qualifying mask is unchanged. A changed mask triggers a full pass over the areas. If a row contains duplicate IDs, the specialist switches to counting individual occurrences to preserve general `log` semantics.

The input supplies the fixed neighborhoods. The comparison excludes routing and map construction. Grid distance ignores obstacles. Relocating stations requires new rows.

Run `python3 -B -bb check.py path/to/trial.py` with the trusted target and Python 3.10 or newer. The checks compare every snapshot with a separate count over the raw rows.
