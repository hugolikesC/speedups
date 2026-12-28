# Lookups with one fixed choice

The CPython 3.13 development choice was **CC**. Its source SHA-256 is 6aac2a5599a97b34b67bc258d95d84c24a29b0fd715535de620a2a7bd73e5895.

Each stream contributes its median of eight measured passes after a warmup. Complete costs include construction, all calls and engine release with replies still held. First-reply costs include construction and one call.

All ratios divide the row method by CC. Above one favors CC. GM gives each stream equal weight. Min and max are individual stream ratios. Wins and losses are strict comparisons from CC's perspective before rounding.

Control repeats Whole on development and uses a separate specialist per application on test. The two seeds for an application share code. The selected engine saw development results, so the test streams are the transfer comparison. These local measurements carry no universal guarantee.

## Development on CPython 3.13.18

Darwin arm64. Record SHA-256 9976b5b92cac60ff527be46e067ed9c9b5d3dd946860324392cae23de6524bcf.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 195.157062 | 4.8971 | 6.9462 | 1.2190 | 67.8589 | 12 | 0 | 0 |
| Basic | 56.706875 | 1.4229 | 1.9925 | 1.0566 | 5.8342 | 12 | 0 | 0 |
| CB | 37.312959 | 0.9363 | 1.0696 | 0.7744 | 1.6921 | 6 | 0 | 6 |
| CC | 39.851791 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| CD | 47.582771 | 1.1940 | 1.1696 | 0.6974 | 1.7622 | 9 | 0 | 3 |
| CE | 46.355563 | 1.1632 | 1.5903 | 0.6705 | 5.1693 | 10 | 0 | 2 |
| CF | 61.947375 | 1.5544 | 1.6337 | 1.1704 | 2.4861 | 12 | 0 | 0 |
| Control | 197.365958 | 4.9525 | 6.9487 | 1.1283 | 65.8503 | 12 | 0 | 0 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 1.912832 | 0.4026 | 0.4201 | 0.0892 | 1.4699 | 4 | 0 | 8 |
| Basic | 3.186145 | 0.6705 | 0.7180 | 0.4451 | 1.0938 | 1 | 0 | 11 |
| CB | 7.171563 | 1.5092 | 1.4812 | 1.1816 | 2.3215 | 12 | 0 | 0 |
| CC | 4.751750 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| CD | 2.632417 | 0.5540 | 0.5753 | 0.1294 | 2.1966 | 5 | 0 | 7 |
| CE | 4.989958 | 1.0501 | 1.0083 | 0.7384 | 1.7752 | 3 | 0 | 9 |
| CF | 2.501791 | 0.5265 | 0.5763 | 0.1027 | 2.3191 | 5 | 0 | 7 |
| Control | 1.811146 | 0.3812 | 0.3991 | 0.0825 | 1.1053 | 4 | 0 | 8 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | CB | CC | CD | CE | CF | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bookmarked-pages | 2 | 35.105083 | 6.652417 | 1.908375 | 1.210396 | 1.003583 | 5.899104 | 1.465146 | 39.749396 |
| broad-ranges | 2 | 65.398479 | 2.836355 | 1.409646 | 1.043667 | 1.464459 | 2.004271 | 2.404792 | 64.363021 |
| inspection-zoom | 2 | 11.418541 | 3.655396 | 2.051854 | 2.190021 | 2.480437 | 3.054937 | 3.516792 | 10.417896 |
| short-slices | 2 | 17.218833 | 16.314000 | 11.565042 | 12.877417 | 19.368917 | 16.519271 | 20.770333 | 15.808666 |
| sliding-trend | 2 | 54.026083 | 19.875542 | 16.786729 | 18.446541 | 18.188521 | 13.750687 | 26.706583 | 53.909979 |
| weekly-pages | 2 | 11.990042 | 7.373167 | 3.591312 | 4.083750 | 5.076854 | 5.127292 | 7.083729 | 13.117000 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| bookmarked-pages/346121 | CD | Basic |
| broad-ranges/346121 | - | Basic, Control, CE, Whole |
| inspection-zoom/346121 | CB | CE, Whole, Control, CD |
| short-slices/346121 | CB | Control, Whole, CF, CD, Basic, CE |
| sliding-trend/346121 | CE, CB | CF, Whole, Control, CD, Basic, CE |
| weekly-pages/346121 | CB | Whole, Control, CD, Basic, CF, CE |
| bookmarked-pages/680213 | CD | Basic, CF |
| broad-ranges/680213 | - | Basic, CE |
| inspection-zoom/680213 | - | Basic, CE |
| short-slices/680213 | - | Control, Whole, CF, CD, Basic, CE |
| sliding-trend/680213 | CE, CB, CD | Whole, Control, CF, CD, Basic |
| weekly-pages/680213 | CB | Control, Whole, CD, CF, Basic, CE |

