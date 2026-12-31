# Seasonal inspections for a bike fleet

A bike hire operator shifts bikes between a railway station, a lakeside station and a storage depot. The four state values are the three bike counts and the cumulative number of planned inspections. The initial allocation is for winter. Each tick opens one season, starting with spring.

Summer draws bikes to the lake. Autumn sends more bikes to the railway. The depot covers the difference. Both stations inspect each bike a prescribed number of times per season. Stored bikes receive one inspection each.

The literal loop moves the bikes before counting inspections. The schedule reads all fields simultaneously, so its last row includes the change in inspections caused by those transfers.

Winter restores the original allocation. Each year adds the same affine function of starting stock to the inspection count. Repeated transformations therefore grow at most linearly. The model assumes fixed seasonal targets and omits breakdowns and new purchases.

Run `python3 -IBS -bb check.py`.
