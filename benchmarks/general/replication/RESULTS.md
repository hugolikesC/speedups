# Which proposals hold up on another application?

**0 of 99** clear every gate on both builds in all three panels. **99 of 99** have complete comparisons. Of the 0 survivors, 0 also beat every control on every adverse job.

All-stage survivors in consistency order —.

## Progression

Paired and pass count the whole panel independently. The final four columns follow just the candidates still in contention. Unscored includes missing sources, incomplete pairs and recorded failures.

| Stage | Paired /99 | Pass /99 | Enter | Unscored | Gate loss | Remain |
| --- | --- | --- | --- | --- | --- | --- |
| Author | 99 | 64 | 99 | 0 | 35 | 64 |
| Challenge | 99 | 0 | 64 | 0 | 64 | 0 |
| Fresh | 99 | 0 | 0 | 0 | 0 | 0 |

Each row compares Optimized with the fastest required control on each input. Author uses Direct and Strong. Challenge adds Rival on the same families with new seeds. Fresh adds Special on a different author's application. Every control must succeed, including on adverse inputs.

The [fixed rule](PLAN.md) requires an ordinary geometric mean of at least 2× (G), strict ordinary wins (W), each adverse ratio at least 0.5× (A), and a median ordinary control duration of at least 50 μs (D), on each build separately. Ratios divide the matched control median by the optimized median. Larger favors Optimized. All decisions use exact products and doubled medians.

## Wins and counterexamples

Each row covers both builds and both seeds of that panel's paired codes. The shortest control column breaks tied labels in Direct, Strong, Rival, Special order. The last two columns identify a smallest matched ratio, including the winning control's name.

| Stage | Traffic | Jobs | W/T/L | Shortest control D/S/R/Special | Min × | Job · build & control |
| --- | --- | --- | --- | --- | --- | --- |
| Author | Ordinary | 1188 | 1179/0/9 | 79/1109/—/— | 0.812513 | X/second/361091 · 313 strong |
| Author | Adverse | 396 | 29/0/367 | 175/221/—/— | 0.115063 | AM/adverse/724763 · 313 strong |
| Challenge | Ordinary | 1188 | 188/1/999 | 1/2/1185/— | 0.079119 | AT/third/582461 · 313 rival |
| Challenge | Adverse | 396 | 5/0/391 | 39/29/328/— | 0.017150 | BF/adverse/917533 · 313 rival |
| Fresh | Ordinary | 396 | 20/0/376 | 7/9/95/285 | 0.066030 | AA/ordinary/4771048 · 315 special |
| Fresh | Adverse | 396 | 2/0/394 | 74/27/72/223 | 0.049945 | CB/adverse/4771048 · 313 rival |

How much does the added control matter on **the same jobs**? Recompute all four gates for the complete codes in each panel with its last control omitted. No calls or inputs change. Dropped counts only passes lost by adding this control.

| Stage | Added | Paired | Without | All | Dropped |
| --- | --- | --- | --- | --- | --- |
| Challenge | Rival | 99 | 54 | 0 | 54 |
| Fresh | Special | 99 | 0 | 0 | 0 |

## Consistency ranking and full register

The rank key is the weakest two-seed geometric mean across the 14 ordinary family, stage and build combinations. Ties use the worst adverse ratio and then assignment order. A high rank alone does not qualify. Each stage cell links to its source folder and shows the lower build's ordinary GM with missed gates for 313/315 (· means clear). The last column is the smallest adverse ratio across all stages. Unpaired codes follow unranked.

