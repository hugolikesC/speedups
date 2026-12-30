# Partial ranking by key prefix

[Plan](PLAN.md) · [Frozen orders and schedules](jobs.json) · [3.13 calls](py313.json) · [3.15 calls](py315.json)

**Fanout met the combined target.** A pass requires 1.10× against the fastest single control on each build across the five intermediate limits at three input sizes in all 24 applications.

Every one of 72,576 timed calls returned the required original rows in order. Time in milliseconds sums per-job medians of twelve calls. Inputs and methods were ready in memory. The output tuple is included. Import, setup and launch are excluded. Each row chooses its own best fixed control. The ratio divides that control’s time by Fanout’s time. Wins count jobs where Fanout was faster than that control. Only the first row of each build decides the result.

## CPython 3.13.18

| Group | Automatic | Columns | Getters | Sort | Width | Fanout | Best | Ratio | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Combined | 245.54134 | 335.64388 | 213.60905 | 544.18438 | 264.18529 | 187.62604 | Getters | 1.1385× | 302/360 |
| int | 49.81960 | 47.03578 | 47.63944 | 158.14231 | 42.43679 | 42.23469 | Width | 1.0048× | 83/120 |
| str | 85.23135 | 119.47241 | 75.97414 | 190.78323 | 113.51086 | 74.09173 | Getters | 1.0254× | 87/120 |
| bytes | 110.49038 | 169.13569 | 89.99547 | 195.25884 | 108.23765 | 71.29962 | Getters | 1.2622× | 114/120 |
| 1,024 rows | 18.36238 | 23.41675 | 16.93441 | 35.00906 | 19.17987 | 14.59493 | Getters | 1.1603× | 97/120 |
| 4,096 rows | 74.71583 | 100.92908 | 65.88623 | 164.62852 | 80.26577 | 57.65167 | Getters | 1.1428× | 103/120 |
| 8,192 rows | 152.46313 | 211.29804 | 130.78842 | 344.54679 | 164.73965 | 115.37944 | Getters | 1.1336× | 102/120 |
| Limit 16 | 32.18113 | 31.95575 | 36.49590 | 107.88379 | 30.62548 | 30.44869 | Width | 1.0058× | 56/72 |
| Limit 65 | 34.33284 | 34.16527 | 36.80335 | 108.19092 | 47.80096 | 31.35629 | Columns | 1.0896× | 49/72 |
| Limit 1/8 | 50.20969 | 49.99761 | 38.53517 | 108.56527 | 49.37148 | 33.27861 | Getters | 1.1580× | 65/72 |
| Limit 1/4 | 63.25002 | 63.02917 | 40.84617 | 108.70825 | 51.23175 | 35.48289 | Getters | 1.1512× | 64/72 |
| Limit 1/2 | 46.37004 | 92.30269 | 46.12860 | 109.61354 | 55.94956 | 41.26433 | Getters | 1.1179× | 55/72 |
| Limit 3/4 | 51.37875 | 96.14915 | 51.29577 | 109.10639 | 59.83154 | 46.24392 | Getters | 1.1092× | 55/72 |
| Limit All | 55.99923 | 100.36150 | 55.88841 | 108.95065 | 63.79700 | 51.11013 | Getters | 1.0935× | 52/72 |

### Each application across sizes and intermediate limits