## Development on CPython 3.15.3

Darwin arm64. Record SHA-256 91d29773f6ceb473c22a10138e7fd1d1ad4ff64786b974a068995f97aeefb782.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 236.190957 | 8.3592 | 8.6701 | 1.2708 | 86.5052 | 12 | 0 | 0 |
| Basic | 44.443458 | 1.5729 | 2.0635 | 1.1470 | 5.5962 | 12 | 0 | 0 |
| CB | 25.299499 | 0.8954 | 1.0269 | 0.7106 | 1.7403 | 5 | 0 | 7 |
| CC | 28.255189 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| CD | 34.774521 | 1.2307 | 1.2568 | 0.8281 | 1.6953 | 11 | 0 | 1 |
| CE | 32.307708 | 1.1434 | 1.5371 | 0.7486 | 4.2381 | 9 | 0 | 3 |
| CF | 44.826685 | 1.5865 | 1.6732 | 0.9766 | 2.9081 | 11 | 0 | 1 |
| Control | 226.913793 | 8.0309 | 8.4276 | 1.2724 | 83.8122 | 12 | 0 | 0 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 2.446748 | 0.5910 | 0.4835 | 0.0878 | 1.6821 | 6 | 0 | 6 |
| Basic | 2.691855 | 0.6502 | 0.7115 | 0.4094 | 1.0204 | 1 | 0 | 11 |
| CB | 6.761252 | 1.6331 | 1.6133 | 1.2297 | 2.3247 | 12 | 0 | 0 |
| CC | 4.140209 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| CD | 2.710832 | 0.6548 | 0.6401 | 0.1154 | 2.4309 | 6 | 0 | 6 |
| CE | 3.653145 | 0.8824 | 0.9463 | 0.6753 | 1.2560 | 4 | 0 | 8 |
| CF | 2.409729 | 0.5820 | 0.6086 | 0.1148 | 3.0372 | 5 | 0 | 7 |
| Control | 2.098083 | 0.5068 | 0.4670 | 0.0773 | 1.6812 | 6 | 0 | 6 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | CB | CC | CD | CE | CF | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bookmarked-pages | 2 | 44.809458 | 5.121980 | 1.502187 | 0.974458 | 1.274646 | 4.103521 | 1.534063 | 39.106646 |
| broad-ranges | 2 | 110.219562 | 4.025354 | 1.909917 | 1.288730 | 1.581396 | 2.931646 | 3.276438 | 107.785938 |
| inspection-zoom | 2 | 12.001062 | 3.204125 | 1.489980 | 1.917271 | 2.721271 | 2.796209 | 3.136061 | 12.781313 |
| short-slices | 2 | 12.166479 | 12.763604 | 8.526041 | 9.025105 | 12.842042 | 9.316541 | 14.375333 | 11.528958 |
| sliding-trend | 2 | 46.404250 | 13.841729 | 8.726729 | 11.753688 | 12.015125 | 8.994333 | 16.801083 | 45.320521 |
| weekly-pages | 2 | 10.590146 | 5.486667 | 3.144646 | 3.295937 | 4.340041 | 4.165458 | 5.703708 | 10.390417 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| bookmarked-pages/346121 | - | Basic |
| broad-ranges/346121 | - | Basic, CE, CF |
| inspection-zoom/346121 | CB | Basic |
| short-slices/346121 | - | Whole, Control, CF, CD, Basic, CE |
| sliding-trend/346121 | CB, CE | CF, Whole, Control, CD, Basic, CE |
| weekly-pages/346121 | CB | Whole, Control, CD, CF, Basic, CE |
| bookmarked-pages/680213 | CD, CF | Basic |
| broad-ranges/680213 | - | Basic, CE |
| inspection-zoom/680213 | CB | - |
| short-slices/680213 | CB, CE | Control, Whole, CF, CD, Basic, CE |
| sliding-trend/680213 | CB, CE | CF, Whole, Control, CD, Basic, CE |
| weekly-pages/680213 | CB | Whole, Control, CD, CF, Basic, CE |

