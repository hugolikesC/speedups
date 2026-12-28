# Complete online application comparisons

Both versions completed 99 of 99 targets with matching labels, inputs and results. Freeze `8b044c8c3ae2307a2cb4bee14b7eb51c315d9199f71ee0108978ef990d9a0191`. Recorded platform Darwin arm64.

Each ratio divides a reference median by the package median on the same job. Above one favors the package. GM weights every seed and application equally. Sums of medians give more weight to long jobs. W/T/L counts strict package wins, ties and losses before rounding. First covers construction through the first reply. Full includes all replies and release. Each median uses ten balanced readings after warmup.

General picks the lowest median of the two simple controls and the prior selected method for each job and cost. All also includes the application-specific Special. These are hindsight comparisons. The seeds repeat an application design. Results apply to these synthetic jobs. See [PLAN.md](PLAN.md).

## TopK

50 of 50 applications, 100 jobs per interpreter. General compares Sort, Heap and AP.

### CPython 3.13.18

| Cost | Method | Sum ms | GM / package | Package W/T/L | Min | Max |
|---|---|---:|---:|---:|---:|---:|
| Full | Sort | 1116.408 | 7.687 | 99/0/1 | 0.731 | 76.600 |
| Full | Heap | 561.932 | 3.915 | 87/0/13 | 0.714 | 29.614 |
| Full | AP | 198.715 | 1.047 | 61/0/39 | 0.733 | 1.824 |
| Full | Special | 161.120 | 0.837 | 22/0/78 | 0.198 | 1.713 |
| Full | TopK | 203.984 | 1.000 | — | 1.000 | 1.000 |
| Full | General | 198.028 | 1.044 | 61/0/39 | 0.714 | 1.824 |
| Full | All | 157.115 | 0.816 | 18/0/82 | 0.198 | 1.713 |
| First | Sort | 31.364 | 1.447 | 91/0/9 | 0.668 | 7.502 |
| First | Heap | 19.913 | 0.927 | 20/0/80 | 0.448 | 1.747 |
| First | AP | 28.317 | 1.309 | 95/0/5 | 0.563 | 2.009 |
| First | Special | 21.416 | 0.921 | 48/0/52 | 0.379 | 2.765 |
| First | TopK | 21.663 | 1.000 | — | 1.000 | 1.000 |
| First | General | 19.759 | 0.918 | 20/0/80 | 0.448 | 1.331 |
| First | All | 17.483 | 0.786 | 11/0/89 | 0.379 | 1.331 |

The lowest full General ratio is 0.714 on M with seed 4019287.

### CPython 3.15.3

| Cost | Method | Sum ms | GM / package | Package W/T/L | Min | Max |
|---|---|---:|---:|---:|---:|---:|
| Full | Sort | 1007.255 | 8.982 | 100/0/0 | 1.075 | 88.435 |
| Full | Heap | 482.040 | 4.350 | 88/0/12 | 0.806 | 27.888 |
| Full | AP | 144.943 | 0.999 | 49/0/51 | 0.703 | 1.397 |
| Full | Special | 127.070 | 0.863 | 31/0/69 | 0.180 | 1.692 |
| Full | TopK | 160.273 | 1.000 | — | 1.000 | 1.000 |
| Full | General | 144.943 | 0.999 | 49/0/51 | 0.703 | 1.397 |
| Full | All | 120.790 | 0.822 | 22/0/78 | 0.180 | 1.319 |
| First | Sort | 27.119 | 1.546 | 92/0/8 | 0.670 | 2.458 |
| First | Heap | 16.810 | 0.951 | 31/0/69 | 0.517 | 1.132 |
| First | AP | 21.963 | 1.239 | 93/0/7 | 0.741 | 1.831 |
| First | Special | 19.030 | 0.988 | 56/0/44 | 0.423 | 1.956 |
| First | TopK | 17.607 | 1.000 | — | 1.000 | 1.000 |
| First | General | 16.706 | 0.945 | 30/0/70 | 0.517 | 1.132 |
| First | All | 14.959 | 0.823 | 17/0/83 | 0.423 | 1.112 |

The lowest full General ratio is 0.703 on BU with seed 7632953.

