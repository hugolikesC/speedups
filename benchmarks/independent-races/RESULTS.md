# Timing comparisons on independent single requests

The [protocol](README.md) fixes the policies and baseline. The [audit](AUDIT.md) checks medians, work, timing orders and charge bounds. The ratios compare direct execution with the listed policy. Above one favors the policy. The best control is the fastest of direct execution and the two individual generators for each case. The sum ratio divides the sums of per-case medians. It weights slow jobs more heavily.

[Run 1 data](run-1.json) · [Run 2 data](run-2.json)

| Run | Policy | Wins / direct | Median | Geometric mean | Sum ratio | Wins / best | Worst |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Equal steps | 6/27 | 0.531× | 0.848× | 0.675× | 0/27 | 0.169× |
| 1 | Steps 9 to 1 | 4/27 | 0.844× | 0.795× | 0.888× | 0/27 | 0.110× |
| 1 | Equal time | 8/27 | 0.456× | 0.772× | 0.610× | 0/27 | 0.148× |
| 1 | Time 9 to 1 | 4/27 | 0.791× | 0.743× | 0.823× | 0/27 | 0.098× |
| 2 | Equal steps | 6/27 | 0.536× | 0.855× | 0.691× | 0/27 | 0.175× |
| 2 | Steps 9 to 1 | 4/27 | 0.820× | 0.807× | 0.908× | 0/27 | 0.116× |
| 2 | Equal time | 8/27 | 0.460× | 0.772× | 0.621× | 0/27 | 0.154× |
| 2 | Time 9 to 1 | 4/27 | 0.728× | 0.741× | 0.834× | 0/27 | 0.095× |

Timing intervals describe resampling rounds within this particular collection of tasks. The inputs are generated. These measurements cannot predict a percentage improvement for unrelated software.

## Run 1 on seed 3341297

Median times are in microseconds. The last column divides the direct time by the equal-time policy.

| Case | Direct | First | Second | Equal steps | Steps 9 to 1 | Equal time | Time 9 to 1 | Direct / equal time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [i-invoices](I/README.md) | 242.71 | 283.10 | 1,415.12 | 435.04 | 313.04 | 637.15 | 349.85 | 0.381× |
| [i-manuals](I/README.md) | 230.23 | 273.12 | 77.94 | 237.69 | 300.81 | 181.96 | 330.23 | 1.265× |
| [i-revisions](I/README.md) | 229.27 | 270.04 | 273.38 | 424.85 | 295.06 | 593.12 | 326.10 | 0.387× |
| [j-dense](J/README.md) | 379.81 | 387.29 | 81.46 | 452.90 | 425.29 | 198.62 | 465.31 | 1.912× |
| [j-linked](J/README.md) | 379.23 | 387.50 | 2,510.94 | 535.02 | 425.60 | 878.52 | 469.27 | 0.432× |
| [j-small](J/README.md) | 59.90 | 66.54 | 88.44 | 173.75 | 99.62 | 177.10 | 110.94 | 0.338× |
| [k-trips-a](K/README.md) | 318.75 | 363.44 | 1,268.85 | 727.79 | 406.60 | 792.92 | 437.69 | 0.402× |
| [k-trips-b](K/README.md) | 27.85 | 244.83 | 23.83 | 57.48 | 252.08 | 61.15 | 283.00 | 0.456× |
| [k-trips-c](K/README.md) | 97.54 | 289.52 | 289.00 | 578.60 | 342.85 | 657.71 | 366.25 | 0.148× |
| [l-strokes](L/README.md) | 733.58 | 701.88 | 2,752.90 | 1,067.67 | 753.75 | 1,513.35 | 821.21 | 0.485× |
| [l-clusters](L/README.md) | 679.58 | 645.50 | 662.96 | 1,280.37 | 743.35 | 1,368.37 | 760.50 | 0.497× |
| [l-columns](L/README.md) | 592.73 | 596.60 | 74.73 | 141.56 | 592.75 | 154.19 | 699.25 | 3.844× |
| [m-staggered](M/README.md) | 249.06 | 281.88 | 526.73 | 469.79 | 306.69 | 625.71 | 342.54 | 0.398× |
| [m-hourly](M/README.md) | 270.79 | 304.12 | 18.85 | 45.48 | 226.75 | 49.21 | 189.06 | 5.503× |
| [m-teams](M/README.md) | 247.90 | 280.15 | 281.35 | 487.94 | 308.15 | 620.42 | 346.02 | 0.400× |
| [n-bank-a](N/README.md) | 62.29 | 58.77 | 1,233.94 | 127.23 | 73.79 | 137.56 | 78.71 | 0.453× |
| [n-bank-b](N/README.md) | 1,443.56 | 2,207.54 | 21.00 | 54.90 | 239.00 | 50.96 | 212.46 | 28.328× |
| [n-bank-c](N/README.md) | 1,529.40 | 2,297.42 | 2,099.83 | 4,712.21 | 2,580.42 | 4,671.27 | 2,814.12 | 0.327× |
| [o-chicane](O/README.md) | 837.04 | 848.54 | 164.50 | 276.81 | 908.77 | 330.50 | 992.50 | 2.533× |
| [o-spur](O/README.md) | 353.81 | 356.77 | 1,486.17 | 779.04 | 389.19 | 761.85 | 420.90 | 0.464× |
| [o-bank](O/README.md) | 535.44 | 532.06 | 515.06 | 1,087.63 | 575.62 | 1,089.94 | 638.52 | 0.491× |
| [p-round-robin](P/README.md) | 337.79 | 333.71 | 1,779.23 | 600.19 | 373.71 | 723.67 | 401.27 | 0.467× |
| [p-batched](P/README.md) | 29.79 | 264.75 | 29.00 | 63.48 | 251.52 | 65.81 | 284.71 | 0.453× |
| [p-draining](P/README.md) | 145.85 | 321.06 | 265.38 | 600.65 | 367.06 | 572.29 | 384.04 | 0.255× |
| [q-mirrors](Q/README.md) | 257.40 | 38.56 | 659.83 | 58.65 | 44.23 | 97.60 | 54.52 | 2.637× |
| [q-handoffs](Q/README.md) | 322.69 | 258.81 | 23.56 | 60.62 | 273.96 | 54.50 | 229.56 | 5.921× |
| [q-bursts](Q/README.md) | 361.56 | 421.58 | 451.73 | 684.12 | 461.33 | 905.29 | 500.29 | 0.399× |