## Test on CPython 3.13.18

Darwin arm64. Record SHA-256 2b62ef75a1203f46b8726484db348c4f50dc0722bd1f25d4c4c70f75aa21c6e6.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 314.117936 | 11.1387 | 9.3120 | 1.0853 | 50.6104 | 22 | 0 | 0 |
| Basic | 65.760229 | 2.3319 | 2.1875 | 0.7656 | 5.0751 | 20 | 0 | 2 |
| CB | 30.492376 | 1.0813 | 1.1198 | 0.4480 | 1.8167 | 15 | 0 | 7 |
| CC | 28.200500 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| CD | 37.660854 | 1.3355 | 1.2326 | 0.4117 | 2.0739 | 19 | 0 | 3 |
| CE | 53.554082 | 1.8990 | 1.9099 | 1.0234 | 5.1972 | 22 | 0 | 0 |
| CF | 45.808835 | 1.6244 | 1.4965 | 0.3717 | 2.6225 | 20 | 0 | 2 |
| Control | 17.534042 | 0.6218 | 0.5560 | 0.1321 | 1.7404 | 6 | 0 | 16 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 6.202814 | 1.7400 | 0.2381 | 0.0025 | 13.0554 | 9 | 0 | 13 |
| Basic | 2.794272 | 0.7838 | 0.7840 | 0.5844 | 1.4961 | 4 | 0 | 18 |
| CB | 5.442938 | 1.5268 | 1.5030 | 1.0247 | 2.2921 | 22 | 0 | 0 |
| CC | 3.564916 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| CD | 2.963061 | 0.8312 | 0.1861 | 0.0019 | 1.7309 | 12 | 0 | 10 |
| CE | 3.734627 | 1.0476 | 1.0642 | 0.8325 | 1.5823 | 12 | 0 | 10 |
| CF | 2.764584 | 0.7755 | 0.2357 | 0.0041 | 2.2222 | 11 | 0 | 11 |
| Control | 5.456353 | 1.5306 | 0.5716 | 0.0012 | 5.7466 | 14 | 0 | 8 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | CB | CC | CD | CE | CF | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CK | 2 | 27.644001 | 10.435958 | 4.359478 | 4.805417 | 6.570542 | 8.492479 | 8.441771 | 2.917771 |
| CL | 2 | 6.674062 | 7.493542 | 6.875563 | 5.922312 | 8.060438 | 7.192166 | 8.677146 | 1.955396 |
| CM | 2 | 44.507959 | 4.545937 | 1.493459 | 0.956729 | 1.874334 | 4.473833 | 2.348543 | 1.615875 |
| CN | 2 | 61.575833 | 14.475418 | 2.945521 | 3.040958 | 5.053646 | 9.660834 | 6.485563 | 3.611688 |
| CO | 2 | 6.478437 | 1.930042 | 0.853834 | 0.907791 | 0.390521 | 1.636334 | 0.345625 | 0.471834 |
| CP | 2 | 3.838646 | 1.981397 | 2.406334 | 1.845063 | 2.676938 | 1.895126 | 3.178958 | 0.784812 |
| CQ | 2 | 30.261813 | 8.190687 | 2.964917 | 3.034834 | 4.236937 | 6.729770 | 5.059666 | 1.477021 |
| CR | 2 | 46.118229 | 4.247438 | 1.159749 | 1.000979 | 1.114687 | 3.219978 | 1.383021 | 0.643729 |
| CS | 2 | 4.000417 | 0.626812 | 1.295355 | 0.809230 | 1.109770 | 0.832667 | 1.600104 | 0.198417 |
| CT | 2 | 41.644458 | 6.245541 | 1.760521 | 2.635000 | 2.224104 | 4.631895 | 3.287937 | 0.537084 |
| CU | 2 | 41.374083 | 5.587458 | 4.377645 | 3.242188 | 4.348937 | 4.789000 | 5.000501 | 3.320416 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| CK/rolling-weather-lows/796553 | Control, CB | CF, Whole, Basic |
| CK/rolling-weather-lows/503111 | Control, CB | CF, Whole, Basic |
| CL/meter-floor/796553 | Control | CD, Whole, CF, Basic, CE |
| CL/meter-floor/503111 | Control | CD, Whole, CF, Basic, CE |
| CM/terrain-profile/796553 | - | Basic |
| CM/terrain-profile/503111 | - | Basic |
| CN/strip-inspection/796553 | - | Basic |
| CN/strip-inspection/503111 | CB | CE, CD, Whole, Basic |
| CO/order-windows/796553 | CF, CD, Control, CB | Whole, CD, CF, Control, Basic, CE |
| CO/order-windows/503111 | CF, CD, Control, CB | Whole, CD, Control, CF, Basic |
| CP/machine-status/796553 | Control | CD, Whole, CF, Control, Basic, CE |
| CP/machine-status/503111 | Control | CD, Whole, CF, Control, Basic, CE |
| CQ/shelf-price-history/796553 | Control, CB | - |
| CQ/shelf-price-history/503111 | Control | - |
| CR/ops-log-windows/796553 | Control | Basic |
| CR/ops-log-windows/503111 | Control | Basic |
| CS/sparse-latency-floors/796553 | Control, Basic | Control, Whole, Basic, CE |
| CS/sparse-latency-floors/503111 | Control, Basic | Control, CD, Whole, CF, Basic, CE |
| CT/batch-schedules/796553 | Control, CB, CD | CD, Whole, CF, Control, Basic, CE |
| CT/batch-schedules/503111 | Control | CD, Whole, CF, Control, Basic, CE |