| Case | Primary | Best | Best ms | Fanout ms | Ratio | Wins |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| lifts · Lift diagnostics by controller cycle and event code | int | Width | 0.91635 | 0.89694 | 1.0216× | 13/15 |
| tides · Harbour tide residuals by signed millimetres and gauge code | int | Width | 2.04802 | 2.02940 | 1.0092× | 12/15 |
| bowling · Tenpin standings by descending three-game total and team number | int | Getters | 6.25511 | 6.31348 | 0.9908× | 10/15 |
| cells · Battery cell tests by capacity shortfall and production batch | int | Width | 8.15650 | 8.15248 | 1.0005× | 11/15 |
| optics · Lens bench results by focus spread and coating | int | Width | 14.53273 | 14.37804 | 1.0108× | 11/15 |
| roasting · Coffee roasting trials by lot and highest trimmed panel score | int | Getters | 6.16913 | 6.24608 | 0.9877× | 6/15 |
| silos · Grain samples by silo number and moisture in basis points | int | Width | 2.34252 | 2.33769 | 1.0021× | 10/15 |
| bottling · Bottling checks by filling head and deviation from target volume | int | Width | 1.88175 | 1.88058 | 1.0006× | 8/15 |
| billboards · Digital billboard schedule by quarter-hour slot and screen address | str | Width | 1.06923 | 0.98390 | 1.0867× | 10/15 |
| alloys · Steel coils by alloy designation and strip thickness | str | Getters | 1.99494 | 1.25917 | 1.5843× | 14/15 |
| auctions · Auction photographs by catalogue lot and image number | str | Automatic | 13.03575 | 12.90585 | 1.0101× | 9/15 |
| rooms · Hotel room inspections by normalized wing and room then week | str | Getters | 17.88296 | 17.09190 | 1.0463× | 12/15 |
| issues · Software issue backlog by normalized component path and priority | str | Getters | 29.81240 | 32.45237 | 0.9187× | 0/15 |
| water · Reservoir inventory by district and whole days of supply | str | Getters | 2.69567 | 2.24771 | 1.1993× | 11/15 |
| solar · Solar array checks by combiner and total recorded output | str | Getters | 4.60514 | 3.88392 | 1.1857× | 11/15 |
| cache · Content cache report by region and most transfer bytes saved | str | Getters | 3.86410 | 3.26692 | 1.1828× | 15/15 |
| wafers · Wafer probe results by fabrication lot and die position | bytes | Width | 1.05321 | 0.74348 | 1.4166× | 15/15 |
| rail · Rail station departure archive by packed minute and platform | bytes | Width | 0.72652 | 1.68608 | 0.4309× | 0/15 |
| bridge · Bridge deal index by four suit lengths and board number | bytes | Getters | 46.66665 | 46.20644 | 1.0100× | 12/15 |
| barcodes · Retail scanner catalogue by packed decimal item code and pack size | bytes | Getters | 10.37292 | 7.04142 | 1.4731× | 15/15 |
| fibre · Fibre splices by exchange, cabinet and tray, then strand | bytes | Automatic | 13.01752 | 6.97638 | 1.8659× | 15/15 |
| seismic · Seismic archive by channel and number of missing sample windows | bytes | Getters | 3.75102 | 2.29142 | 1.6370× | 15/15 |
| swimming · Swimming heats by event code and total split time | bytes | Getters | 3.82640 | 3.19035 | 1.1994× | 12/15 |
| cad · CAD drawing inventory by binary layer ID and bounding box area | bytes | Getters | 3.57752 | 3.16406 | 1.1307× | 15/15 |

## CPython 3.15.3

| Group | Automatic | Columns | Getters | Sort | Width | Fanout | Best | Ratio | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Combined | 258.06736 | 355.89027 | 229.18144 | 548.88947 | 272.37840 | 195.78533 | Getters | 1.1706× | 302/360 |
| int | 45.80552 | 43.23919 | 44.31923 | 153.59688 | 39.21639 | 39.13391 | Width | 1.0021× | 59/120 |
| str | 88.38048 | 121.74023 | 80.82450 | 193.53257 | 117.21521 | 77.67377 | Getters | 1.0406× | 90/120 |
| bytes | 123.88136 | 190.91085 | 104.03771 | 201.76003 | 115.94679 | 78.97764 | Getters | 1.3173× | 116/120 |
| 1,024 rows | 19.12252 | 24.35759 | 18.22466 | 36.36426 | 19.47461 | 14.97454 | Getters | 1.2170× | 99/120 |
| 4,096 rows | 78.62365 | 106.97552 | 70.81195 | 165.07086 | 82.73792 | 60.22058 | Getters | 1.1759× | 102/120 |
| 8,192 rows | 160.32119 | 224.55716 | 140.14483 | 347.45436 | 170.16587 | 120.59021 | Getters | 1.1622× | 101/120 |
| Limit 16 | 35.10217 | 34.99396 | 40.07777 | 110.17509 | 33.07785 | 33.09736 | Width | 0.9994× | 55/72 |
| Limit 65 | 36.81671 | 36.73244 | 40.29923 | 109.34365 | 49.86135 | 33.38123 | Columns | 1.1004× | 45/72 |
| Limit 1/8 | 52.91757 | 52.80910 | 41.82721 | 109.77869 | 51.32600 | 35.18790 | Getters | 1.1887× | 63/72 |
| Limit 1/4 | 66.46654 | 66.38711 | 44.03554 | 109.57446 | 53.05381 | 37.32148 | Getters | 1.1799× | 63/72 |
| Limit 1/2 | 48.46169 | 98.28369 | 49.12825 | 110.39011 | 57.25725 | 42.53175 | Automatic | 1.1394× | 60/72 |
| Limit 3/4 | 53.40485 | 101.67794 | 53.89121 | 109.80256 | 60.87998 | 47.36298 | Automatic | 1.1276× | 54/72 |
| Limit All | 57.72548 | 105.15948 | 58.13250 | 109.53959 | 64.48011 | 52.02781 | Automatic | 1.1095× | 54/72 |

