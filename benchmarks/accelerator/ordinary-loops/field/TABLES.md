# Everyday programs on a first call

Ratios divide the sum of the 24 original medians by the corresponding sum for each alternative. A gain requires at least 1.10× in both passes before rounding for a given version, size and boundary. Each pass has three samples per method per problem. First creates and uses the new wrapper once. Previous creates and uses the 0.36 wrapper. The specialist is separate code for the particular problem.

| Python | Boundary | Size | Method | Pass 1 | Pass 2 | Gain |
| --- | --- | ---: | --- | ---: | ---: | --- |
| 3.13.18 | In memory | 64 | first | 0.1121× | 0.0907× | No |
| 3.13.18 | In memory | 64 | specialist | 1.2687× | 1.1885× | Yes |
| 3.13.18 | In memory | 64 | previous | 0.1423× | 0.1185× | No |
| 3.13.18 | In memory | 100,000 | first | 1.0116× | 1.0151× | No |
| 3.13.18 | In memory | 100,000 | specialist | 2.6322× | 2.7661× | Yes |
| 3.13.18 | In memory | 100,000 | previous | 0.9912× | 1.0300× | No |
| 3.13.18 | Launch, empty | 64 | first | 0.9847× | 0.9528× | No |
| 3.13.18 | Launch, empty | 64 | specialist | 1.0584× | 1.0467× | No |
| 3.13.18 | Launch, empty | 64 | previous | 0.9702× | 0.9761× | No |
| 3.13.18 | Launch, empty | 100,000 | first | 0.9667× | 0.9737× | No |
| 3.13.18 | Launch, empty | 100,000 | specialist | 1.1086× | 1.1178× | Yes |
| 3.13.18 | Launch, empty | 100,000 | previous | 0.9705× | 0.9808× | No |
| 3.13.18 | Launch, prepared | 64 | first | 0.9821× | 0.9852× | No |
| 3.13.18 | Launch, prepared | 64 | specialist | 1.0633× | 1.0939× | No |
| 3.13.18 | Launch, prepared | 64 | previous | 0.9764× | 0.9868× | No |
| 3.13.18 | Launch, prepared | 100,000 | first | 0.9660× | 1.0137× | No |
| 3.13.18 | Launch, prepared | 100,000 | specialist | 1.1470× | 1.2348× | Yes |
| 3.13.18 | Launch, prepared | 100,000 | previous | 0.9788× | 1.0031× | No |
| 3.15.3 | In memory | 64 | first | 0.0866× | 0.0887× | No |
| 3.15.3 | In memory | 64 | specialist | 1.2379× | 1.2439× | Yes |
| 3.15.3 | In memory | 64 | previous | 0.1244× | 0.1151× | No |
| 3.15.3 | In memory | 100,000 | first | 0.9303× | 1.0218× | No |
| 3.15.3 | In memory | 100,000 | specialist | 2.5723× | 2.7879× | Yes |
| 3.15.3 | In memory | 100,000 | previous | 0.8033× | 1.0169× | No |
| 3.15.3 | Launch, empty | 64 | first | 0.9718× | 0.9718× | No |
| 3.15.3 | Launch, empty | 64 | specialist | 1.0647× | 1.0627× | No |
| 3.15.3 | Launch, empty | 64 | previous | 0.9689× | 0.9632× | No |
| 3.15.3 | Launch, empty | 100,000 | first | 0.9650× | 0.9540× | No |
| 3.15.3 | Launch, empty | 100,000 | specialist | 1.1263× | 1.1145× | Yes |
| 3.15.3 | Launch, empty | 100,000 | previous | 0.9660× | 0.9777× | No |
| 3.15.3 | Launch, prepared | 64 | first | 0.9489× | 0.9730× | No |
| 3.15.3 | Launch, prepared | 64 | specialist | 1.1149× | 1.0737× | No |
| 3.15.3 | Launch, prepared | 64 | previous | 0.9705× | 0.9922× | No |
| 3.15.3 | Launch, prepared | 100,000 | first | 1.0105× | 0.9821× | No |
| 3.15.3 | Launch, prepared | 100,000 | specialist | 1.2125× | 1.1860× | Yes |
| 3.15.3 | Launch, prepared | 100,000 | previous | 1.0093× | 0.9807× | No |

## Coverage

The method names come from the actual inputs. Python versions and timing boundaries selected the same paths on identical arguments. The job link opens the ordinary source. The last two columns give the ratio for each pass in the running Python 3.13 interpreter at size 100,000. The logs contain all sizes and both interpreters.