The sum of direct medians was 10.956 ms and the sum for equal time was 17.971 ms. The paired resampling interval for the geometric mean was 0.764× to 0.775×.

## Run 2 on seed 8914379

Median times are in microseconds. The last column divides the direct time by the equal-time policy.

| Case | Direct | First | Second | Equal steps | Steps 9 to 1 | Equal time | Time 9 to 1 | Direct / equal time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [i-invoices](I/README.md) | 228.06 | 268.85 | 1,342.73 | 392.06 | 287.60 | 593.94 | 327.31 | 0.384× |
| [i-manuals](I/README.md) | 226.94 | 269.10 | 75.92 | 240.71 | 297.79 | 177.06 | 325.65 | 1.282× |
| [i-revisions](I/README.md) | 229.25 | 268.69 | 267.04 | 416.17 | 290.67 | 590.83 | 326.40 | 0.388× |
| [j-dense](J/README.md) | 382.75 | 391.54 | 82.06 | 445.38 | 425.12 | 201.48 | 469.81 | 1.900× |
| [j-linked](J/README.md) | 385.10 | 395.50 | 2,501.96 | 535.85 | 432.98 | 884.81 | 470.58 | 0.435× |
| [j-small](J/README.md) | 56.31 | 63.94 | 88.81 | 172.90 | 99.50 | 174.21 | 107.94 | 0.323× |
| [k-trips-a](K/README.md) | 339.19 | 378.79 | 1,361.73 | 762.67 | 431.88 | 842.58 | 466.19 | 0.403× |
| [k-trips-b](K/README.md) | 29.13 | 257.23 | 25.10 | 58.00 | 231.27 | 64.33 | 306.65 | 0.453× |
| [k-trips-c](K/README.md) | 96.62 | 278.54 | 282.56 | 551.52 | 329.25 | 627.35 | 351.06 | 0.154× |
| [l-strokes](L/README.md) | 738.56 | 727.83 | 2,823.54 | 1,097.40 | 769.04 | 1,514.73 | 844.23 | 0.488× |
| [l-clusters](L/README.md) | 702.27 | 660.94 | 687.33 | 1,311.06 | 753.02 | 1,396.10 | 779.96 | 0.503× |
| [l-columns](L/README.md) | 618.40 | 605.17 | 75.85 | 144.58 | 597.98 | 155.65 | 708.50 | 3.973× |
| [m-staggered](M/README.md) | 250.21 | 281.73 | 503.83 | 476.67 | 310.96 | 632.46 | 345.35 | 0.396× |
| [m-hourly](M/README.md) | 249.31 | 280.85 | 20.29 | 50.25 | 252.31 | 52.42 | 234.31 | 4.756× |
| [m-teams](M/README.md) | 249.77 | 284.71 | 306.67 | 488.90 | 317.56 | 634.54 | 347.35 | 0.394× |
| [n-bank-a](N/README.md) | 75.04 | 75.04 | 1,616.48 | 162.15 | 91.48 | 169.85 | 103.21 | 0.442× |
| [n-bank-b](N/README.md) | 1,599.31 | 2,358.56 | 23.42 | 63.69 | 259.29 | 62.23 | 231.75 | 25.700× |
| [n-bank-c](N/README.md) | 1,440.58 | 2,167.54 | 1,967.60 | 4,374.67 | 2,433.42 | 4,340.12 | 2,615.96 | 0.332× |
| [o-chicane](O/README.md) | 779.58 | 787.33 | 149.88 | 267.65 | 838.21 | 326.60 | 923.19 | 2.387× |
| [o-spur](O/README.md) | 331.25 | 336.27 | 1,412.81 | 746.62 | 370.77 | 702.85 | 394.25 | 0.471× |
| [o-bank](O/README.md) | 518.37 | 517.23 | 507.00 | 1,046.81 | 555.69 | 1,044.54 | 619.98 | 0.496× |
| [p-round-robin](P/README.md) | 317.90 | 318.23 | 1,704.77 | 565.17 | 348.81 | 679.71 | 381.60 | 0.468× |
| [p-batched](P/README.md) | 29.58 | 282.50 | 28.98 | 64.21 | 255.62 | 64.29 | 278.94 | 0.460× |
| [p-draining](P/README.md) | 156.12 | 348.04 | 284.17 | 639.60 | 379.71 | 636.67 | 406.71 | 0.245× |
| [q-mirrors](Q/README.md) | 260.33 | 26.46 | 678.96 | 44.29 | 33.62 | 71.56 | 40.58 | 3.638× |
| [q-handoffs](Q/README.md) | 327.06 | 218.65 | 21.13 | 51.19 | 243.54 | 54.56 | 225.33 | 5.994× |
| [q-bursts](Q/README.md) | 380.33 | 503.92 | 472.38 | 748.02 | 478.23 | 1,014.69 | 548.67 | 0.375× |

The sum of direct medians was 10.997 ms and the sum for equal time was 17.710 ms. The paired resampling interval for the geometric mean was 0.766× to 0.780×.