TopK beats General on all four full comparisons for 18 of 50 applications and All on all four for 6. Each cell below is the full GM over two seeds. Final tally uses All across both seeds and both versions.

| Slot | Application | 3.13 AP | 3.13 General | 3.13 Special | 3.13 All | 3.15 AP | 3.15 General | 3.15 Special | 3.15 All | W/T/L |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [A](A/workload.py) | Deliveries with the greatest forecast delay | 1.352 | 1.352 | 0.729 | 0.729 | 1.185 | 1.185 | 0.836 | 0.836 | 0/0/4 |
| [C](C/workload.py) | Grocery shelf replenishment board | 1.214 | 1.214 | 0.705 | 0.705 | 1.161 | 1.161 | 0.696 | 0.696 | 0/0/4 |
| [E](E/workload.py) | Cycling cup club standings during a scoring round | 1.177 | 1.177 | 0.560 | 0.560 | 1.158 | 1.158 | 0.544 | 0.544 | 0/0/4 |
| [G](G/workload.py) | Archive volumes by pages awaiting rescan | 1.319 | 1.319 | 0.784 | 0.784 | 1.256 | 1.256 | 0.976 | 0.976 | 0/0/4 |
| [I](I/workload.py) | Building maintenance handover shortlist | 1.249 | 1.249 | 0.537 | 0.537 | 1.194 | 1.194 | 0.565 | 0.565 | 0/0/4 |
| [K](K/workload.py) | Equipment rental staging list | 1.084 | 1.084 | 0.995 | 0.995 | 1.070 | 1.070 | 1.219 | 1.070 | 3/0/1 |
| [M](M/workload.py) | Printer support article suggestions | 0.878 | 0.810 | 0.570 | 0.570 | 0.806 | 0.806 | 0.599 | 0.599 | 0/0/4 |
| [O](O/workload.py) | Tightest connections at transit interchanges | 0.912 | 0.912 | 0.934 | 0.817 | 1.097 | 1.097 | 0.827 | 0.827 | 0/0/4 |
| [Q](Q/workload.py) | High-ink pages for catalog proofs | 0.765 | 0.738 | 0.616 | 0.616 | 0.774 | 0.774 | 0.783 | 0.774 | 0/0/4 |
| [S](S/workload.py) | Photo library square cover shortlist | 1.092 | 1.092 | 0.801 | 0.801 | 1.139 | 1.139 | 0.858 | 0.858 | 0/0/4 |
| [U](U/workload.py) | Carton label press dispatch | 1.426 | 1.426 | 1.374 | 1.374 | 0.969 | 0.969 | 0.887 | 0.887 | 2/0/2 |
| [W](W/workload.py) | Delivery stops at risk of missing receiving deadlines | 0.943 | 0.943 | 0.940 | 0.856 | 0.962 | 0.962 | 0.860 | 0.860 | 0/0/4 |
| [Y](Y/workload.py) | Retail shelf refill list after sales and counts | 0.977 | 0.977 | 1.022 | 0.977 | 0.894 | 0.894 | 1.091 | 0.894 | 0/0/4 |
| [AA](AA/workload.py) | Cycling team distance standings | 0.968 | 0.968 | 0.838 | 0.838 | 0.845 | 0.845 | 0.796 | 0.796 | 0/0/4 |
| [AC](AC/workload.py) | Scanned manual OCR correction queue | 0.996 | 0.996 | 1.010 | 0.996 | 0.917 | 0.917 | 1.172 | 0.917 | 1/0/3 |
| [AE](AE/workload.py) | Floor refinishing priorities across office buildings | 1.052 | 1.052 | 0.826 | 0.826 | 0.910 | 0.910 | 0.779 | 0.779 | 0/0/4 |
| [AG](AG/workload.py) | Rental reservations to prepare next | 0.966 | 0.966 | 0.900 | 0.900 | 0.898 | 0.898 | 0.976 | 0.898 | 1/0/3 |
| [AI](AI/workload.py) | Customer support queue polling | 1.305 | 1.305 | 0.974 | 0.974 | 1.260 | 1.260 | 1.033 | 1.033 | 2/0/2 |
| [AK](AK/workload.py) | Transit delay board with repeated polls | 1.091 | 1.091 | 1.114 | 1.091 | 1.105 | 1.105 | 1.238 | 1.105 | 4/0/0 |
| [AM](AM/workload.py) | Print catalogue text overflow | 1.193 | 1.193 | 0.935 | 0.935 | 1.107 | 1.107 | 1.094 | 1.090 | 2/0/2 |
| [AO](AO/workload.py) | Photo library star rating polls | 1.071 | 1.071 | 0.851 | 0.851 | 1.010 | 1.010 | 0.860 | 0.860 | 0/0/4 |
| [AQ](AQ/workload.py) | Factory work order dispatch board | 1.301 | 1.301 | 1.064 | 1.064 | 1.268 | 1.268 | 1.139 | 1.139 | 4/0/0 |
| [AS](AS/workload.py) | Delivery exceptions across five dispatch days | 1.002 | 1.002 | 0.881 | 0.881 | 0.845 | 0.845 | 0.855 | 0.845 | 0/0/4 |
| [AU](AU/workload.py) | Store refill priorities across daily stock updates | 0.906 | 0.906 | 1.013 | 0.906 | 0.861 | 0.861 | 1.117 | 0.861 | 0/0/4 |
| [AW](AW/workload.py) | Golf qualifying cut | 1.337 | 1.337 | 1.142 | 1.142 | 1.379 | 1.379 | 1.223 | 1.223 | 4/0/0 |
| [AY](AY/workload.py) | Latest editions in a manual archive | 1.139 | 1.139 | 1.330 | 1.139 | 1.128 | 1.128 | 1.473 | 1.128 | 4/0/0 |
| [BA](BA/workload.py) | Daily floor finish maintenance board | 1.027 | 1.027 | 1.017 | 1.017 | 1.015 | 1.015 | 1.101 | 1.015 | 3/0/1 |
| [BC](BC/workload.py) | Tool rental pickup queue | 1.104 | 1.104 | 0.203 | 0.203 | 1.002 | 1.002 | 0.192 | 0.192 | 0/0/4 |
| [BE](BE/workload.py) | Customer support topics by unresolved ticket count | 1.179 | 1.179 | 0.876 | 0.876 | 1.119 | 1.119 | 0.897 | 0.897 | 1/0/3 |
| [BG](BG/workload.py) | Most viewed upcoming transit departures | 1.233 | 1.233 | 0.877 | 0.877 | 1.327 | 1.327 | 0.909 | 0.909 | 0/0/4 |
| [BI](BI/workload.py) | Book reprint shortlist | 1.240 | 1.240 | 1.372 | 1.240 | 1.309 | 1.309 | 1.530 | 1.309 | 4/0/0 |
| [BK](BK/workload.py) | Popular photo keywords while browsing contact sheets | 1.157 | 1.157 | 0.654 | 0.654 | 1.121 | 1.121 | 0.626 | 0.626 | 0/0/4 |
| [BM](BM/workload.py) | Component replenishment dispatch board | 1.025 | 1.025 | 0.850 | 0.850 | 1.039 | 1.039 | 0.893 | 0.893 | 0/0/4 |
| [BO](BO/workload.py) | Delivery rounds ranked by forecast lateness | 0.921 | 0.921 | 0.724 | 0.724 | 0.841 | 0.841 | 0.684 | 0.684 | 0/0/4 |
| [BQ](BQ/workload.py) | Grocery shelf replenishment rounds | 0.949 | 0.913 | 0.656 | 0.656 | 0.836 | 0.836 | 0.614 | 0.614 | 0/0/4 |
| [BS](BS/workload.py) | Latest archery end standings | 0.992 | 0.992 | 0.746 | 0.746 | 0.952 | 0.952 | 0.729 | 0.729 | 0/0/4 |
| [BU](BU/workload.py) | Document archive - changing manual searches | 0.858 | 0.858 | 0.690 | 0.690 | 0.705 | 0.705 | 0.702 | 0.702 | 0/0/4 |
| [BW](BW/workload.py) | Room finish maintenance after checkout | 0.902 | 0.902 | 0.617 | 0.617 | 0.789 | 0.789 | 0.575 | 0.575 | 0/0/4 |
| [BY](BY/workload.py) | Rental reservation preparation queue | 0.869 | 0.869 | 0.581 | 0.581 | 0.794 | 0.794 | 0.555 | 0.555 | 0/0/4 |
| [CA](CA/workload.py) | Customer support tickets during a queue handover | 0.983 | 0.983 | 0.843 | 0.843 | 0.983 | 0.983 | 0.902 | 0.902 | 0/0/4 |
| [CC](CC/workload.py) | Transit dispatch by excess headway | 1.020 | 1.020 | 0.923 | 0.923 | 1.035 | 1.035 | 0.970 | 0.970 | 0/0/4 |
| [CE](CE/workload.py) | Publisher stock deficit review | 0.976 | 0.976 | 0.887 | 0.887 | 1.018 | 1.018 | 1.018 | 1.013 | 1/0/3 |
| [CG](CG/workload.py) | Catalog photo shortlist during metadata review | 1.043 | 1.043 | 1.431 | 1.043 | 1.092 | 1.092 | 1.661 | 1.092 | 4/0/0 |
| [CI](CI/workload.py) | Factory work orders by forecast lateness | 0.974 | 0.974 | 0.944 | 0.944 | 0.975 | 0.975 | 0.978 | 0.973 | 0/0/4 |
| [CK](CK/workload.py) | Delivery dispatch by predicted lateness | 1.047 | 1.047 | 0.906 | 0.906 | 1.012 | 1.012 | 0.934 | 0.934 | 0/0/4 |
| [CM](CM/workload.py) | Shelf replenishment across a trading day | 0.927 | 0.927 | 1.180 | 0.927 | 0.928 | 0.928 | 1.482 | 0.928 | 0/0/4 |
| [CO](CO/workload.py) | Archery qualification standings across venues | 0.867 | 0.867 | 0.789 | 0.789 | 0.831 | 0.831 | 0.698 | 0.698 | 0/0/4 |
| [CQ](CQ/workload.py) | Popular documents in a catalog archive | 1.029 | 1.029 | 0.833 | 0.833 | 0.922 | 0.922 | 0.784 | 0.784 | 0/0/4 |
| [CS](CS/workload.py) | Office lighting maintenance board | 0.933 | 0.933 | 0.775 | 0.775 | 0.804 | 0.804 | 0.708 | 0.708 | 0/0/4 |
| [CU](CU/workload.py) | Equipment rental reservation staging board | 0.911 | 0.911 | 0.769 | 0.769 | 0.914 | 0.914 | 0.837 | 0.816 | 0/0/4 |