| Job | Size | Previous 1 / 2 | First 1 / 2 | Plain / first | Plain / specialist |
| --- | ---: | --- | --- | ---: | ---: |
| [D](applications/D/workload.py) | 64 | original / original | original / original | — | — |
| [D](applications/D/workload.py) | 100,000 | original / original | original / original | 0.9781× / 1.0162× | 1.2301× / 1.1369× |
| [G](applications/G/workload.py) | 64 | original / original | original / original | — | — |
| [G](applications/G/workload.py) | 100,000 | original / original | original / original | 0.9874× / 0.9979× | 9277.1200× / 7777.5396× |
| [R](applications/R/workload.py) | 64 | original / original | original / original | — | — |
| [R](applications/R/workload.py) | 100,000 | original / original | original / original | 1.0045× / 1.1476× | 1.6182× / 2.4431× |
| [V](applications/V/workload.py) | 64 | original / original | original / original | — | — |
| [V](applications/V/workload.py) | 100,000 | original / original | original / original | 1.0002× / 0.9931× | 7.6118× / 8.9500× |
| [AA](applications/AA/workload.py) | 64 | original / original | original / original | — | — |
| [AA](applications/AA/workload.py) | 100,000 | original / original | original / original | 0.9939× / 1.0029× | 2008.7150× / 4814.9005× |
| [AE](applications/AE/workload.py) | 64 | original / original | original / original | — | — |
| [AE](applications/AE/workload.py) | 100,000 | original / original | original / original | 0.9880× / 0.8541× | 1.1399× / 1.0746× |
| [AM](applications/AM/workload.py) | 64 | original / original | original / original | — | — |
| [AM](applications/AM/workload.py) | 100,000 | original / original | original / original | 1.0038× / 0.9745× | 1.6538× / 1.6913× |
| [AN](applications/AN/workload.py) | 64 | original / original | original / original | — | — |
| [AN](applications/AN/workload.py) | 100,000 | original / original | original / original | 0.9747× / 0.9813× | 3260.4007× / 3713.0000× |
| [AS](applications/AS/workload.py) | 64 | original / original | original / original | — | — |
| [AS](applications/AS/workload.py) | 100,000 | original / original | original / original | 0.9727× / 0.9701× | 1117.4290× / 1601.3825× |
| [AY](applications/AY/workload.py) | 64 | original / original | original / original | — | — |
| [AY](applications/AY/workload.py) | 100,000 | original / original | original / original | 0.9791× / 0.9644× | 180.9869× / 182.8102× |
| [BD](applications/BD/workload.py) | 64 | original / original | original / original | — | — |
| [BD](applications/BD/workload.py) | 100,000 | original / original | original / original | 1.1168× / 1.0792× | 1.8405× / 2.0800× |
| [BH](applications/BH/workload.py) | 64 | original / original | original / original | — | — |
| [BH](applications/BH/workload.py) | 100,000 | original / original | original / original | 1.0088× / 0.9721× | 13.9631× / 13.2631× |
| [BJ](applications/BJ/workload.py) | 64 | original / original | original / original | — | — |
| [BJ](applications/BJ/workload.py) | 100,000 | original / original | original / original | 1.0010× / 0.9609× | 1.3235× / 1.3332× |
| [BO](applications/BO/workload.py) | 64 | original / original | original / original | — | — |
| [BO](applications/BO/workload.py) | 100,000 | original / original | original / original | 0.9954× / 1.0062× | 1.2304× / 2.1536× |
| [BP](applications/BP/workload.py) | 64 | original / original | original / original | — | — |
| [BP](applications/BP/workload.py) | 100,000 | original / original | original / original | 0.9413× / 0.9454× | 1111.7488× / 899.7964× |
| [BQ](applications/BQ/workload.py) | 64 | original / original | original / original | — | — |
| [BQ](applications/BQ/workload.py) | 100,000 | original / original | original / original | 1.0004× / 0.9368× | 1.1347× / 1.1043× |
| [BT](applications/BT/workload.py) | 64 | original / original | original / original | — | — |
| [BT](applications/BT/workload.py) | 100,000 | original / original | original / original | 0.9972× / 0.9592× | 3.3077× / 2.7402× |
| [BU](applications/BU/workload.py) | 64 | original / original | original / original | — | — |
| [BU](applications/BU/workload.py) | 100,000 | original / original | original / original | 0.9992× / 1.0117× | 41.2356× / 38.0552× |
| [BW](applications/BW/workload.py) | 64 | original / original | original / original | — | — |
| [BW](applications/BW/workload.py) | 100,000 | original / original | original / original | 0.9988× / 0.9945× | 1.5341× / 1.4002× |
| [BY](applications/BY/workload.py) | 64 | original / original | original / original | — | — |
| [BY](applications/BY/workload.py) | 100,000 | original / original | original / original | 1.0103× / 0.9812× | 1.4357× / 1.3310× |
| [CI](applications/CI/workload.py) | 64 | original / original | original / original | — | — |
| [CI](applications/CI/workload.py) | 100,000 | original / original | original / original | 0.9918× / 1.0683× | 6109.3141× / 3510.9386× |
| [CJ](applications/CJ/workload.py) | 64 | original / original | original / original | — | — |
| [CJ](applications/CJ/workload.py) | 100,000 | original / original | original / original | 0.9983× / 1.0067× | 1.5475× / 1.6008× |
| [CO](applications/CO/workload.py) | 64 | original / original | original / original | — | — |
| [CO](applications/CO/workload.py) | 100,000 | original / original | original / original | 0.0014× / 0.0010× | 0.7123× / 0.5995× |
| [CR](applications/CR/workload.py) | 64 | original / original | original / original | — | — |
| [CR](applications/CR/workload.py) | 100,000 | original / original | original / original | 0.9952× / 0.9959× | 1.0848× / 1.0967× |

