# Choosing map styles as the zoom changes

This application uses the `next` operation from trial P. A renderer needs a rule for every map layer at a given zoom. Each rule contains its exclusive upper limit in hundredths of a zoom level and an integer style ID. Rules are sorted by limit. The renderer takes the first pair whose limit exceeds the requested zoom, keeping the limit with the style. After the last limit the layer disappears and returns `None`.

For example, a layer with pairs `(850, 4)` and `(1200, 9)` uses style 4 at zoom 8.49 and style 9 at zoom 8.50. At 12.00 it drops out. If two limits coincide, input order determines the first eligible rule. Each request returns a tuple in layer order. The layers stay fixed throughout a call.

## Two kinds of map work

Both synthetic jobs have 48 layers with four to seven rules each. A local seeded generator assigns the style IDs and limits. Map layers can change together at shared scales. The original timetable operation searches departures independently on a clock.

- The ordinary preview starts at a saved view. It zooms in twice, adjusts the framing and returns home. Each move uses 15 frames with cubic easing. Including the initial view there are 61 requests. Style authors place limits on a half-level grid.
- The adverse job checks 60 atlas sheets in page order at independently chosen zooms from 3.50 through 19.00. Imported styles have limits at hundredth-level precision. This creates many distinct boundaries and large jumps between requests.

## Specialist and costs

`special` builds a table of layer vectors inside each call. It starts with the first rule of each layer and groups rule replacements by upper limit. At every distinct limit in ascending order it applies all replacements, including ties in input order, then saves a tuple. Between limits no rule can change. A single right-biased binary search locates the saved vector for each incoming zoom, including an exact boundary, without looking at future requests.

For R rules, L layers and B distinct limits, grouping takes expected linear work in R plus L and sorting takes O(B log B). The table copies L references for each of B + 1 bands. A request takes O(log(B + 1)) search work and retains one vector reference. Many unrelated limits can make setup and memory expensive because even unvisited bands get full vectors. This specialist covers only `next`. The workload ends at rule selection and excludes drawing and disk access.

Run `python3 -B check.py path/to/trial.py` with the reviewed trial source and Python 3.10 or newer. The check compares all four implementations to a linear scan on seeds 1 and 2 and on boundary, tie, rewind and empty-input examples.
