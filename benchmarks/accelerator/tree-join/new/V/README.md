# Legend references during a map pan

A terrain viewer loads a whole legend section whenever a visible layer uses it. For example, stream and lake overlays both request every active water swatch. The export contains the first n tile and layer pairs in scan order across the union of two views. The last tile can be incomplete.

Each swatch joins to styles in its section, then to their coverage records and the corresponding tiles. Grouping by swatch gives its reference count across the union. Entering tiles weigh one, departing tiles minus one and retained tiles zero. Other weights are one, so the weighted total gives the net change in references within the export.

Nearby tiles share elevation trends that influence overlay frequencies. Each section contains one to four observed swatches, bounding the join at four times n. This model omits continuous motion, zoom changes and individual symbol visibility within a layer.
