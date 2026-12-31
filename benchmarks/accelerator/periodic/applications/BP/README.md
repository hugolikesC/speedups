# Image totals on a recirculating inspection conveyor

A test rig circulates five trays carrying different numbers of sample parts. The first five state entries give the part counts at positions zero through four. The last two count images recorded by the top and side cameras, both starting at zero.

Each tick photographs the trays at positions zero and two, respectively. Each camera takes its programmed number of images per part. Then every tray advances one position, with the last returning to zero. A program starts with one image per part plus one calibration frame per camera. Separate phases emphasize top and side views, optionally followed by mixed exposures. The program repeats after three to six ticks.

The trays never change load. Each camera adds at most 106 images per tick. Composing steps preserves the permutation and adds camera coefficients, so growth is linear. Totals include repeat inspections and assume no missed frames or tray changes.