## SnapshotReducer

49 of 49 applications, 98 jobs per interpreter. General compares Whole, Positional and V.

### CPython 3.13.18

| Cost | Method | Sum ms | GM / package | Package W/T/L | Min | Max |
|---|---|---:|---:|---:|---:|---:|
| Full | Whole | 315.147 | 1.512 | 62/0/36 | 0.075 | 19.992 |
| Full | Positional | 196.536 | 0.943 | 47/0/51 | 0.324 | 5.673 |
| Full | V | 199.432 | 1.217 | 52/0/46 | 0.427 | 42.597 |
| Full | Special | 94.727 | 0.507 | 3/0/95 | 0.076 | 1.522 |
| Full | SnapshotReducer | 191.571 | 1.000 | — | 1.000 | 1.000 |
| Full | General | 144.386 | 0.748 | 10/0/88 | 0.075 | 2.203 |
| Full | All | 93.043 | 0.495 | 0/0/98 | 0.075 | 0.954 |
| First | Whole | 7.910 | 0.788 | 12/0/86 | 0.344 | 1.347 |
| First | Positional | 9.052 | 1.067 | 64/1/33 | 0.558 | 6.533 |
| First | V | 11.083 | 1.313 | 69/0/29 | 0.485 | 16.670 |
| First | Special | 7.609 | 0.815 | 31/0/67 | 0.235 | 1.388 |
| First | SnapshotReducer | 8.091 | 1.000 | — | 1.000 | 1.000 |
| First | General | 7.846 | 0.785 | 10/0/88 | 0.344 | 1.347 |
| First | All | 6.827 | 0.718 | 7/0/91 | 0.235 | 1.033 |