| # | Code | Decision | Author | Challenge | Fresh | Weakest × | Adverse × |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Y | Miss | [2.738170 pass](../programs/Y/) | [1.015331 GW/G](../challenge/Y/) | [1.039769 G/G](../outsiders/Y/) | 0.970469 Challenge 313 third | 0.682476 |
| 2 | BY | Miss | [1.893969 G/·](../programs/BY/) | [1.070241 GD/GWD](../challenge/BY/) | [0.955143 GW/GW](../outsiders/BY/) | 0.955143 Fresh 315 ordinary | 0.557813 |
| 3 | G | Miss | [3.235105 pass](../programs/G/) | [0.985893 GWA/GWA](../challenge/G/) | [0.914253 GWA/GWA](../outsiders/G/) | 0.914253 Fresh 313 ordinary | 0.282117 |
| 4 | BE | Miss | [2.985164 pass](../programs/BE/) | [0.946268 GWA/GWA](../challenge/BE/) | [0.791275 GWA/GWA](../outsiders/BE/) | 0.791275 Fresh 315 ordinary | 0.100902 |
| 5 | I | Miss | [2.423923 pass](../programs/I/) | [0.878037 GW/GWA](../challenge/I/) | [1.021353 GAD/GWD](../outsiders/I/) | 0.746854 Challenge 315 first | 0.408862 |
| 6 | BD | Miss | [1.804452 G/·](../programs/BD/) | [0.792514 GWA/GWA](../challenge/BD/) | [0.726705 GWAD/GWAD](../outsiders/BD/) | 0.726705 Fresh 315 ordinary | 0.105000 |
| 7 | AR | Miss | [2.432127 pass](../programs/AR/) | [0.886694 GW/GW](../challenge/AR/) | [0.678327 GW/GW](../outsiders/AR/) | 0.678327 Fresh 315 ordinary | 0.820297 |
| 8 | BB | Miss | [2.444533 pass](../programs/BB/) | [0.800327 GW/GW](../challenge/BB/) | [1.053967 G/G](../outsiders/BB/) | 0.607481 Challenge 315 second | 0.787184 |
| 9 | CU | Miss | [2.086051 pass](../programs/CU/) | [0.720096 GW/GW](../challenge/CU/) | [0.770424 GW/GW](../outsiders/CU/) | 0.600284 Challenge 313 third | 0.643135 |
| 10 | BX | Miss | [3.198618 pass](../programs/BX/) | [0.752741 GWAD/GWAD](../challenge/BX/) | [0.593139 GWD/GWD](../outsiders/BX/) | 0.593139 Fresh 315 ordinary | 0.420179 |
| 11 | L | Miss | [3.504811 pass](../programs/L/) | [0.996736 GW/GW](../challenge/L/) | [0.592039 GWAD/GWAD](../outsiders/L/) | 0.592039 Fresh 315 ordinary | 0.290821 |
| 12 | AK | Miss | [2.613843 A/A](../programs/AK/) | [0.611836 GWA/GWA](../challenge/AK/) | [0.689176 GWA/GWA](../outsiders/AK/) | 0.590396 Challenge 315 first | 0.281886 |
| 13 | BC | Miss | [2.799261 pass](../programs/BC/) | [0.618094 GWA/GWA](../challenge/BC/) | [0.584879 GWAD/GWAD](../outsiders/BC/) | 0.584879 Fresh 313 ordinary | 0.355084 |
| 14 | W | Miss | [1.954380 G/·](../programs/W/) | [0.701861 GWA/GWA](../challenge/W/) | [0.561769 GWA/GWA](../outsiders/W/) | 0.561769 Fresh 313 ordinary | 0.209244 |
| 15 | BN | Miss | [2.260465 pass](../programs/BN/) | [0.890092 GWA/GWA](../challenge/BN/) | [0.561300 GW/GW](../outsiders/BN/) | 0.561300 Fresh 315 ordinary | 0.195908 |
| 16 | BR | Miss | [2.627230 W/·](../programs/BR/) | [0.780750 GW/GW](../challenge/BR/) | [0.769616 GAD/GWAD](../outsiders/BR/) | 0.555487 Challenge 313 second | 0.183291 |
| 17 | BO | Miss | [2.599512 A/A](../programs/BO/) | [0.839446 GWAD/GWAD](../challenge/BO/) | [1.544261 GD/GD](../outsiders/BO/) | 0.550177 Challenge 313 second | 0.109542 |
| 18 | B | Miss | [2.371072 pass](../programs/B/) | [0.829248 GWAD/GWAD](../challenge/B/) | [0.540210 GWA/GWA](../outsiders/B/) | 0.540210 Fresh 313 ordinary | 0.324324 |
| 19 | BV | Miss | [2.042773 pass](../programs/BV/) | [0.879146 GWA/GWA](../challenge/BV/) | [0.537464 GW/GW](../outsiders/BV/) | 0.537464 Fresh 313 ordinary | 0.110404 |
| 20 | F | Miss | [2.893071 W/·](../programs/F/) | [0.700982 GWD/GWD](../challenge/F/) | [0.744886 GW/GW](../outsiders/F/) | 0.536557 Challenge 313 third | 0.646894 |
| 21 | CA | Miss | [2.147959 pass](../programs/CA/) | [0.635052 GWD/GW](../challenge/CA/) | [0.618516 GW/GW](../outsiders/CA/) | 0.533355 Challenge 315 second | 0.554716 |
| 22 | AX | Miss | [2.986343 pass](../programs/AX/) | [1.003172 GW/GWA](../challenge/AX/) | [0.522026 GW/GW](../outsiders/AX/) | 0.522026 Fresh 313 ordinary | 0.466676 |
| 23 | AD | Miss | [5.304885 pass](../programs/AD/) | [0.605952 GWD/GWD](../challenge/AD/) | [0.506112 GWAD/GWAD](../outsiders/AD/) | 0.506112 Fresh 315 ordinary | 0.065751 |
| 24 | AU | Miss | [2.448918 pass](../programs/AU/) | [0.764629 GWAD/GWAD](../challenge/AU/) | [0.504993 GWD/GWD](../outsiders/AU/) | 0.504993 Fresh 315 ordinary | 0.053720 |
| 25 | BH | Miss | [3.279718 pass](../programs/BH/) | [0.691494 GW/GWA](../challenge/BH/) | [0.491550 GWAD/GWAD](../outsiders/BH/) | 0.491550 Fresh 315 ordinary | 0.271905 |
| 26 | AS | Miss | [1.849452 G/G](../programs/AS/) | [0.623101 GW/GW](../challenge/AS/) | [0.524701 GWAD/GWAD](../outsiders/AS/) | 0.489755 Challenge 313 third | 0.342123 |
| 27 | CM | Miss | [3.471264 pass](../programs/CM/) | [0.998632 GWAD/GWAD](../challenge/CM/) | [0.489690 GWA/GWA](../outsiders/CM/) | 0.489690 Fresh 315 ordinary | 0.410891 |
| 28 | K | Miss | [1.856335 G/G](../programs/K/) | [0.728163 GW/GW](../challenge/K/) | [0.486123 GW/GW](../outsiders/K/) | 0.486123 Fresh 315 ordinary | 0.507299 |
| 29 | AV | Miss | [2.484512 pass](../programs/AV/) | [0.625972 GWAD/GWAD](../challenge/AV/) | [0.598303 GWA/GWAD](../outsiders/AV/) | 0.484409 Challenge 315 first | 0.224324 |
| 30 | AC | Miss | [2.999009 pass](../programs/AC/) | [0.926445 GW/GW](../challenge/AC/) | [0.477425 GWAD/GWAD](../outsiders/AC/) | 0.477425 Fresh 313 ordinary | 0.432629 |
| 31 | CC | Miss | [3.797797 A/A](../programs/CC/) | [0.807336 GWA/GWA](../challenge/CC/) | [0.475808 GWD/GWD](../outsiders/CC/) | 0.475808 Fresh 315 ordinary | 0.297457 |
| 32 | AL | Miss | [3.327316 pass](../programs/AL/) | [0.568657 GWAD/GWAD](../challenge/AL/) | [0.472850 GWAD/GWAD](../outsiders/AL/) | 0.472850 Fresh 315 ordinary | 0.330142 |
| 33 | CD | Miss | [3.197703 pass](../programs/CD/) | [0.566806 GW/GW](../challenge/CD/) | [0.812188 GW/GWAD](../outsiders/CD/) | 0.471106 Challenge 315 third | 0.391866 |
| 34 | BT | Miss | [2.616454 pass](../programs/BT/) | [0.697862 GW/GW](../challenge/BT/) | [0.469323 GWA/GWA](../outsiders/BT/) | 0.469323 Fresh 315 ordinary | 0.156201 |
| 35 | CG | Miss | [1.712803 G/G](../programs/CG/) | [0.833601 GWA/GWA](../challenge/CG/) | [0.465571 GWA/GWA](../outsiders/CG/) | 0.465571 Fresh 313 ordinary | 0.143463 |
| 36 | AG | Miss | [2.221416 pass](../programs/AG/) | [0.649802 GWA/GWA](../challenge/AG/) | [0.558602 GWA/GWA](../outsiders/AG/) | 0.462319 Challenge 313 third | 0.206710 |
| 37 | BW | Miss | [2.631457 A/·](../programs/BW/) | [0.653308 GWA/GW](../challenge/BW/) | [0.974321 GWA/GWA](../outsiders/BW/) | 0.455531 Challenge 313 third | 0.305836 |
| 38 | AY | Miss | [3.567745 pass](../programs/AY/) | [0.669432 GWD/GWD](../challenge/AY/) | [0.430619 GW/GWD](../outsiders/AY/) | 0.430619 Fresh 315 ordinary | 0.524630 |
| 39 | Z | Miss | [2.347824 pass](../programs/Z/) | [0.969968 GW/GW](../challenge/Z/) | [0.426522 GW/GW](../outsiders/Z/) | 0.426522 Fresh 315 ordinary | 0.517335 |
| 40 | BL | Miss | [3.455009 pass](../programs/BL/) | [0.602988 GWA/GWA](../challenge/BL/) | [0.595130 GW/GW](../outsiders/BL/) | 0.420756 Challenge 315 first | 0.144388 |
| 41 | BM | Miss | [4.147213 pass](../programs/BM/) | [0.580894 GW/GWA](../challenge/BM/) | [0.410273 GWA/GWA](../outsiders/BM/) | 0.410273 Fresh 313 ordinary | 0.284173 |
| 42 | AN | Miss | [2.773788 pass](../programs/AN/) | [0.739772 GWD/GWD](../challenge/AN/) | [0.403805 GW/GW](../outsiders/AN/) | 0.403805 Fresh 313 ordinary | 0.720353 |
| 43 | BS | Miss | [1.868205 ·/G](../programs/BS/) | [0.805844 GW/GW](../challenge/BS/) | [0.389309 GWA/GWA](../outsiders/BS/) | 0.389309 Fresh 313 ordinary | 0.077518 |
| 44 | E | Miss | [5.910524 pass](../programs/E/) | [0.718628 GWD/GWD](../challenge/E/) | [0.377945 GWAD/GWAD](../outsiders/E/) | 0.377945 Fresh 315 ordinary | 0.443531 |
| 45 | Q | Miss | [2.820427 pass](../programs/Q/) | [0.581897 GW/GW](../challenge/Q/) | [0.889293 GW/GW](../outsiders/Q/) | 0.373798 Challenge 315 first | 0.597187 |
| 46 | H | Miss | [3.584397 pass](../programs/H/) | [0.550156 GW/GW](../challenge/H/) | [0.459229 GW/GW](../outsiders/H/) | 0.372433 Challenge 313 third | 0.575392 |
| 47 | R | Miss | [2.276091 pass](../programs/R/) | [0.492025 GWA/GWA](../challenge/R/) | [0.487939 GWAD/GWAD](../outsiders/R/) | 0.368163 Challenge 313 third | 0.222633 |
| 48 | CL | Miss | [2.814698 pass](../programs/CL/) | [0.503698 GW/GWA](../challenge/CL/) | [0.492627 GW/GWD](../outsiders/CL/) | 0.354575 Challenge 313 third | 0.438192 |
| 49 | CI | Miss | [2.940820 pass](../programs/CI/) | [1.206150 G/GW](../challenge/CI/) | [0.351125 GWAD/GWAD](../outsiders/CI/) | 0.351125 Fresh 313 ordinary | 0.163106 |
| 50 | U | Miss | [2.176943 A/A](../programs/U/) | [0.604926 GWA/GWAD](../challenge/U/) | [0.402373 GWA/GWA](../outsiders/U/) | 0.349562 Challenge 313 third | 0.206903 |
| 51 | T | Miss | [3.814946 pass](../programs/T/) | [0.614537 GWA/GWA](../challenge/T/) | [0.345797 GWA/GWA](../outsiders/T/) | 0.345797 Fresh 313 ordinary | 0.099268 |
| 52 | C | Miss | [2.997274 pass](../programs/C/) | [0.608615 GWD/GWAD](../challenge/C/) | [0.341334 GWAD/GWAD](../outsiders/C/) | 0.341334 Fresh 313 ordinary | 0.461359 |
| 53 | AB | Miss | [2.640694 A/A](../programs/AB/) | [0.744386 GWA/GWA](../challenge/AB/) | [0.337878 GW/GWA](../outsiders/AB/) | 0.337878 Fresh 315 ordinary | 0.165918 |
| 54 | M | Miss | [5.599962 pass](../programs/M/) | [0.691247 GWAD/GWAD](../challenge/M/) | [0.334118 GWAD/GWAD](../outsiders/M/) | 0.334118 Fresh 313 ordinary | 0.216328 |
| 55 | CB | Miss | [6.940761 pass](../programs/CB/) | [0.538146 GWD/GWD](../challenge/CB/) | [0.647627 GWA/GWAD](../outsiders/CB/) | 0.332882 Challenge 315 first | 0.049945 |
| 56 | CR | Miss | [2.633423 pass](../programs/CR/) | [0.902854 GWAD/GWA](../challenge/CR/) | [0.324111 GWD/GWD](../outsiders/CR/) | 0.324111 Fresh 313 ordinary | 0.238027 |
| 57 | S | Miss | [3.745860 pass](../programs/S/) | [1.052323 GW/GW](../challenge/S/) | [0.320070 GWA/GWA](../outsiders/S/) | 0.320070 Fresh 315 ordinary | 0.085553 |
| 58 | BP | Miss | [3.302839 A/A](../programs/BP/) | [0.650852 GWAD/GWAD](../challenge/BP/) | [0.309012 GWAD/GWAD](../outsiders/BP/) | 0.309012 Fresh 313 ordinary | 0.203508 |
| 59 | BJ | Miss | [3.018860 pass](../programs/BJ/) | [0.717089 GW/GW](../challenge/BJ/) | [0.308008 GWA/GWA](../outsiders/BJ/) | 0.308008 Fresh 315 ordinary | 0.104540 |
| 60 | AW | Miss | [2.444902 pass](../programs/AW/) | [0.763838 GWD/GWD](../challenge/AW/) | [0.302396 GWD/GWD](../outsiders/AW/) | 0.302396 Fresh 313 ordinary | 0.518088 |
| 61 | N | Miss | [11.269298 pass](../programs/N/) | [0.884952 GWD/GWD](../challenge/N/) | [0.298859 GWAD/GWAD](../outsiders/N/) | 0.298859 Fresh 315 ordinary | 0.239770 |
| 62 | BK | Miss | [5.459511 pass](../programs/BK/) | [0.813495 GWA/GWA](../challenge/BK/) | [0.295777 GWAD/GWAD](../outsiders/BK/) | 0.295777 Fresh 315 ordinary | 0.020994 |
| 63 | CJ | Miss | [2.371227 pass](../programs/CJ/) | [0.786439 GWA/GWA](../challenge/CJ/) | [0.291436 GWAD/GWAD](../outsiders/CJ/) | 0.291436 Fresh 313 ordinary | 0.237050 |
| 64 | AF | Miss | [1.849220 G/G](../programs/AF/) | [0.826301 GWA/GWA](../challenge/AF/) | [0.290252 GWAD/GWAD](../outsiders/AF/) | 0.290252 Fresh 315 ordinary | 0.035328 |
| 65 | AO | Miss | [3.161223 pass](../programs/AO/) | [0.402599 GWAD/GWAD](../challenge/AO/) | [0.276550 GWAD/GWAD](../outsiders/AO/) | 0.276550 Fresh 315 ordinary | 0.157348 |
| 66 | CP | Miss | [3.001704 A/A](../programs/CP/) | [0.518389 GWAD/GWAD](../challenge/CP/) | [0.405972 GWAD/GWAD](../outsiders/CP/) | 0.275393 Challenge 315 first | 0.216085 |
| 67 | CN | Miss | [2.512851 pass](../programs/CN/) | [0.495925 GWA/GWA](../challenge/CN/) | [0.269720 GWAD/GWAD](../outsiders/CN/) | 0.269720 Fresh 313 ordinary | 0.310274 |
| 68 | BF | Miss | [3.342002 pass](../programs/BF/) | [0.419879 GWAD/GWAD](../challenge/BF/) | [0.281256 GWAD/GWD](../outsiders/BF/) | 0.263238 Challenge 313 first | 0.017150 |
| 69 | AH | Miss | [1.989124 G/·](../programs/AH/) | [0.584379 GWA/GWA](../challenge/AH/) | [0.259268 GWAD/GWAD](../outsiders/AH/) | 0.259268 Fresh 315 ordinary | 0.084017 |
| 70 | X | Miss | [2.027354 W/·](../programs/X/) | [0.639629 GWD/GWD](../challenge/X/) | [0.257497 GWD/GWD](../outsiders/X/) | 0.257497 Fresh 315 ordinary | 0.647664 |
| 71 | D | Miss | [1.360632 G/G](../programs/D/) | [0.801239 GW/GW](../challenge/D/) | [0.244427 GWAD/GWAD](../outsiders/D/) | 0.244427 Fresh 315 ordinary | 0.061443 |
| 72 | AZ | Miss | [4.988298 A/A](../programs/AZ/) | [0.680384 GWA/GWA](../challenge/AZ/) | [0.239626 GWA/GWA](../outsiders/AZ/) | 0.239626 Fresh 315 ordinary | 0.174147 |
| 73 | CO | Miss | [12.854204 pass](../programs/CO/) | [0.382790 GWAD/GWAD](../challenge/CO/) | [0.230714 GWD/GWD](../outsiders/CO/) | 0.230714 Fresh 315 ordinary | 0.033282 |
| 74 | CE | Miss | [1.508695 GA/GA](../programs/CE/) | [0.672149 GWA/GWA](../challenge/CE/) | [0.223760 GWAD/GWAD](../outsiders/CE/) | 0.223760 Fresh 313 ordinary | 0.141616 |
| 75 | BU | Miss | [3.493972 pass](../programs/BU/) | [0.697912 GW/GWD](../challenge/BU/) | [0.220430 GW/GW](../outsiders/BU/) | 0.220430 Fresh 313 ordinary | 0.535343 |
| 76 | P | Miss | [2.599591 pass](../programs/P/) | [0.551814 GW/GW](../challenge/P/) | [0.214933 GWD/GWD](../outsiders/P/) | 0.214933 Fresh 315 ordinary | 0.524204 |
| 77 | CK | Miss | [2.708434 pass](../programs/CK/) | [0.323349 GWA/GWAD](../challenge/CK/) | [0.274372 GWD/GWD](../outsiders/CK/) | 0.213563 Challenge 313 third | 0.144524 |
| 78 | AA | Miss | [6.444427 D/D](../programs/AA/) | [0.640404 GWD/GWD](../challenge/AA/) | [0.211960 GWD/GWD](../outsiders/AA/) | 0.211960 Fresh 315 ordinary | 0.724731 |
| 79 | AE | Miss | [1.622892 G/GW](../programs/AE/) | [0.871553 GW/GW](../challenge/AE/) | [0.205782 GWAD/GWAD](../outsiders/AE/) | 0.205782 Fresh 313 ordinary | 0.129783 |
| 80 | A | Miss | [2.853397 pass](../programs/A/) | [0.481954 GWAD/GWAD](../challenge/A/) | [0.836450 GWD/GWD](../outsiders/A/) | 0.203359 Challenge 315 first | 0.241091 |
| 81 | CF | Miss | [1.941632 G/G](../programs/CF/) | [0.527691 GW/GW](../challenge/CF/) | [0.198288 GWD/GWD](../outsiders/CF/) | 0.198288 Fresh 313 ordinary | 0.541454 |
| 82 | O | Miss | [2.941488 pass](../programs/O/) | [0.810082 GWAD/GWAD](../challenge/O/) | [0.195206 GWAD/GWAD](../outsiders/O/) | 0.195206 Fresh 315 ordinary | 0.081881 |
| 83 | CQ | Miss | [1.874146 G/G](../programs/CQ/) | [1.108521 GA/GA](../challenge/CQ/) | [0.181794 GWA/GWA](../outsiders/CQ/) | 0.181794 Fresh 315 ordinary | 0.139294 |
| 84 | BZ | Miss | [2.773935 pass](../programs/BZ/) | [0.296654 GWA/GWA](../challenge/BZ/) | [0.384329 GWA/GWA](../outsiders/BZ/) | 0.181320 Challenge 315 third | 0.122857 |
| 85 | J | Miss | [3.703300 A/A](../programs/J/) | [0.332195 GWAD/GWAD](../challenge/J/) | [0.512494 GW/GW](../outsiders/J/) | 0.174639 Challenge 315 second | 0.348415 |
| 86 | BI | Miss | [1.805244 A/GA](../programs/BI/) | [0.548271 GWA/GWA](../challenge/BI/) | [0.171565 GW/GW](../outsiders/BI/) | 0.171565 Fresh 315 ordinary | 0.204432 |
| 87 | AT | Miss | [3.440861 pass](../programs/AT/) | [0.328263 GWAD/GWAD](../challenge/AT/) | [0.398526 GWD/GWD](../outsiders/AT/) | 0.158974 Challenge 313 third | 0.247119 |
| 88 | CT | Miss | [1.759052 G/G](../programs/CT/) | [0.354869 GWA/GWAD](../challenge/CT/) | [0.788645 GW/GW](../outsiders/CT/) | 0.153868 Challenge 315 second | 0.034778 |
| 89 | CS | Miss | [2.062635 pass](../programs/CS/) | [0.677159 GW/GW](../challenge/CS/) | [0.151607 GWA/GW](../outsiders/CS/) | 0.151607 Fresh 313 ordinary | 0.431369 |
| 90 | AM | Miss | [2.557073 A/A](../programs/AM/) | [0.491196 GWA/GWA](../challenge/AM/) | [0.147016 GWAD/GWAD](../outsiders/AM/) | 0.147016 Fresh 315 ordinary | 0.100823 |
| 91 | BG | Miss | [3.313642 pass](../programs/BG/) | [0.585063 GW/GW](../challenge/BG/) | [0.145514 GWD/GWD](../outsiders/BG/) | 0.145514 Fresh 313 ordinary | 0.875761 |
| 92 | AJ | Miss | [6.146236 pass](../programs/AJ/) | [0.698289 GWAD/GWAD](../challenge/AJ/) | [0.142320 GWD/GWD](../outsiders/AJ/) | 0.142320 Fresh 313 ordinary | 0.165600 |
| 93 | CH | Miss | [1.975547 GA/·](../programs/CH/) | [0.947401 GWA/GW](../challenge/CH/) | [0.141265 GWAD/GWAD](../outsiders/CH/) | 0.141265 Fresh 315 ordinary | 0.266806 |
| 94 | BQ | Miss | [8.892291 pass](../programs/BQ/) | [0.688657 GWAD/GWAD](../challenge/BQ/) | [0.117309 GWD/GWD](../outsiders/BQ/) | 0.117309 Fresh 315 ordinary | 0.121931 |
| 95 | AI | Miss | [1.944903 ·/G](../programs/AI/) | [0.665480 GW/GW](../challenge/AI/) | [0.115785 GWD/GWD](../outsiders/AI/) | 0.115785 Fresh 313 ordinary | 0.568295 |
| 96 | AQ | Miss | [6.905615 pass](../programs/AQ/) | [0.783211 GWD/GWD](../challenge/AQ/) | [0.114488 GWAD/GWAD](../outsiders/AQ/) | 0.114488 Fresh 313 ordinary | 0.069249 |
| 97 | BA | Miss | [1.084704 GWA/GWA](../programs/BA/) | [0.531984 GWA/GWA](../challenge/BA/) | [0.112190 GWAD/GWAD](../outsiders/BA/) | 0.112190 Fresh 313 ordinary | 0.262980 |
| 98 | AP | Miss | [2.502193 pass](../programs/AP/) | [0.393034 GW/GW](../challenge/AP/) | [0.105940 GWAD/GWAD](../outsiders/AP/) | 0.105940 Fresh 313 ordinary | 0.140312 |
| 99 | V | Miss | [2.108861 A/A](../programs/V/) | [0.870901 GWA/GWA](../challenge/V/) | [0.086595 GWAD/GWAD](../outsiders/V/) | 0.086595 Fresh 313 ordinary | 0.041207 |

## Exclusions and repeated inputs

No exclusions or fresh-panel repeated-seed flags.

## Evidence and limits

The [author](../programs/) and [challenge](../challenge/) code folders contain the raw per-code records. Fresh recordings [py313.json](../outsiders/py313.json), [py315.json](../outsiders/py315.json).

Recorded CPython builds on Darwin arm64, with hash seed 280173

| Panel | 3.13 | 3.15 |
| --- | --- | --- |
| Author | 3.13.18 | 3.15.3 |
| Challenge | 3.13.18 | 3.15.3 |
| Fresh | 3.13.18 | 3.15.3 |

All ratios are within-job comparisons. The stages reuse code, the first two share generators, and peer authors knew the interface. The 14 comparisons are related. No time ratio matches different applications. Verification checks the supplied records and replies. It cannot certify clock readings, rule out common mistakes or establish performance on arbitrary software.