### Each application across sizes and intermediate limits

| Case | Primary | Best | Best ms | Fanout ms | Ratio | Wins |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| lifts · Lift diagnostics by controller cycle and event code | int | Width | 0.80787 | 0.77038 | 1.0487× | 15/15 |
| tides · Harbour tide residuals by signed millimetres and gauge code | int | Width | 2.02756 | 2.01296 | 1.0073× | 8/15 |
| bowling · Tenpin standings by descending three-game total and team number | int | Getters | 5.64777 | 5.70952 | 0.9892× | 9/15 |
| cells · Battery cell tests by capacity shortfall and production batch | int | Width | 7.69546 | 7.73161 | 0.9953× | 5/15 |
| optics · Lens bench results by focus spread and coating | int | Width | 13.03719 | 12.95273 | 1.0065× | 7/15 |
| roasting · Coffee roasting trials by lot and highest trimmed panel score | int | Getters | 5.34304 | 5.60773 | 0.9528× | 3/15 |
| silos · Grain samples by silo number and moisture in basis points | int | Width | 2.40242 | 2.40387 | 0.9994× | 10/15 |
| bottling · Bottling checks by filling head and deviation from target volume | int | Width | 1.94208 | 1.94512 | 0.9984× | 4/15 |
| billboards · Digital billboard schedule by quarter-hour slot and screen address | str | Width | 1.08215 | 0.93908 | 1.1523× | 11/15 |
| alloys · Steel coils by alloy designation and strip thickness | str | Getters | 2.04106 | 1.33612 | 1.5276× | 14/15 |
| auctions · Auction photographs by catalogue lot and image number | str | Automatic | 14.31008 | 14.12058 | 1.0134× | 10/15 |
| rooms · Hotel room inspections by normalized wing and room then week | str | Automatic | 19.45419 | 17.82269 | 1.0915× | 10/15 |
| issues · Software issue backlog by normalized component path and priority | str | Getters | 32.26831 | 35.12677 | 0.9186× | 0/15 |
| water · Reservoir inventory by district and whole days of supply | str | Getters | 2.85233 | 2.28240 | 1.2497× | 12/15 |
| solar · Solar array checks by combiner and total recorded output | str | Getters | 3.78877 | 3.07921 | 1.2304× | 12/15 |
| cache · Content cache report by region and most transfer bytes saved | str | Getters | 3.58077 | 2.96692 | 1.2069× | 15/15 |
| wafers · Wafer probe results by fabrication lot and die position | bytes | Width | 1.06833 | 0.74532 | 1.4334× | 15/15 |
| rail · Rail station departure archive by packed minute and platform | bytes | Width | 0.77094 | 1.75262 | 0.4399× | 0/15 |
| bridge · Bridge deal index by four suit lengths and board number | bytes | Getters | 52.75758 | 51.95029 | 1.0155× | 15/15 |
| barcodes · Retail scanner catalogue by packed decimal item code and pack size | bytes | Getters | 12.59308 | 7.61660 | 1.6534× | 15/15 |
| fibre · Fibre splices by exchange, cabinet and tray, then strand | bytes | Automatic | 15.83473 | 8.66960 | 1.8265× | 15/15 |
| seismic · Seismic archive by channel and number of missing sample windows | bytes | Getters | 3.74523 | 2.33365 | 1.6049× | 15/15 |
| swimming · Swimming heats by event code and total split time | bytes | Getters | 3.79512 | 3.18310 | 1.1923× | 13/15 |
| cad · CAD drawing inventory by binary layer ID and bounding box area | bytes | Getters | 3.11902 | 2.72646 | 1.1440× | 13/15 |

The diagnostic limits of 16 and all rows do not contribute to the combined, size, type or application rows. Neither diagnostic can change the decision. The two builds use one computer.