The lowest full General ratio is 0.075 on T with seed 4019287.

### CPython 3.15.3

| Cost | Method | Sum ms | GM / package | Package W/T/L | Min | Max |
|---|---|---:|---:|---:|---:|---:|
| Full | Whole | 291.397 | 1.514 | 60/0/38 | 0.108 | 21.348 |
| Full | Positional | 179.962 | 0.944 | 48/1/49 | 0.328 | 5.613 |
| Full | V | 184.836 | 1.236 | 53/0/45 | 0.425 | 17.838 |
| Full | Special | 85.098 | 0.489 | 4/0/94 | 0.106 | 1.553 |
| Full | SnapshotReducer | 179.385 | 1.000 | — | 1.000 | 1.000 |
| Full | General | 134.341 | 0.749 | 8/0/90 | 0.108 | 2.318 |
| Full | All | 84.174 | 0.478 | 0/0/98 | 0.106 | 0.989 |
| First | Whole | 6.681 | 0.792 | 10/0/88 | 0.275 | 1.107 |
| First | Positional | 7.477 | 1.068 | 63/0/35 | 0.419 | 10.527 |
| First | V | 9.217 | 1.323 | 69/0/29 | 0.399 | 24.690 |
| First | Special | 6.655 | 0.793 | 36/0/62 | 0.113 | 1.352 |
| First | SnapshotReducer | 6.841 | 1.000 | — | 1.000 | 1.000 |
| First | General | 6.676 | 0.790 | 10/0/88 | 0.275 | 1.052 |
| First | All | 6.079 | 0.707 | 7/0/91 | 0.113 | 1.052 |