## All costs and losses

Times sum per-job medians in milliseconds. Extra is the change from the ordinary program in microseconds per job. A negative value saves time. W/T/L counts wins, ties and losses against ordinary Python. Minimum is the lowest plain-to-method ratio, with its application code. Declined contains jobs where the new wrapper selected the ordinary function. Empty groups have no entry.

| Python | Pass | Boundary | Size | Set | Jobs | Method | Plain ms | Other ms | Ratio | Extra µs | W/T/L | Minimum |
| --- | ---: | --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| 3.13.18 | 1 | In memory | 64 | All | 24 | first | 0.1597 | 1.4252 | 0.1121× | +52.73 | 2/0/22 | 0.0013× (CO) |
| 3.13.18 | 1 | In memory | 64 | All | 24 | specialist | 0.1597 | 0.1259 | 1.2687× | -1.41 | 17/0/7 | 0.0926× (BO) |
| 3.13.18 | 1 | In memory | 64 | All | 24 | previous | 0.1597 | 1.1224 | 0.1423× | +40.11 | 1/0/23 | 0.0101× (BP) |
| 3.13.18 | 1 | In memory | 64 | Declined | 24 | first | 0.1597 | 1.4252 | 0.1121× | +52.73 | 2/0/22 | 0.0013× (CO) |
| 3.13.18 | 1 | In memory | 64 | Declined | 24 | specialist | 0.1597 | 0.1259 | 1.2687× | -1.41 | 17/0/7 | 0.0926× (BO) |
| 3.13.18 | 1 | In memory | 64 | Declined | 24 | previous | 0.1597 | 1.1224 | 0.1423× | +40.11 | 1/0/23 | 0.0101× (BP) |
| 3.13.18 | 1 | In memory | 100,000 | All | 24 | first | 276.5811 | 273.4077 | 1.0116× | -132.23 | 8/0/16 | 0.0014× (CO) |
| 3.13.18 | 1 | In memory | 100,000 | All | 24 | specialist | 276.5811 | 105.0752 | 2.6322× | -7146.08 | 23/0/1 | 0.7123× (CO) |
| 3.13.18 | 1 | In memory | 100,000 | All | 24 | previous | 276.5811 | 279.0458 | 0.9912× | +102.70 | 10/0/14 | 0.3328× (CO) |
| 3.13.18 | 1 | In memory | 100,000 | Declined | 24 | first | 276.5811 | 273.4077 | 1.0116× | -132.23 | 8/0/16 | 0.0014× (CO) |
| 3.13.18 | 1 | In memory | 100,000 | Declined | 24 | specialist | 276.5811 | 105.0752 | 2.6322× | -7146.08 | 23/0/1 | 0.7123× (CO) |
| 3.13.18 | 1 | In memory | 100,000 | Declined | 24 | previous | 276.5811 | 279.0458 | 0.9912× | +102.70 | 10/0/14 | 0.3328× (CO) |
| 3.13.18 | 1 | Launch, empty | 64 | All | 24 | first | 2251.2584 | 2286.1607 | 0.9847× | +1454.26 | 11/0/13 | 0.8932× (AY) |
| 3.13.18 | 1 | Launch, empty | 64 | All | 24 | specialist | 2251.2584 | 2127.0675 | 1.0584× | -5174.62 | 23/0/1 | 0.8590× (D) |
| 3.13.18 | 1 | Launch, empty | 64 | All | 24 | previous | 2251.2584 | 2320.3462 | 0.9702× | +2878.66 | 6/0/18 | 0.8084× (D) |
| 3.13.18 | 1 | Launch, empty | 64 | Declined | 24 | first | 2251.2584 | 2286.1607 | 0.9847× | +1454.26 | 11/0/13 | 0.8932× (AY) |
| 3.13.18 | 1 | Launch, empty | 64 | Declined | 24 | specialist | 2251.2584 | 2127.0675 | 1.0584× | -5174.62 | 23/0/1 | 0.8590× (D) |
| 3.13.18 | 1 | Launch, empty | 64 | Declined | 24 | previous | 2251.2584 | 2320.3462 | 0.9702× | +2878.66 | 6/0/18 | 0.8084× (D) |
| 3.13.18 | 1 | Launch, empty | 100,000 | All | 24 | first | 2743.0570 | 2837.5178 | 0.9667× | +3935.87 | 7/0/17 | 0.8609× (G) |
| 3.13.18 | 1 | Launch, empty | 100,000 | All | 24 | specialist | 2743.0570 | 2474.3236 | 1.1086× | -11197.23 | 23/0/1 | 0.9845× (BQ) |
| 3.13.18 | 1 | Launch, empty | 100,000 | All | 24 | previous | 2743.0570 | 2826.3477 | 0.9705× | +3470.44 | 4/0/20 | 0.8855× (G) |
| 3.13.18 | 1 | Launch, empty | 100,000 | Declined | 24 | first | 2743.0570 | 2837.5178 | 0.9667× | +3935.87 | 7/0/17 | 0.8609× (G) |
| 3.13.18 | 1 | Launch, empty | 100,000 | Declined | 24 | specialist | 2743.0570 | 2474.3236 | 1.1086× | -11197.23 | 23/0/1 | 0.9845× (BQ) |
| 3.13.18 | 1 | Launch, empty | 100,000 | Declined | 24 | previous | 2743.0570 | 2826.3477 | 0.9705× | +3470.44 | 4/0/20 | 0.8855× (G) |
| 3.13.18 | 1 | Launch, prepared | 64 | All | 24 | first | 1025.3500 | 1044.0731 | 0.9821× | +780.13 | 9/0/15 | 0.8581× (BT) |
| 3.13.18 | 1 | Launch, prepared | 64 | All | 24 | specialist | 1025.3500 | 964.2725 | 1.0633× | -2544.90 | 21/0/3 | 0.9588× (AA) |
| 3.13.18 | 1 | Launch, prepared | 64 | All | 24 | previous | 1025.3500 | 1050.1180 | 0.9764× | +1032.00 | 7/0/17 | 0.8582× (AA) |
| 3.13.18 | 1 | Launch, prepared | 64 | Declined | 24 | first | 1025.3500 | 1044.0731 | 0.9821× | +780.13 | 9/0/15 | 0.8581× (BT) |
| 3.13.18 | 1 | Launch, prepared | 64 | Declined | 24 | specialist | 1025.3500 | 964.2725 | 1.0633× | -2544.90 | 21/0/3 | 0.9588× (AA) |
| 3.13.18 | 1 | Launch, prepared | 64 | Declined | 24 | previous | 1025.3500 | 1050.1180 | 0.9764× | +1032.00 | 7/0/17 | 0.8582× (AA) |
| 3.13.18 | 1 | Launch, prepared | 100,000 | All | 24 | first | 1582.9746 | 1638.6687 | 0.9660× | +2320.59 | 5/0/19 | 0.8643× (AN) |
| 3.13.18 | 1 | Launch, prepared | 100,000 | All | 24 | specialist | 1582.9746 | 1380.0414 | 1.1470× | -8455.55 | 23/0/1 | 0.8711× (BY) |
| 3.13.18 | 1 | Launch, prepared | 100,000 | All | 24 | previous | 1582.9746 | 1617.2632 | 0.9788× | +1428.69 | 8/0/16 | 0.8439× (G) |
| 3.13.18 | 1 | Launch, prepared | 100,000 | Declined | 24 | first | 1582.9746 | 1638.6687 | 0.9660× | +2320.59 | 5/0/19 | 0.8643× (AN) |
| 3.13.18 | 1 | Launch, prepared | 100,000 | Declined | 24 | specialist | 1582.9746 | 1380.0414 | 1.1470× | -8455.55 | 23/0/1 | 0.8711× (BY) |
| 3.13.18 | 1 | Launch, prepared | 100,000 | Declined | 24 | previous | 1582.9746 | 1617.2632 | 0.9788× | +1428.69 | 8/0/16 | 0.8439× (G) |
| 3.13.18 | 2 | In memory | 64 | All | 24 | first | 0.1448 | 1.5958 | 0.0907× | +60.46 | 1/0/23 | 0.0011× (CO) |
| 3.13.18 | 2 | In memory | 64 | All | 24 | specialist | 0.1448 | 0.1218 | 1.1885× | -0.96 | 15/0/9 | 0.1364× (BO) |
| 3.13.18 | 2 | In memory | 64 | All | 24 | previous | 0.1448 | 1.2218 | 0.1185× | +44.88 | 2/0/22 | 0.0089× (BP) |
| 3.13.18 | 2 | In memory | 64 | Declined | 24 | first | 0.1448 | 1.5958 | 0.0907× | +60.46 | 1/0/23 | 0.0011× (CO) |
| 3.13.18 | 2 | In memory | 64 | Declined | 24 | specialist | 0.1448 | 0.1218 | 1.1885× | -0.96 | 15/0/9 | 0.1364× (BO) |
| 3.13.18 | 2 | In memory | 64 | Declined | 24 | previous | 0.1448 | 1.2218 | 0.1185× | +44.88 | 2/0/22 | 0.0089× (BP) |
| 3.13.18 | 2 | In memory | 100,000 | All | 24 | first | 322.7276 | 317.9383 | 1.0151× | -199.56 | 8/0/16 | 0.0010× (CO) |
| 3.13.18 | 2 | In memory | 100,000 | All | 24 | specialist | 322.7276 | 116.6724 | 2.7661× | -8585.63 | 23/0/1 | 0.5995× (CO) |
| 3.13.18 | 2 | In memory | 100,000 | All | 24 | previous | 322.7276 | 313.3167 | 1.0300× | -392.12 | 8/0/16 | 0.2306× (CO) |
| 3.13.18 | 2 | In memory | 100,000 | Declined | 24 | first | 322.7276 | 317.9383 | 1.0151× | -199.56 | 8/0/16 | 0.0010× (CO) |
| 3.13.18 | 2 | In memory | 100,000 | Declined | 24 | specialist | 322.7276 | 116.6724 | 2.7661× | -8585.63 | 23/0/1 | 0.5995× (CO) |
| 3.13.18 | 2 | In memory | 100,000 | Declined | 24 | previous | 322.7276 | 313.3167 | 1.0300× | -392.12 | 8/0/16 | 0.2306× (CO) |
| 3.13.18 | 2 | Launch, empty | 64 | All | 24 | first | 2257.1642 | 2368.9556 | 0.9528× | +4657.97 | 7/0/17 | 0.6879× (AS) |
| 3.13.18 | 2 | Launch, empty | 64 | All | 24 | specialist | 2257.1642 | 2156.4955 | 1.0467× | -4194.53 | 22/0/2 | 0.9424× (CJ) |
| 3.13.18 | 2 | Launch, empty | 64 | All | 24 | previous | 2257.1642 | 2312.4838 | 0.9761× | +2304.98 | 13/0/11 | 0.6057× (AS) |
| 3.13.18 | 2 | Launch, empty | 64 | Declined | 24 | first | 2257.1642 | 2368.9556 | 0.9528× | +4657.97 | 7/0/17 | 0.6879× (AS) |
| 3.13.18 | 2 | Launch, empty | 64 | Declined | 24 | specialist | 2257.1642 | 2156.4955 | 1.0467× | -4194.53 | 22/0/2 | 0.9424× (CJ) |
| 3.13.18 | 2 | Launch, empty | 64 | Declined | 24 | previous | 2257.1642 | 2312.4838 | 0.9761× | +2304.98 | 13/0/11 | 0.6057× (AS) |
| 3.13.18 | 2 | Launch, empty | 100,000 | All | 24 | first | 2785.6499 | 2860.8782 | 0.9737× | +3134.51 | 4/0/20 | 0.8950× (AS) |
| 3.13.18 | 2 | Launch, empty | 100,000 | All | 24 | specialist | 2785.6499 | 2491.9925 | 1.1178× | -12235.72 | 23/0/1 | 0.9794× (CR) |
| 3.13.18 | 2 | Launch, empty | 100,000 | All | 24 | previous | 2785.6499 | 2840.1757 | 0.9808× | +2271.91 | 9/0/15 | 0.8098× (AS) |
| 3.13.18 | 2 | Launch, empty | 100,000 | Declined | 24 | first | 2785.6499 | 2860.8782 | 0.9737× | +3134.51 | 4/0/20 | 0.8950× (AS) |
| 3.13.18 | 2 | Launch, empty | 100,000 | Declined | 24 | specialist | 2785.6499 | 2491.9925 | 1.1178× | -12235.72 | 23/0/1 | 0.9794× (CR) |
| 3.13.18 | 2 | Launch, empty | 100,000 | Declined | 24 | previous | 2785.6499 | 2840.1757 | 0.9808× | +2271.91 | 9/0/15 | 0.8098× (AS) |
| 3.13.18 | 2 | Launch, prepared | 64 | All | 24 | first | 1074.0117 | 1090.1002 | 0.9852× | +670.35 | 8/0/16 | 0.8592× (BJ) |
| 3.13.18 | 2 | Launch, prepared | 64 | All | 24 | specialist | 1074.0117 | 981.8426 | 1.0939× | -3840.38 | 22/0/2 | 0.9843× (BJ) |
| 3.13.18 | 2 | Launch, prepared | 64 | All | 24 | previous | 1074.0117 | 1088.4047 | 0.9868× | +599.71 | 6/0/18 | 0.8924× (BP) |
| 3.13.18 | 2 | Launch, prepared | 64 | Declined | 24 | first | 1074.0117 | 1090.1002 | 0.9852× | +670.35 | 8/0/16 | 0.8592× (BJ) |
| 3.13.18 | 2 | Launch, prepared | 64 | Declined | 24 | specialist | 1074.0117 | 981.8426 | 1.0939× | -3840.38 | 22/0/2 | 0.9843× (BJ) |
| 3.13.18 | 2 | Launch, prepared | 64 | Declined | 24 | previous | 1074.0117 | 1088.4047 | 0.9868× | +599.71 | 6/0/18 | 0.8924× (BP) |
| 3.13.18 | 2 | Launch, prepared | 100,000 | All | 24 | first | 1777.9342 | 1753.8458 | 1.0137× | -1003.68 | 11/0/13 | 0.9058× (AY) |
| 3.13.18 | 2 | Launch, prepared | 100,000 | All | 24 | specialist | 1777.9342 | 1439.8131 | 1.2348× | -14088.38 | 22/0/2 | 0.8880× (BY) |
| 3.13.18 | 2 | Launch, prepared | 100,000 | All | 24 | previous | 1777.9342 | 1772.4730 | 1.0031× | -227.55 | 12/0/12 | 0.8092× (BH) |
| 3.13.18 | 2 | Launch, prepared | 100,000 | Declined | 24 | first | 1777.9342 | 1753.8458 | 1.0137× | -1003.68 | 11/0/13 | 0.9058× (AY) |
| 3.13.18 | 2 | Launch, prepared | 100,000 | Declined | 24 | specialist | 1777.9342 | 1439.8131 | 1.2348× | -14088.38 | 22/0/2 | 0.8880× (BY) |
| 3.13.18 | 2 | Launch, prepared | 100,000 | Declined | 24 | previous | 1777.9342 | 1772.4730 | 1.0031× | -227.55 | 12/0/12 | 0.8092× (BH) |
| 3.15.3 | 1 | In memory | 64 | All | 24 | first | 0.1652 | 1.9078 | 0.0866× | +72.61 | 1/0/23 | 0.0012× (CO) |
| 3.15.3 | 1 | In memory | 64 | All | 24 | specialist | 0.1652 | 0.1335 | 1.2379× | -1.32 | 15/0/9 | 0.1019× (BO) |
| 3.15.3 | 1 | In memory | 64 | All | 24 | previous | 0.1652 | 1.3285 | 0.1244× | +48.47 | 1/0/23 | 0.0082× (BP) |
| 3.15.3 | 1 | In memory | 64 | Declined | 24 | first | 0.1652 | 1.9078 | 0.0866× | +72.61 | 1/0/23 | 0.0012× (CO) |
| 3.15.3 | 1 | In memory | 64 | Declined | 24 | specialist | 0.1652 | 0.1335 | 1.2379× | -1.32 | 15/0/9 | 0.1019× (BO) |
| 3.15.3 | 1 | In memory | 64 | Declined | 24 | previous | 0.1652 | 1.3285 | 0.1244× | +48.47 | 1/0/23 | 0.0082× (BP) |
| 3.15.3 | 1 | In memory | 100,000 | All | 24 | first | 350.9554 | 377.2476 | 0.9303× | +1095.51 | 7/0/17 | 0.0012× (CO) |
| 3.15.3 | 1 | In memory | 100,000 | All | 24 | specialist | 350.9554 | 136.4380 | 2.5723× | -8938.23 | 21/0/3 | 0.7123× (CO) |
| 3.15.3 | 1 | In memory | 100,000 | All | 24 | previous | 350.9554 | 436.8796 | 0.8033× | +3580.17 | 7/0/17 | 0.2494× (CO) |
| 3.15.3 | 1 | In memory | 100,000 | Declined | 24 | first | 350.9554 | 377.2476 | 0.9303× | +1095.51 | 7/0/17 | 0.0012× (CO) |
| 3.15.3 | 1 | In memory | 100,000 | Declined | 24 | specialist | 350.9554 | 136.4380 | 2.5723× | -8938.23 | 21/0/3 | 0.7123× (CO) |
| 3.15.3 | 1 | In memory | 100,000 | Declined | 24 | previous | 350.9554 | 436.8796 | 0.8033× | +3580.17 | 7/0/17 | 0.2494× (CO) |
| 3.15.3 | 1 | Launch, empty | 64 | All | 24 | first | 2336.9480 | 2404.6724 | 0.9718× | +2821.85 | 9/0/15 | 0.8429× (AS) |
| 3.15.3 | 1 | Launch, empty | 64 | All | 24 | specialist | 2336.9480 | 2194.9760 | 1.0647× | -5915.50 | 19/0/5 | 0.9427× (BP) |
| 3.15.3 | 1 | Launch, empty | 64 | All | 24 | previous | 2336.9480 | 2411.8678 | 0.9689× | +3121.66 | 10/0/14 | 0.8188× (CO) |
| 3.15.3 | 1 | Launch, empty | 64 | Declined | 24 | first | 2336.9480 | 2404.6724 | 0.9718× | +2821.85 | 9/0/15 | 0.8429× (AS) |
| 3.15.3 | 1 | Launch, empty | 64 | Declined | 24 | specialist | 2336.9480 | 2194.9760 | 1.0647× | -5915.50 | 19/0/5 | 0.9427× (BP) |
| 3.15.3 | 1 | Launch, empty | 64 | Declined | 24 | previous | 2336.9480 | 2411.8678 | 0.9689× | +3121.66 | 10/0/14 | 0.8188× (CO) |
| 3.15.3 | 1 | Launch, empty | 100,000 | All | 24 | first | 2775.4113 | 2875.9249 | 0.9650× | +4188.07 | 10/0/14 | 0.7381× (BP) |
| 3.15.3 | 1 | Launch, empty | 100,000 | All | 24 | specialist | 2775.4113 | 2464.0923 | 1.1263× | -12971.63 | 23/0/1 | 0.8912× (BP) |
| 3.15.3 | 1 | Launch, empty | 100,000 | All | 24 | previous | 2775.4113 | 2873.1413 | 0.9660× | +4072.09 | 4/0/20 | 0.7674× (BP) |
| 3.15.3 | 1 | Launch, empty | 100,000 | Declined | 24 | first | 2775.4113 | 2875.9249 | 0.9650× | +4188.07 | 10/0/14 | 0.7381× (BP) |
| 3.15.3 | 1 | Launch, empty | 100,000 | Declined | 24 | specialist | 2775.4113 | 2464.0923 | 1.1263× | -12971.63 | 23/0/1 | 0.8912× (BP) |
| 3.15.3 | 1 | Launch, empty | 100,000 | Declined | 24 | previous | 2775.4113 | 2873.1413 | 0.9660× | +4072.09 | 4/0/20 | 0.7674× (BP) |
| 3.15.3 | 1 | Launch, prepared | 64 | All | 24 | first | 1093.0673 | 1151.9652 | 0.9489× | +2454.08 | 7/0/17 | 0.4182× (V) |
| 3.15.3 | 1 | Launch, prepared | 64 | All | 24 | specialist | 1093.0673 | 980.4238 | 1.1149× | -4693.48 | 24/0/0 | 1.0099× (BH) |
| 3.15.3 | 1 | Launch, prepared | 64 | All | 24 | previous | 1093.0673 | 1126.3405 | 0.9705× | +1386.38 | 9/0/15 | 0.8034× (G) |
| 3.15.3 | 1 | Launch, prepared | 64 | Declined | 24 | first | 1093.0673 | 1151.9652 | 0.9489× | +2454.08 | 7/0/17 | 0.4182× (V) |
| 3.15.3 | 1 | Launch, prepared | 64 | Declined | 24 | specialist | 1093.0673 | 980.4238 | 1.1149× | -4693.48 | 24/0/0 | 1.0099× (BH) |
| 3.15.3 | 1 | Launch, prepared | 64 | Declined | 24 | previous | 1093.0673 | 1126.3405 | 0.9705× | +1386.38 | 9/0/15 | 0.8034× (G) |
| 3.15.3 | 1 | Launch, prepared | 100,000 | All | 24 | first | 1680.5114 | 1663.1031 | 1.0105× | -725.35 | 11/0/13 | 0.8121× (AE) |
| 3.15.3 | 1 | Launch, prepared | 100,000 | All | 24 | specialist | 1680.5114 | 1385.9976 | 1.2125× | -12271.41 | 23/0/1 | 0.9950× (BW) |
| 3.15.3 | 1 | Launch, prepared | 100,000 | All | 24 | previous | 1680.5114 | 1664.9634 | 1.0093× | -647.83 | 9/0/15 | 0.8373× (G) |
| 3.15.3 | 1 | Launch, prepared | 100,000 | Declined | 24 | first | 1680.5114 | 1663.1031 | 1.0105× | -725.35 | 11/0/13 | 0.8121× (AE) |
| 3.15.3 | 1 | Launch, prepared | 100,000 | Declined | 24 | specialist | 1680.5114 | 1385.9976 | 1.2125× | -12271.41 | 23/0/1 | 0.9950× (BW) |
| 3.15.3 | 1 | Launch, prepared | 100,000 | Declined | 24 | previous | 1680.5114 | 1664.9634 | 1.0093× | -647.83 | 9/0/15 | 0.8373× (G) |
| 3.15.3 | 2 | In memory | 64 | All | 24 | first | 0.1371 | 1.5447 | 0.0887× | +58.65 | 2/0/22 | 0.0016× (CO) |
| 3.15.3 | 2 | In memory | 64 | All | 24 | specialist | 0.1371 | 0.1102 | 1.2439× | -1.12 | 17/1/6 | 0.1140× (BO) |
| 3.15.3 | 2 | In memory | 64 | All | 24 | previous | 0.1371 | 1.1909 | 0.1151× | +43.91 | 2/0/22 | 0.0071× (BP) |
| 3.15.3 | 2 | In memory | 64 | Declined | 24 | first | 0.1371 | 1.5447 | 0.0887× | +58.65 | 2/0/22 | 0.0016× (CO) |
| 3.15.3 | 2 | In memory | 64 | Declined | 24 | specialist | 0.1371 | 0.1102 | 1.2439× | -1.12 | 17/1/6 | 0.1140× (BO) |
| 3.15.3 | 2 | In memory | 64 | Declined | 24 | previous | 0.1371 | 1.1909 | 0.1151× | +43.91 | 2/0/22 | 0.0071× (BP) |
| 3.15.3 | 2 | In memory | 100,000 | All | 24 | first | 316.4541 | 309.7076 | 1.0218× | -281.11 | 15/0/9 | 0.0013× (CO) |
| 3.15.3 | 2 | In memory | 100,000 | All | 24 | specialist | 316.4541 | 113.5116 | 2.7879× | -8455.94 | 22/0/2 | 0.6228× (CO) |
| 3.15.3 | 2 | In memory | 100,000 | All | 24 | previous | 316.4541 | 311.1997 | 1.0169× | -218.93 | 10/0/14 | 0.3118× (CO) |
| 3.15.3 | 2 | In memory | 100,000 | Declined | 24 | first | 316.4541 | 309.7076 | 1.0218× | -281.11 | 15/0/9 | 0.0013× (CO) |
| 3.15.3 | 2 | In memory | 100,000 | Declined | 24 | specialist | 316.4541 | 113.5116 | 2.7879× | -8455.94 | 22/0/2 | 0.6228× (CO) |
| 3.15.3 | 2 | In memory | 100,000 | Declined | 24 | previous | 316.4541 | 311.1997 | 1.0169× | -218.93 | 10/0/14 | 0.3118× (CO) |
| 3.15.3 | 2 | Launch, empty | 64 | All | 24 | first | 2328.0805 | 2395.7229 | 0.9718× | +2818.43 | 9/0/15 | 0.8455× (BJ) |
| 3.15.3 | 2 | Launch, empty | 64 | All | 24 | specialist | 2328.0805 | 2190.7560 | 1.0627× | -5721.85 | 21/0/3 | 0.9440× (D) |
| 3.15.3 | 2 | Launch, empty | 64 | All | 24 | previous | 2328.0805 | 2417.0870 | 0.9632× | +3708.60 | 8/0/16 | 0.8079× (D) |
| 3.15.3 | 2 | Launch, empty | 64 | Declined | 24 | first | 2328.0805 | 2395.7229 | 0.9718× | +2818.43 | 9/0/15 | 0.8455× (BJ) |
| 3.15.3 | 2 | Launch, empty | 64 | Declined | 24 | specialist | 2328.0805 | 2190.7560 | 1.0627× | -5721.85 | 21/0/3 | 0.9440× (D) |
| 3.15.3 | 2 | Launch, empty | 64 | Declined | 24 | previous | 2328.0805 | 2417.0870 | 0.9632× | +3708.60 | 8/0/16 | 0.8079× (D) |
| 3.15.3 | 2 | Launch, empty | 100,000 | All | 24 | first | 2838.6956 | 2975.5887 | 0.9540× | +5703.88 | 5/0/19 | 0.7426× (AY) |
| 3.15.3 | 2 | Launch, empty | 100,000 | All | 24 | specialist | 2838.6956 | 2547.0790 | 1.1145× | -12150.69 | 23/0/1 | 0.9698× (R) |
| 3.15.3 | 2 | Launch, empty | 100,000 | All | 24 | previous | 2838.6956 | 2903.5804 | 0.9777× | +2703.53 | 9/0/15 | 0.7998× (AY) |
| 3.15.3 | 2 | Launch, empty | 100,000 | Declined | 24 | first | 2838.6956 | 2975.5887 | 0.9540× | +5703.88 | 5/0/19 | 0.7426× (AY) |
| 3.15.3 | 2 | Launch, empty | 100,000 | Declined | 24 | specialist | 2838.6956 | 2547.0790 | 1.1145× | -12150.69 | 23/0/1 | 0.9698× (R) |
| 3.15.3 | 2 | Launch, empty | 100,000 | Declined | 24 | previous | 2838.6956 | 2903.5804 | 0.9777× | +2703.53 | 9/0/15 | 0.7998× (AY) |
| 3.15.3 | 2 | Launch, prepared | 64 | All | 24 | first | 1040.3475 | 1069.2002 | 0.9730× | +1202.20 | 9/0/15 | 0.7891× (G) |
| 3.15.3 | 2 | Launch, prepared | 64 | All | 24 | specialist | 1040.3475 | 968.9369 | 1.0737× | -2975.44 | 22/0/2 | 0.9586× (AM) |
| 3.15.3 | 2 | Launch, prepared | 64 | All | 24 | previous | 1040.3475 | 1048.5643 | 0.9922× | +342.37 | 13/0/11 | 0.8512× (G) |
| 3.15.3 | 2 | Launch, prepared | 64 | Declined | 24 | first | 1040.3475 | 1069.2002 | 0.9730× | +1202.20 | 9/0/15 | 0.7891× (G) |
| 3.15.3 | 2 | Launch, prepared | 64 | Declined | 24 | specialist | 1040.3475 | 968.9369 | 1.0737× | -2975.44 | 22/0/2 | 0.9586× (AM) |
| 3.15.3 | 2 | Launch, prepared | 64 | Declined | 24 | previous | 1040.3475 | 1048.5643 | 0.9922× | +342.37 | 13/0/11 | 0.8512× (G) |
| 3.15.3 | 2 | Launch, prepared | 100,000 | All | 24 | first | 1619.8026 | 1649.3639 | 0.9821× | +1231.72 | 10/0/14 | 0.8845× (BY) |
| 3.15.3 | 2 | Launch, prepared | 100,000 | All | 24 | specialist | 1619.8026 | 1365.7813 | 1.1860× | -10584.22 | 23/0/1 | 0.9921× (BO) |
| 3.15.3 | 2 | Launch, prepared | 100,000 | All | 24 | previous | 1619.8026 | 1651.7619 | 0.9807× | +1331.64 | 7/0/17 | 0.9027× (BO) |
| 3.15.3 | 2 | Launch, prepared | 100,000 | Declined | 24 | first | 1619.8026 | 1649.3639 | 0.9821× | +1231.72 | 10/0/14 | 0.8845× (BY) |
| 3.15.3 | 2 | Launch, prepared | 100,000 | Declined | 24 | specialist | 1619.8026 | 1365.7813 | 1.1860× | -10584.22 | 23/0/1 | 0.9921× (BO) |
| 3.15.3 | 2 | Launch, prepared | 100,000 | Declined | 24 | previous | 1619.8026 | 1651.7619 | 0.9807× | +1331.64 | 7/0/17 | 0.9027× (BO) |