## Test on CPython 3.15.3

Darwin arm64. Record SHA-256 721b80dffa993d138c8cd8dec0cf8adf82b497d917fc5346e6285abce321ab9a.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 316.514271 | 11.9722 | 10.1484 | 1.1878 | 58.8488 | 22 | 0 | 0 |
| Basic | 58.512003 | 2.2132 | 2.1494 | 0.8065 | 4.9740 | 20 | 0 | 2 |
| CB | 28.501456 | 1.0781 | 1.1023 | 0.4416 | 1.7081 | 17 | 0 | 5 |
| CC | 26.437357 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| CD | 32.878478 | 1.2436 | 1.1745 | 0.2638 | 1.7379 | 19 | 0 | 3 |
| CE | 48.484541 | 1.8339 | 1.8463 | 0.9038 | 4.1278 | 20 | 0 | 2 |
| CF | 40.864647 | 1.5457 | 1.4383 | 0.2253 | 2.3076 | 20 | 0 | 2 |
| Control | 15.196982 | 0.5748 | 0.5304 | 0.1090 | 1.8945 | 6 | 0 | 16 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 6.854791 | 1.9953 | 0.2793 | 0.0029 | 14.8931 | 10 | 0 | 12 |
| Basic | 2.780002 | 0.8092 | 0.8198 | 0.5952 | 1.5989 | 4 | 0 | 18 |
| CB | 5.610852 | 1.6332 | 1.5955 | 1.4319 | 1.7467 | 22 | 0 | 0 |
| CC | 3.435521 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| CD | 3.049895 | 0.8878 | 0.2098 | 0.0021 | 1.7768 | 13 | 0 | 9 |
| CE | 3.622021 | 1.0543 | 1.0732 | 0.8644 | 1.5345 | 14 | 0 | 8 |
| CF | 2.611669 | 0.7602 | 0.2623 | 0.0056 | 2.1011 | 11 | 0 | 11 |
| Control | 4.771127 | 1.3888 | 0.5745 | 0.0012 | 5.6372 | 14 | 0 | 8 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | CB | CC | CD | CE | CF | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CK | 2 | 29.461124 | 9.488625 | 4.072603 | 4.369791 | 5.438937 | 7.370397 | 7.478042 | 2.540855 |
| CL | 2 | 6.746375 | 7.140063 | 6.320500 | 5.619834 | 7.249937 | 6.267354 | 8.015208 | 1.657063 |
| CM | 2 | 44.848167 | 4.201521 | 1.179833 | 0.890688 | 1.524000 | 3.636249 | 2.024500 | 1.618084 |
| CN | 2 | 50.697396 | 9.733709 | 2.351958 | 2.272083 | 3.425937 | 8.355791 | 4.629500 | 2.434750 |
| CO | 2 | 9.248458 | 2.016729 | 0.908499 | 1.327375 | 0.470687 | 1.629897 | 0.380126 | 0.560875 |
| CP | 2 | 3.903271 | 1.800209 | 2.258791 | 1.682521 | 2.451396 | 1.697458 | 2.867021 | 0.692312 |
| CQ | 2 | 26.964771 | 7.516063 | 2.795896 | 2.798938 | 3.676229 | 6.283000 | 4.616187 | 1.274188 |
| CR | 2 | 50.892479 | 4.131689 | 1.074355 | 0.909771 | 1.002999 | 2.990312 | 1.279500 | 0.558625 |
| CS | 2 | 4.138813 | 0.647667 | 1.363438 | 0.801230 | 1.174479 | 0.830937 | 1.616625 | 0.239709 |
| CT | 2 | 41.223438 | 6.103354 | 1.727562 | 2.573792 | 2.021729 | 4.420583 | 3.067500 | 0.416291 |
| CU | 2 | 48.389980 | 5.732375 | 4.448021 | 3.191333 | 4.442145 | 5.002562 | 4.890437 | 3.204229 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| CK/rolling-weather-lows/796553 | Control, CB | CF, Basic, Whole |
| CK/rolling-weather-lows/503111 | Control, CB | CF, Basic, Whole |
| CL/meter-floor/796553 | Control | CD, Whole, CF, Basic, CE |
| CL/meter-floor/503111 | Control | CD, Whole, CF, Basic, CE |
| CM/terrain-profile/796553 | - | Basic |
| CM/terrain-profile/503111 | - | Basic |
| CN/strip-inspection/796553 | - | Basic |
| CN/strip-inspection/503111 | - | Basic |
| CO/order-windows/796553 | CF, CD, Control, CB, CE | CD, Whole, Control, CF, Basic |
| CO/order-windows/503111 | CF, CD, Control | CD, Whole, Control, CF, Basic |
| CP/machine-status/796553 | Control | CD, Whole, CF, Control, Basic, CE |
| CP/machine-status/503111 | Control, CE | CD, Whole, CF, Control, Basic, CE |
| CQ/shelf-price-history/796553 | Control, CB | - |
| CQ/shelf-price-history/503111 | Control | - |
| CR/ops-log-windows/796553 | Control | Basic |
| CR/ops-log-windows/503111 | Control | Basic |
| CS/sparse-latency-floors/796553 | Control, Basic | Control, Whole, Basic, CE |
| CS/sparse-latency-floors/503111 | Control, Basic | Control, CD, Whole, CF, Basic, CE |
| CT/batch-schedules/796553 | Control, CB, CD | CD, Whole, CF, Control, Basic, CE |
| CT/batch-schedules/503111 | Control | CD, Whole, CF, Control, Basic, CE |