The lowest full General ratio is 0.108 on T with seed 4019287.

SnapshotReducer beats General on all four full comparisons for 2 of 49 applications and All on all four for 0. Each cell below is the full GM over two seeds. Final tally uses All across both seeds and both versions.

| Slot | Application | 3.13 V | 3.13 General | 3.13 Special | 3.13 All | 3.15 V | 3.15 General | 3.15 Special | 3.15 All | W/T/L |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [B](B/workload.py) | Support case totals and first escalation | 0.652 | 0.652 | 0.639 | 0.632 | 0.627 | 0.627 | 0.620 | 0.619 | 0/0/4 |
| [D](D/workload.py) | Departure status totals and cancellation locations | 0.556 | 0.536 | 0.435 | 0.435 | 0.560 | 0.541 | 0.433 | 0.433 | 0/0/4 |
| [F](F/workload.py) | Ink coverage in revised CMYK swatch proofs | 1.140 | 0.581 | 0.387 | 0.387 | 1.106 | 0.566 | 0.395 | 0.395 | 0/0/4 |
| [H](H/workload.py) | Photo catalogue review totals | 0.650 | 0.650 | 0.727 | 0.650 | 0.655 | 0.655 | 0.684 | 0.655 | 0/0/4 |
| [J](J/workload.py) | Factory work order status board | 0.594 | 0.594 | 0.357 | 0.357 | 0.669 | 0.669 | 0.357 | 0.357 | 0/0/4 |
| [L](L/workload.py) | Held parcels across loading manifests | 2.366 | 0.881 | 0.817 | 0.817 | 2.766 | 0.886 | 0.797 | 0.797 | 0/0/4 |
| [N](N/workload.py) | Shelf replenishment by route | 2.407 | 1.064 | 0.929 | 0.905 | 2.111 | 0.956 | 0.946 | 0.946 | 0/0/4 |
| [P](P/workload.py) | Free throw totals and longest streak over two weeks | 1.019 | 0.932 | 0.298 | 0.298 | 1.074 | 0.990 | 0.118 | 0.118 | 0/0/4 |
| [R](R/workload.py) | First and last title spans in archive pages | 28.636 | 0.481 | 0.480 | 0.472 | 16.056 | 0.525 | 0.531 | 0.525 | 0/0/4 |
| [T](T/workload.py) | First open maintenance orders by trade | 9.609 | 0.186 | 0.195 | 0.186 | 10.308 | 0.214 | 0.214 | 0.212 | 0/0/4 |
| [V](V/workload.py) | Three and seven day campervan reservations | 2.100 | 0.748 | 0.751 | 0.694 | 2.227 | 0.905 | 0.908 | 0.905 | 0/0/4 |
| [X](X/workload.py) | Customer support queue status counts | 0.719 | 0.575 | 0.393 | 0.393 | 0.694 | 0.568 | 0.384 | 0.384 | 0/0/4 |
| [Z](Z/workload.py) | Bus departure seat shortfalls | 0.429 | 0.429 | 0.275 | 0.275 | 0.431 | 0.431 | 0.279 | 0.279 | 0/0/4 |
| [AB](AB/workload.py) | CMYK ink totals for catalog proof revisions | 0.671 | 0.327 | 0.261 | 0.261 | 0.664 | 0.330 | 0.261 | 0.261 | 0/0/4 |
| [AD](AD/workload.py) | Photo library pixels and portrait count | 0.836 | 0.836 | 0.364 | 0.364 | 0.838 | 0.838 | 0.358 | 0.358 | 0/0/4 |
| [AF](AF/workload.py) | Remaining work by factory station | 0.742 | 0.560 | 0.379 | 0.379 | 0.729 | 0.495 | 0.347 | 0.347 | 0/0/4 |
| [AH](AH/workload.py) | Outbound depot manifest totals | 1.112 | 0.912 | 0.472 | 0.472 | 1.098 | 0.914 | 0.485 | 0.485 | 0/0/4 |
| [AJ](AJ/workload.py) | Shelf replenishment polls | 0.804 | 0.804 | 0.561 | 0.561 | 0.797 | 0.797 | 0.570 | 0.570 | 0/0/4 |
| [AL](AL/workload.py) | Live volleyball attack statistics | 1.355 | 1.189 | 0.636 | 0.636 | 1.395 | 1.194 | 0.642 | 0.642 | 0/0/4 |
| [AN](AN/workload.py) | OCR archive page lengths under repeated polling | 1.253 | 0.822 | 0.332 | 0.332 | 1.221 | 0.857 | 0.331 | 0.331 | 0/0/4 |
| [AP](AP/workload.py) | Building maintenance activity log | 2.589 | 2.017 | 0.924 | 0.924 | 2.599 | 2.111 | 0.965 | 0.965 | 0/0/4 |
| [AR](AR/workload.py) | Weekly rental openings across a campervan fleet | 0.720 | 0.720 | 1.384 | 0.720 | 0.709 | 0.709 | 1.409 | 0.709 | 0/0/4 |
| [AT](AT/workload.py) | Support desk outcomes during shift handovers | 0.919 | 0.919 | 0.606 | 0.606 | 1.077 | 1.005 | 0.553 | 0.553 | 0/0/4 |
| [AV](AV/workload.py) | Transit service revisions at opening and closing | 0.960 | 0.960 | 0.505 | 0.505 | 0.937 | 0.937 | 0.495 | 0.495 | 0/0/4 |
| [AX](AX/workload.py) | Preflight for a new releases catalog | 0.980 | 0.599 | 0.331 | 0.331 | 0.980 | 0.634 | 0.336 | 0.336 | 0/0/4 |
| [AZ](AZ/workload.py) | Photo library review by capture day | 0.719 | 0.719 | 0.387 | 0.387 | 0.727 | 0.619 | 0.324 | 0.324 | 0/0/4 |
| [BB](BB/workload.py) | Factory work order release board | 0.707 | 0.707 | 0.627 | 0.627 | 0.693 | 0.693 | 0.640 | 0.640 | 0/0/4 |
| [BD](BD/workload.py) | Active grocery deliveries and tote demand | 0.959 | 0.959 | 0.646 | 0.646 | 0.943 | 0.943 | 0.581 | 0.581 | 0/0/4 |
| [BF](BF/workload.py) | Store shelf availability and refill counts | 1.452 | 0.662 | 0.456 | 0.456 | 1.556 | 0.659 | 0.458 | 0.458 | 0/0/4 |
| [BH](BH/workload.py) | Basketball possession time and distance | 0.786 | 0.786 | 0.845 | 0.786 | 0.775 | 0.775 | 0.764 | 0.747 | 0/0/4 |
| [BJ](BJ/workload.py) | Document archive binder edition changes | 1.043 | 0.665 | 0.275 | 0.273 | 1.019 | 0.660 | 0.280 | 0.276 | 0/0/4 |
| [BL](BL/workload.py) | Building maintenance requests by service point | 1.092 | 1.092 | 0.437 | 0.437 | 1.058 | 1.058 | 0.432 | 0.432 | 0/0/4 |
| [BN](BN/workload.py) | Active equipment reservations at a rental desk | 1.161 | 0.691 | 0.468 | 0.468 | 1.163 | 0.711 | 0.494 | 0.494 | 0/0/4 |
| [BP](BP/workload.py) | Customer support queue status across changing departments | 1.404 | 0.968 | 0.312 | 0.312 | 1.459 | 0.962 | 0.323 | 0.323 | 0/0/4 |
| [BR](BR/workload.py) | Late stop streaks on transit departure boards | 1.706 | 0.958 | 0.604 | 0.604 | 1.906 | 0.950 | 0.442 | 0.442 | 0/0/4 |
| [BT](BT/workload.py) | Paper catalogue proof pagination | 2.707 | 0.759 | 0.557 | 0.557 | 3.324 | 0.691 | 0.396 | 0.396 | 0/0/4 |
| [BV](BV/workload.py) | Photo library ratings and color labels | 1.548 | 0.996 | 0.704 | 0.704 | 2.650 | 0.899 | 0.681 | 0.681 | 0/0/4 |
| [BX](BX/workload.py) | Carton line work orders and guide changes | 1.738 | 0.849 | 0.820 | 0.820 | 1.721 | 0.852 | 0.818 | 0.818 | 0/0/4 |
| [BZ](BZ/workload.py) | Delivery crate rack planning | 0.769 | 0.769 | 0.407 | 0.407 | 0.740 | 0.740 | 0.383 | 0.383 | 0/0/4 |
| [CB](CB/workload.py) | Retail shelf shortfalls by replenishment priority | 2.172 | 0.944 | 0.296 | 0.296 | 2.206 | 0.948 | 0.295 | 0.295 | 0/0/4 |
| [CD](CD/workload.py) | Live golf leaderboard hole statistics | 2.366 | 0.982 | 0.854 | 0.854 | 2.763 | 0.970 | 1.111 | 0.970 | 0/0/4 |
| [CF](CF/workload.py) | Archive digitization queue audit | 0.984 | 0.958 | 0.918 | 0.918 | 1.038 | 0.991 | 0.938 | 0.938 | 0/0/4 |
| [CH](CH/workload.py) | Building maintenance route priority inversions | 1.027 | 0.587 | 0.673 | 0.587 | 1.023 | 0.535 | 0.626 | 0.535 | 0/0/4 |
| [CJ](CJ/workload.py) | Equipment rental priority queue audit | 1.491 | 0.529 | 0.346 | 0.346 | 1.516 | 0.553 | 0.246 | 0.246 | 0/0/4 |
| [CL](CL/workload.py) | Customer support response turns | 1.004 | 0.963 | 0.725 | 0.725 | 0.957 | 0.947 | 0.729 | 0.729 | 0/0/4 |
| [CN](CN/workload.py) | Platform passenger balance across service shifts | 1.743 | 0.798 | 0.478 | 0.478 | 1.681 | 0.819 | 0.491 | 0.491 | 0/0/4 |
| [CP](CP/workload.py) | Catalog proof spacing and glyph checks | 0.750 | 0.750 | 0.513 | 0.513 | 0.744 | 0.744 | 0.506 | 0.506 | 0/0/4 |
| [CR](CR/workload.py) | Photo export metadata preflight | 1.138 | 0.961 | 0.618 | 0.618 | 1.146 | 0.976 | 0.627 | 0.627 | 0/0/4 |
| [CT](CT/workload.py) | Factory work orders across three shifts | 0.790 | 0.790 | 0.559 | 0.559 | 0.813 | 0.813 | 0.586 | 0.586 | 0/0/4 |

## Missing or invalid evidence

All slots have complete paired evidence.
