# Packing a stepped theatre wall

A touring crew dismantles a painted wall into rectangular panels. The first bay holds one panel, the next holds two, and each subsequent bay has one more. Panels get wider from bay to bay and taller from tier to tier. All dimensions are whole centimetres.

The crew cuts two foam sheets per panel, one for each face. Each sheet extends beyond every edge by the same margin. With a two-centimetre margin, a panel measuring 50 by 30 needs two sheets measuring 54 by 34. The query totals the cut area in square centimetres.

The seed selects the starting dimensions, increments and margin. The calculation excludes cutting waste, roll widths and spare material. Very large inputs exercise the arithmetic beyond practical stage sizes.

Run `python3 -IBS -bb check.py` for independent checks.
