# One general ranking method against application specialists

Each of the 99 included applications has its own Specialist. Native uses one bundled implementation throughout. The [test plan](PLAN.md) lists the methods and the timing boundary.

## Coverage

All 99 applications participated. There were no exclusions.

Each build contributes 9,900 measured rankings. Each timing covers one call with modules loaded and 2,048 rows in memory. The job value is the median of ten calls. Totals sum those medians. A ratio above one means the named method was faster than Native. Wins, ties and losses compare the unrounded job medians.

| Python | Request | Method | Total ms | Native time ÷ method time | Wins | Ties | Losses |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 | All rows | Pairs | 81.905000 | 0.60238× | 0 | 0 | 99 |
| 3.13.18 | All rows | Buckets | 62.939892 | 0.78389× | 6 | 0 | 93 |
| 3.13.18 | All rows | Portable | 62.105016 | 0.79443× | 7 | 0 | 92 |
| 3.13.18 | All rows | Native | 49.337937 | 1.00000× | — | — | — |
| 3.13.18 | All rows | Specialist | 31.744123 | 1.55424× | 64 | 0 | 35 |
| 3.13.18 | First 16 | Pairs | 81.401833 | 0.24874× | 0 | 0 | 99 |
| 3.13.18 | First 16 | Buckets | 29.946085 | 0.67613× | 17 | 0 | 82 |
| 3.13.18 | First 16 | Portable | 27.338957 | 0.74061× | 8 | 0 | 91 |
| 3.13.18 | First 16 | Native | 20.247519 | 1.00000× | — | — | — |
| 3.13.18 | First 16 | Specialist | 12.197980 | 1.65991× | 72 | 0 | 27 |
| 3.15.3 | All rows | Pairs | 86.588730 | 0.59758× | 0 | 0 | 99 |
| 3.15.3 | All rows | Buckets | 64.398938 | 0.80349× | 7 | 0 | 92 |
| 3.15.3 | All rows | Portable | 63.452977 | 0.81547× | 7 | 0 | 92 |
| 3.15.3 | All rows | Native | 51.744063 | 1.00000× | — | — | — |
| 3.15.3 | All rows | Specialist | 31.607690 | 1.63707× | 68 | 0 | 31 |
| 3.15.3 | First 16 | Pairs | 86.240431 | 0.25412× | 0 | 0 | 99 |
| 3.15.3 | First 16 | Buckets | 31.984611 | 0.68518× | 13 | 0 | 86 |
| 3.15.3 | First 16 | Portable | 25.767709 | 0.85049× | 27 | 0 | 72 |
| 3.15.3 | First 16 | Native | 21.915306 | 1.00000× | — | — | — |
| 3.15.3 | First 16 | Specialist | 12.466086 | 1.75799× | 73 | 0 | 26 |

## Recorded inputs and timings

- [Inputs, source hashes, positions and schedules](jobs.json) `4ce581cd511404c41bb8db7fb6f609fff247f583ada921b391f453cb8845d5de`
- [Python 3.13.18](py313.json) `71e18c6dce8f4640bd4d3381727c13b71bd237f129ed49ff628152f95c430955`
- [Python 3.15.3](py315.json) `6ff49e5331e04c55ebdfefd2129fafe8c8744b978525dfe0a112dc59f0fe3102`

## Every application

The application code opens its generator. The method name opens the specialist source. All five time columns are milliseconds. The last column divides Native time by Specialist time. Rounding is for display only.

### Python 3.13.18 · All rows

| App | Specialist method | Pairs | Buckets | Portable | Native | Specialist | Ratio |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](../ties/cases/development/A.py) | [One integer key for three loading tiers](entries/A.py) | 0.407021 | 0.469875 | 0.442167 | 0.150084 | 0.239500 | 0.62666× |
| [B](../ties/cases/confirmation/B.py) | [Catalogue ranking with a strict cutoff bound](entries/B.py) | 0.425459 | 0.391562 | 0.364770 | 0.095104 | 0.185791 | 0.51189× |
| [C](../ties/cases/confirmation/C.py) | [Partition by performance date and resolve door times on ties](entries/C.py) | 1.008895 | 0.639126 | 0.605062 | 0.407604 | 0.389792 | 1.04570× |
| [D](../ties/cases/confirmation/D.py) | [Ticket offsets with stable urgency groups](entries/D.py) | 0.411874 | 0.468333 | 0.452604 | 0.154584 | 0.176084 | 0.87790× |
| [E](../ties/cases/development/E.py) | [Minimum stock code with deferred dispatch decoding](entries/E.py) | 1.919917 | 0.654000 | 0.629729 | 0.424416 | 0.462375 | 0.91791× |
| [F](../ties/cases/confirmation/F.py) | [Minute slots with stable station tie breaks](entries/F.py) | 0.647042 | 0.491750 | 0.466979 | 0.174479 | 0.165229 | 1.05598× |
| [G](../ties/cases/confirmation/G.py) | [Sampled session cutoff with stable burst ordering](entries/G.py) | 0.518230 | 0.576500 | 0.554875 | 0.360521 | 0.418229 | 0.86202× |
| [H](../ties/cases/confirmation/H.py) | [Conveyor slot sort with local length comparisons](entries/H.py) | 0.315750 | 0.355729 | 0.332041 | 0.133312 | 0.106855 | 1.24760× |
| [I](../ties/cases/development/I.py) | [Stable take buckets and one catalogue sort](entries/I.py) | 0.497646 | 0.577875 | 0.551479 | 0.356438 | 0.275750 | 1.29261× |
| [J](../ties/cases/confirmation/J.py) | [Shortlist map codes before decoding bike counts](entries/J.py) | 1.946292 | 0.694021 | 0.669000 | 0.470166 | 0.535500 | 0.87799× |
| [K](../ties/cases/confirmation/K.py) | [Oven ticket sort with pickup order repair](entries/K.py) | 0.240479 | 0.416333 | 0.393396 | 0.103500 | 0.123479 | 0.83820× |
| [L](../ties/cases/confirmation/L.py) | [Stock buckets followed by a stable part code sort](entries/L.py) | 0.505896 | 0.460417 | 0.444063 | 0.276625 | 0.260147 | 1.06334× |
| [M](../ties/cases/development/M.py) | [Sampled arrival cutoff with shared delay decoding](entries/M.py) | 1.830125 | 1.853875 | 1.834896 | 1.632771 | 0.470333 | 3.47152× |
| [N](../ties/cases/confirmation/N.py) | [Category runs with lazy title comparison](entries/N.py) | 0.662917 | 0.717021 | 0.698291 | 0.536250 | 0.395354 | 1.35638× |
| [O](../ties/cases/confirmation/O.py) | [Frame width buckets and stable slot sort](entries/O.py) | 0.506479 | 0.461521 | 0.449084 | 0.279645 | 0.259021 | 1.07962× |
| [P](../ties/cases/development/P.py) | [Whole price bands from a checked sample cutoff](entries/P.py) | 0.519375 | 0.521667 | 0.508354 | 0.279167 | 0.435042 | 0.64170× |
| [Q](../ties/cases/confirmation/Q.py) | [Service codes in unused window minutes](entries/Q.py) | 0.225271 | 0.344500 | 0.328896 | 0.130375 | 0.106854 | 1.22012× |
| [R](../ties/cases/confirmation/R.py) | [Bucket patterns by yarn total before sorting by code](entries/R.py) | 2.026937 | 1.945062 | 1.955292 | 1.746833 | 0.379084 | 4.60804× |
| [S](../ties/cases/confirmation/S.py) | [Buffered cutoff for practice sessions](entries/S.py) | 0.530896 | 0.462938 | 0.454334 | 0.279334 | 0.350770 | 0.79634× |
| [T](../ties/cases/development/T.py) | [Sampled variety cutoff and stable delivery day buckets](entries/T.py) | 0.576896 | 0.475375 | 0.465083 | 0.294063 | 0.290292 | 1.01299× |
| [U](../ties/cases/confirmation/U.py) | [Shared destination buckets and a stable post sort](entries/U.py) | 0.724125 | 0.697625 | 0.679292 | 0.472230 | 0.270146 | 1.74805× |
| [V](../ties/cases/confirmation/V.py) | [Defer quote parsing until the first design is known](entries/V.py) | 0.786354 | 0.735396 | 0.718021 | 0.549917 | 0.694750 | 0.79153× |
| [W](../ties/cases/confirmation/W.py) | [Weekday buckets with stable start-time groups](entries/W.py) | 0.390479 | 0.239250 | 0.238770 | 0.169458 | 0.123855 | 1.36820× |
| [X](../ties/cases/development/X.py) | [Stable standings by fleet with a partial final fleet](entries/X.py) | 0.853459 | 0.576146 | 0.582646 | 0.503104 | 0.535937 | 0.93874× |
| [Y](../ties/cases/confirmation/Y.py) | [Stable week and fixture buckets with a moving cutoff](entries/Y.py) | 0.424604 | 0.228687 | 0.233250 | 0.166770 | 0.073313 | 2.27479× |
| [Z](../ties/cases/confirmation/Z.py) | [Room buckets with shared booking totals](entries/Z.py) | 2.185334 | 1.931479 | 1.919833 | 1.865458 | 0.887208 | 2.10262× |
| [AA](../ties/cases/confirmation/AA.py) | [Direct crate and arrival minute buckets](entries/AA.py) | 0.503021 | 0.250209 | 0.253708 | 0.186812 | 0.099604 | 1.87555× |
| [AB](../ties/cases/development/AB.py) | [Layer pruning and stable bin lists](entries/AB.py) | 0.368396 | 0.200979 | 0.201063 | 0.157479 | 0.093208 | 1.68953× |
| [AC](../ties/cases/confirmation/AC.py) | [Shared site ordering across pickup days](entries/AC.py) | 0.813167 | 0.656667 | 0.654334 | 0.656250 | 0.276000 | 2.37772× |
| [AD](../ties/cases/confirmation/AD.py) | [Season groups and stable stock margin buckets](entries/AD.py) | 0.929688 | 0.717208 | 0.715750 | 0.645000 | 0.415771 | 1.55133× |
| [AE](../ties/cases/development/AE.py) | [Window buckets with stable wall groups](entries/AE.py) | 0.566354 | 0.294271 | 0.296250 | 0.315084 | 0.203375 | 1.54928× |
| [AF](../ties/cases/confirmation/AF.py) | [Stable filament buckets with shared duration parsing](entries/AF.py) | 1.835312 | 1.693917 | 1.709125 | 1.620000 | 0.612375 | 2.64544× |
| [AG](../ties/cases/confirmation/AG.py) | [Camera model aliases with stable condition buckets](entries/AG.py) | 1.079354 | 0.788646 | 0.792416 | 0.800542 | 0.239791 | 3.33849× |
| [AH](../ties/cases/confirmation/AH.py) | [File-first selection with deferred diagnostic parsing](entries/AH.py) | 2.341521 | 0.894020 | 0.860313 | 0.650813 | 0.833771 | 0.78057× |
| [AI](../ties/cases/development/AI.py) | [Group aisles before sorting by order number](entries/AI.py) | 0.212917 | 0.364584 | 0.345770 | 0.131104 | 0.117083 | 1.11975× |
| [AJ](../ties/cases/confirmation/AJ.py) | [Stable accession shortlist with a replacement budget](entries/AJ.py) | 0.523563 | 0.590792 | 0.570375 | 0.367084 | 0.425312 | 0.86309× |
| [AK](../ties/cases/confirmation/AK.py) | [Relay seeding with club checks on tied times](entries/AK.py) | 0.791354 | 0.570187 | 0.536688 | 0.215084 | 0.336209 | 0.63973× |
| [AL](../ties/cases/confirmation/AL.py) | [Chapter sorting with page range checks only on ties](entries/AL.py) | 0.502125 | 0.460146 | 0.434480 | 0.144501 | 0.162312 | 0.89026× |
| [AM](../ties/cases/development/AM.py) | [Verified lake level cutoff and stable integer sorts](entries/AM.py) | 0.429604 | 0.488771 | 0.465083 | 0.156979 | 0.187229 | 0.83843× |
| [AN](../ties/cases/confirmation/AN.py) | [Ticket sort with receipt line lookup on ties](entries/AN.py) | 1.847584 | 0.675709 | 0.646083 | 0.340187 | 0.293376 | 1.15956× |
| [AO](../ties/cases/confirmation/AO.py) | [Group panel tag aliases before sorting by site](entries/AO.py) | 0.593291 | 0.505958 | 0.479812 | 0.176334 | 0.244021 | 0.72262× |
| [AP](../ties/cases/confirmation/AP.py) | [Sampled ticket cutoff with stable boundary ties](entries/AP.py) | 0.417312 | 0.479563 | 0.454626 | 0.154708 | 0.314812 | 0.49143× |
| [AQ](../ties/cases/development/AQ.py) | [Section buckets and lazy spine ordering](entries/AQ.py) | 0.819646 | 0.619771 | 0.598333 | 0.396062 | 0.434354 | 0.91184× |
| [AR](../ties/cases/confirmation/AR.py) | [Verify time order and sort routes within tied minutes](entries/AR.py) | 0.191875 | 0.375688 | 0.352521 | 0.134396 | 0.092021 | 1.46050× |
| [AS](../ties/cases/confirmation/AS.py) | [Zone selection with case-folded initial buckets](entries/AS.py) | 0.964750 | 0.703708 | 0.696979 | 0.590291 | 0.711313 | 0.82986× |
| [AT](../ties/cases/confirmation/AT.py) | [Shift start buckets and stable reporting point sort](entries/AT.py) | 1.024166 | 0.730229 | 0.717562 | 0.556500 | 0.298750 | 1.86276× |
| [AU](../ties/cases/development/AU.py) | [Pack platform and arrival minute into one key](entries/AU.py) | 0.475396 | 0.340666 | 0.340583 | 0.186208 | 0.258958 | 0.71907× |
| [AV](../ties/cases/confirmation/AV.py) | [Night cutoff and batched star width decoding](entries/AV.py) | 1.868041 | 1.339000 | 1.328437 | 1.169021 | 0.680542 | 1.71778× |
| [AW](../ties/cases/confirmation/AW.py) | [Shared route buckets for the earliest release](entries/AW.py) | 0.788187 | 0.581542 | 0.568813 | 0.465708 | 0.409313 | 1.13778× |
| [AX](../ties/cases/development/AX.py) | [Lightness buckets and a stable sort for custom dye requests](entries/AX.py) | 0.342875 | 0.293791 | 0.276666 | 0.175521 | 0.094062 | 1.86600× |
| [AY](../ties/cases/confirmation/AY.py) | [Bowling leader scan with a deferred playoff score](entries/AY.py) | 0.772979 | 0.541146 | 0.533041 | 0.355063 | 0.491667 | 0.72216× |
| [AZ](../ties/cases/confirmation/AZ.py) | [Buoy buckets followed by a stable tide sort](entries/AZ.py) | 0.431459 | 0.335896 | 0.326647 | 0.181479 | 0.147063 | 1.23403× |
| [BA](../ties/cases/confirmation/BA.py) | [Stable shipper groups with shared waybill mass buckets](entries/BA.py) | 1.864583 | 1.358604 | 1.352917 | 1.185667 | 0.350104 | 3.38661× |
| [BB](../ties/cases/development/BB.py) | [Unused recipes first with stable cooking time buckets](entries/BB.py) | 0.436980 | 0.350625 | 0.344187 | 0.190979 | 0.203333 | 0.93924× |
| [BC](../ties/cases/confirmation/BC.py) | [Weight buckets and a stable sort for delayed pickups](entries/BC.py) | 0.427250 | 0.353938 | 0.341062 | 0.188728 | 0.172708 | 1.09276× |
| [BD](../ties/cases/confirmation/BD.py) | [Stable tank groups with shared playback decoding](entries/BD.py) | 1.947021 | 1.807312 | 1.823625 | 1.754687 | 0.348334 | 5.03738× |
| [BE](../ties/cases/confirmation/BE.py) | [Deferred gift title comparison by match tier](entries/BE.py) | 0.882270 | 0.667396 | 0.664979 | 0.634062 | 0.614125 | 1.03246× |
| [BF](../ties/cases/development/BF.py) | [Stable frame ordering within render batches](entries/BF.py) | 0.475855 | 0.230979 | 0.232125 | 0.159937 | 0.148001 | 1.08065× |
| [BG](../ties/cases/confirmation/BG.py) | [District prefixes with local defect sorting](entries/BG.py) | 0.426187 | 0.326188 | 0.323541 | 0.246541 | 0.268479 | 0.91829× |
| [BH](../ties/cases/confirmation/BH.py) | [Group by model and sort only the requested groups](entries/BH.py) | 0.511625 | 0.233542 | 0.234708 | 0.160042 | 0.153708 | 1.04120× |
| [BI](../ties/cases/confirmation/BI.py) | [Stable suffix groups with deferred block counts](entries/BI.py) | 0.629333 | 0.345854 | 0.347146 | 0.270167 | 0.304354 | 0.88767× |
| [BJ](../ties/cases/development/BJ.py) | [Trade package buckets with stable cost ordering](entries/BJ.py) | 0.575937 | 0.270103 | 0.264479 | 0.186084 | 0.173104 | 1.07498× |
| [BK](../ties/cases/confirmation/BK.py) | [Stable tile buckets by sheet and local row](entries/BK.py) | 0.565937 | 0.241437 | 0.243395 | 0.166813 | 0.147291 | 1.13253× |
| [BL](../ties/cases/confirmation/BL.py) | [Stable bird name and walk buckets](entries/BL.py) | 0.784479 | 0.527396 | 0.533583 | 0.503459 | 0.160646 | 3.13396× |
| [BM](../ties/cases/development/BM.py) | [Two-ended aisle cutoff and stable stock selection](entries/BM.py) | 0.935063 | 0.817729 | 0.822500 | 0.732459 | 0.786687 | 0.93107× |
| [BN](../ties/cases/confirmation/BN.py) | [Market date groups with stable unloading windows](entries/BN.py) | 0.579750 | 0.243312 | 0.247917 | 0.166166 | 0.160104 | 1.03787× |
| [BO](../ties/cases/confirmation/BO.py) | [Stable weekly view buckets for help articles](entries/BO.py) | 0.617563 | 0.403270 | 0.401438 | 0.306916 | 0.262916 | 1.16736× |
| [BP](../ties/cases/confirmation/BP.py) | [Stable cutoff for rehearsal room quotes](entries/BP.py) | 0.476708 | 0.263875 | 0.274625 | 0.190333 | 0.155541 | 1.22368× |
| [BQ](../ties/cases/development/BQ.py) | [Stable glaze buckets by recipe and net mass](entries/BQ.py) | 2.026625 | 1.851479 | 1.857104 | 1.781062 | 0.296437 | 6.00823× |
| [BR](../ties/cases/confirmation/BR.py) | [Single hall check for stable booth ranking](entries/BR.py) | 0.476687 | 0.274270 | 0.274833 | 0.193854 | 0.161605 | 1.19956× |
| [BS](../ties/cases/confirmation/BS.py) | [Round-one cutoff and stable award buckets](entries/BS.py) | 0.372541 | 0.231354 | 0.232042 | 0.178125 | 0.049646 | 3.58790× |
| [BT](../ties/cases/confirmation/BT.py) | [Shared assembly label buckets by cut length](entries/BT.py) | 0.889375 | 0.710688 | 0.707187 | 0.740479 | 0.150583 | 4.91742× |
| [BU](../ties/cases/development/BU.py) | [Stable meter differences within each interval](entries/BU.py) | 0.802709 | 0.579313 | 0.580208 | 0.495084 | 0.476313 | 1.03941× |
| [BV](../ties/cases/confirmation/BV.py) | [Skip rental count comparisons after finding an unused pack](entries/BV.py) | 0.407542 | 0.241979 | 0.241208 | 0.180146 | 0.096167 | 1.87327× |
| [BW](../ties/cases/confirmation/BW.py) | [Stable reel groups with direct scan number extraction](entries/BW.py) | 1.896958 | 1.688729 | 1.695791 | 1.651313 | 0.606042 | 2.72475× |
| [BX](../ties/cases/confirmation/BX.py) | [Stable paper size buckets with a raw label lookup](entries/BX.py) | 0.690604 | 0.530417 | 0.531980 | 0.583812 | 0.096708 | 6.03686× |
| [BY](../ties/cases/development/BY.py) | [Stable item buckets for one recycling stream](entries/BY.py) | 0.418375 | 0.319417 | 0.316521 | 0.313604 | 0.071542 | 4.38350× |
| [BZ](../ties/cases/confirmation/BZ.py) | [Hex colour buckets with stable arm ordering](entries/BZ.py) | 0.477604 | 0.308812 | 0.300250 | 0.196500 | 0.282979 | 0.69440× |
| [CA](../ties/cases/confirmation/CA.py) | [Stable trainset ordering by minute of day](entries/CA.py) | 0.426063 | 0.285355 | 0.278813 | 0.162917 | 0.244791 | 0.66553× |
| [CB](../ties/cases/confirmation/CB.py) | [Lowest berth with deferred commodity normalization](entries/CB.py) | 0.537000 | 0.526667 | 0.519833 | 0.419542 | 0.285896 | 1.46746× |
| [CC](../ties/cases/development/CC.py) | [Stable paint panel ranking with a distance suffix](entries/CC.py) | 1.086563 | 0.842666 | 0.834000 | 0.741250 | 0.477459 | 1.55249× |
| [CD](../ties/cases/confirmation/CD.py) | [Verified scene cutoff with stable field sorts](entries/CD.py) | 0.473708 | 0.334708 | 0.328771 | 0.199959 | 0.326708 | 0.61204× |
| [CE](../ties/cases/confirmation/CE.py) | [Group bins by product and share stock report decoding](entries/CE.py) | 1.979146 | 1.771104 | 1.765229 | 1.679625 | 0.543083 | 3.09276× |
| [CF](../ties/cases/development/CF.py) | [Group fitting aliases before sorting by connector size](entries/CF.py) | 0.700646 | 0.468625 | 0.459917 | 0.357063 | 0.328209 | 1.08791× |
| [CG](../ties/cases/confirmation/CG.py) | [Verified star cutoff for campaign unlocks](entries/CG.py) | 0.440958 | 0.300812 | 0.296666 | 0.179605 | 0.244250 | 0.73533× |
| [CH](../ties/cases/confirmation/CH.py) | [Packed book numbers and active hold days](entries/CH.py) | 0.381167 | 0.361499 | 0.353625 | 0.261375 | 0.275062 | 0.95024× |
| [CI](../ties/cases/confirmation/CI.py) | [Interleaved forecast buckets by station](entries/CI.py) | 0.410146 | 0.279333 | 0.271062 | 0.157145 | 0.223062 | 0.70449× |
| [CJ](../ties/cases/development/CJ.py) | [Heap cutoff with stable survey field groups](entries/CJ.py) | 2.318687 | 2.235104 | 2.215208 | 2.093188 | 0.391188 | 5.35086× |
| [CK](../ties/cases/confirmation/CK.py) | [Tea offers grouped by base with shared case weights](entries/CK.py) | 1.134645 | 0.879292 | 0.883687 | 0.802312 | 0.585021 | 1.37143× |
| [CL](../ties/cases/confirmation/CL.py) | [Stable wait ranking by ski lift report source](entries/CL.py) | 0.504646 | 0.275604 | 0.274417 | 0.193938 | 0.177375 | 1.09338× |
| [CM](../ties/cases/confirmation/CM.py) | [Service tiers and fixed-width print ticket keys](entries/CM.py) | 2.041980 | 1.840291 | 1.837854 | 1.762771 | 0.827041 | 2.13142× |
| [CN](../ties/cases/development/CN.py) | [Stable rack runs with local supplier code sorting](entries/CN.py) | 0.723729 | 0.491250 | 0.483666 | 0.503188 | 0.419458 | 1.19961× |
| [CO](../ties/cases/confirmation/CO.py) | [Sort garden sign panels by post within each colour](entries/CO.py) | 0.501583 | 0.274833 | 0.273229 | 0.193709 | 0.188354 | 1.02843× |
| [CP](../ties/cases/confirmation/CP.py) | [Select toy trains within car count groups](entries/CP.py) | 0.622645 | 0.387583 | 0.387542 | 0.312417 | 0.365167 | 0.85555× |
| [CQ](../ties/cases/confirmation/CQ.py) | [Checkpoint groups and elapsed time bands](entries/CQ.py) | 0.459813 | 0.263188 | 0.263375 | 0.180979 | 0.190105 | 0.95200× |
| [CR](../ties/cases/development/CR.py) | [District buckets with direct traffic count parsing](entries/CR.py) | 1.983291 | 1.770042 | 1.762479 | 1.685855 | 0.730708 | 2.30715× |
| [CS](../ties/cases/confirmation/CS.py) | [Select rolls using the minimum cut dimensions](entries/CS.py) | 0.513791 | 0.264416 | 0.265188 | 0.188792 | 0.252750 | 0.74695× |
| [CT](../ties/cases/confirmation/CT.py) | [Stable cart order within loading waves](entries/CT.py) | 0.519896 | 0.275979 | 0.274979 | 0.198521 | 0.180624 | 1.09908× |
| [CU](../ties/cases/development/CU.py) | [Watering schedule with a partial radix sort](entries/CU.py) | 1.027645 | 0.754396 | 0.758458 | 0.766354 | 0.707375 | 1.08338× |

### Python 3.13.18 · First 16

| App | Specialist method | Pairs | Buckets | Portable | Native | Specialist | Ratio |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](../ties/cases/development/A.py) | [One integer key for three loading tiers](entries/A.py) | 0.428459 | 0.283083 | 0.119354 | 0.078312 | 0.127375 | 0.61482× |
| [B](../ties/cases/confirmation/B.py) | [Catalogue ranking with a strict cutoff bound](entries/B.py) | 0.438812 | 0.176667 | 0.091791 | 0.070479 | 0.026583 | 2.65123× |
| [C](../ties/cases/confirmation/C.py) | [Partition by performance date and resolve door times on ties](entries/C.py) | 0.999708 | 0.379104 | 0.109479 | 0.086312 | 0.070375 | 1.22646× |
| [D](../ties/cases/confirmation/D.py) | [Ticket offsets with stable urgency groups](entries/D.py) | 0.400292 | 0.265875 | 0.113479 | 0.074417 | 0.118291 | 0.62910× |
| [E](../ties/cases/development/E.py) | [Minimum stock code with deferred dispatch decoding](entries/E.py) | 1.914667 | 0.363333 | 0.106730 | 0.085875 | 0.218041 | 0.39385× |
| [F](../ties/cases/confirmation/F.py) | [Minute slots with stable station tie breaks](entries/F.py) | 0.646458 | 0.279375 | 0.110562 | 0.076166 | 0.164458 | 0.46314× |
| [G](../ties/cases/confirmation/G.py) | [Sampled session cutoff with stable burst ordering](entries/G.py) | 0.508813 | 0.361750 | 0.108666 | 0.085354 | 0.072166 | 1.18274× |
| [H](../ties/cases/confirmation/H.py) | [Conveyor slot sort with local length comparisons](entries/H.py) | 0.314250 | 0.146625 | 0.419000 | 0.148812 | 0.022229 | 6.69435× |
| [I](../ties/cases/development/I.py) | [Stable take buckets and one catalogue sort](entries/I.py) | 0.491229 | 0.355104 | 0.109500 | 0.085000 | 0.128271 | 0.66266× |
| [J](../ties/cases/confirmation/J.py) | [Shortlist map codes before decoding bike counts](entries/J.py) | 1.940812 | 0.358542 | 0.106583 | 0.086105 | 0.069604 | 1.23706× |
| [K](../ties/cases/confirmation/K.py) | [Oven ticket sort with pickup order repair](entries/K.py) | 0.230937 | 0.209291 | 0.086354 | 0.080583 | 0.046792 | 1.72215× |
| [L](../ties/cases/confirmation/L.py) | [Stock buckets followed by a stable part code sort](entries/L.py) | 0.496937 | 0.231209 | 0.109646 | 0.086105 | 0.128646 | 0.66931× |
| [M](../ties/cases/development/M.py) | [Sampled arrival cutoff with shared delay decoding](entries/M.py) | 1.827521 | 0.198563 | 0.119729 | 0.085938 | 0.048750 | 1.76282× |
| [N](../ties/cases/confirmation/N.py) | [Category runs with lazy title comparison](entries/N.py) | 0.660417 | 0.125896 | 0.326750 | 0.140292 | 0.022833 | 6.14413× |
| [O](../ties/cases/confirmation/O.py) | [Frame width buckets and stable slot sort](entries/O.py) | 0.500125 | 0.236124 | 0.110500 | 0.087583 | 0.259188 | 0.33791× |
| [P](../ties/cases/development/P.py) | [Whole price bands from a checked sample cutoff](entries/P.py) | 0.512749 | 0.233625 | 0.134104 | 0.108500 | 0.051000 | 2.12745× |
| [Q](../ties/cases/confirmation/Q.py) | [Service codes in unused window minutes](entries/Q.py) | 0.220209 | 0.126708 | 0.085042 | 0.068958 | 0.085042 | 0.81087× |
| [R](../ties/cases/confirmation/R.py) | [Bucket patterns by yarn total before sorting by code](entries/R.py) | 1.981688 | 0.258250 | 0.123208 | 0.102396 | 0.114417 | 0.89494× |
| [S](../ties/cases/confirmation/S.py) | [Buffered cutoff for practice sessions](entries/S.py) | 0.521605 | 0.236041 | 0.109250 | 0.089813 | 0.063437 | 1.41576× |
| [T](../ties/cases/development/T.py) | [Sampled variety cutoff and stable delivery day buckets](entries/T.py) | 0.568125 | 0.249084 | 0.116750 | 0.095833 | 0.066062 | 1.45064× |
| [U](../ties/cases/confirmation/U.py) | [Shared destination buckets and a stable post sort](entries/U.py) | 0.707188 | 0.211875 | 0.122125 | 0.085812 | 0.259792 | 0.33031× |
| [V](../ties/cases/confirmation/V.py) | [Defer quote parsing until the first design is known](entries/V.py) | 0.788166 | 0.230021 | 0.108688 | 0.090958 | 0.175480 | 0.51834× |
| [W](../ties/cases/confirmation/W.py) | [Weekday buckets with stable start-time groups](entries/W.py) | 0.376104 | 0.111770 | 0.107458 | 0.087521 | 0.103083 | 0.84903× |
| [X](../ties/cases/development/X.py) | [Stable standings by fleet with a partial final fleet](entries/X.py) | 0.848500 | 0.174375 | 0.185167 | 0.186584 | 0.126896 | 1.47037× |
| [Y](../ties/cases/confirmation/Y.py) | [Stable week and fixture buckets with a moving cutoff](entries/Y.py) | 0.414959 | 0.107563 | 0.110958 | 0.113437 | 0.038417 | 2.95279× |
| [Z](../ties/cases/confirmation/Z.py) | [Room buckets with shared booking totals](entries/Z.py) | 2.196209 | 0.323916 | 0.326000 | 0.351792 | 0.158333 | 2.22185× |
| [AA](../ties/cases/confirmation/AA.py) | [Direct crate and arrival minute buckets](entries/AA.py) | 0.484687 | 0.113250 | 0.122500 | 0.117730 | 0.083042 | 1.41772× |
| [AB](../ties/cases/development/AB.py) | [Layer pruning and stable bin lists](entries/AB.py) | 0.365958 | 0.110583 | 0.121083 | 0.111625 | 0.096604 | 1.15549× |
| [AC](../ties/cases/confirmation/AC.py) | [Shared site ordering across pickup days](entries/AC.py) | 0.810063 | 0.198375 | 0.252292 | 0.163395 | 0.143603 | 1.13782× |
| [AD](../ties/cases/confirmation/AD.py) | [Season groups and stable stock margin buckets](entries/AD.py) | 0.913520 | 0.246521 | 0.263605 | 0.226625 | 0.127272 | 1.78064× |
| [AE](../ties/cases/development/AE.py) | [Window buckets with stable wall groups](entries/AE.py) | 0.556145 | 0.123938 | 0.132771 | 0.117625 | 0.061875 | 1.90101× |
| [AF](../ties/cases/confirmation/AF.py) | [Stable filament buckets with shared duration parsing](entries/AF.py) | 1.795270 | 0.275667 | 0.277646 | 0.261458 | 0.116583 | 2.24268× |
| [AG](../ties/cases/confirmation/AG.py) | [Camera model aliases with stable condition buckets](entries/AG.py) | 1.043625 | 0.166563 | 0.167875 | 0.165875 | 0.085771 | 1.93393× |
| [AH](../ties/cases/confirmation/AH.py) | [File-first selection with deferred diagnostic parsing](entries/AH.py) | 2.416041 | 0.475355 | 0.129833 | 0.102333 | 0.203937 | 0.50179× |
| [AI](../ties/cases/development/AI.py) | [Group aisles before sorting by order number](entries/AI.py) | 0.199563 | 0.151500 | 0.425959 | 0.155271 | 0.107938 | 1.43853× |
| [AJ](../ties/cases/confirmation/AJ.py) | [Stable accession shortlist with a replacement budget](entries/AJ.py) | 0.520583 | 0.372291 | 0.111687 | 0.087813 | 0.059062 | 1.48677× |
| [AK](../ties/cases/confirmation/AK.py) | [Relay seeding with club checks on tied times](entries/AK.py) | 0.790562 | 0.303687 | 0.116333 | 0.076625 | 0.165083 | 0.46416× |
| [AL](../ties/cases/confirmation/AL.py) | [Chapter sorting with page range checks only on ties](entries/AL.py) | 0.502229 | 0.202479 | 0.088979 | 0.080937 | 0.036812 | 2.19864× |
| [AM](../ties/cases/development/AM.py) | [Verified lake level cutoff and stable integer sorts](entries/AM.py) | 0.420042 | 0.278604 | 0.112854 | 0.075375 | 0.046229 | 1.63047× |
| [AN](../ties/cases/confirmation/AN.py) | [Ticket sort with receipt line lookup on ties](entries/AN.py) | 1.852354 | 0.278417 | 0.110167 | 0.075354 | 0.160354 | 0.46992× |
| [AO](../ties/cases/confirmation/AO.py) | [Group panel tag aliases before sorting by site](entries/AO.py) | 0.580021 | 0.271751 | 0.113437 | 0.076146 | 0.150334 | 0.50651× |
| [AP](../ties/cases/confirmation/AP.py) | [Sampled ticket cutoff with stable boundary ties](entries/AP.py) | 0.409479 | 0.273771 | 0.111876 | 0.075479 | 0.054480 | 1.38546× |
| [AQ](../ties/cases/development/AQ.py) | [Section buckets and lazy spine ordering](entries/AQ.py) | 0.814688 | 0.365979 | 0.115250 | 0.090188 | 0.093458 | 0.96501× |
| [AR](../ties/cases/confirmation/AR.py) | [Verify time order and sort routes within tied minutes](entries/AR.py) | 0.400188 | 0.201042 | 1.076021 | 0.167333 | 0.084666 | 1.97640× |
| [AS](../ties/cases/confirmation/AS.py) | [Zone selection with case-folded initial buckets](entries/AS.py) | 0.960896 | 0.580812 | 0.543562 | 0.396792 | 0.231479 | 1.71416× |
| [AT](../ties/cases/confirmation/AT.py) | [Shift start buckets and stable reporting point sort](entries/AT.py) | 1.028000 | 0.600979 | 0.564562 | 0.479938 | 0.214875 | 2.23356× |
| [AU](../ties/cases/development/AU.py) | [Pack platform and arrival minute into one key](entries/AU.py) | 0.462854 | 0.266521 | 0.249729 | 0.158229 | 0.128312 | 1.23315× |
| [AV](../ties/cases/confirmation/AV.py) | [Night cutoff and batched star width decoding](entries/AV.py) | 1.860834 | 1.108313 | 1.074105 | 0.996563 | 0.292125 | 3.41143× |
| [AW](../ties/cases/confirmation/AW.py) | [Shared route buckets for the earliest release](entries/AW.py) | 0.782854 | 0.472771 | 0.426583 | 0.308584 | 0.186917 | 1.65091× |
| [AX](../ties/cases/development/AX.py) | [Lightness buckets and a stable sort for custom dye requests](entries/AX.py) | 0.317750 | 0.190688 | 0.325292 | 0.168916 | 0.061292 | 2.75593× |
| [AY](../ties/cases/confirmation/AY.py) | [Bowling leader scan with a deferred playoff score](entries/AY.py) | 0.763396 | 0.442729 | 0.388396 | 0.317229 | 0.360396 | 0.88022× |
| [AZ](../ties/cases/confirmation/AZ.py) | [Buoy buckets followed by a stable tide sort](entries/AZ.py) | 0.423729 | 0.165542 | 0.110084 | 0.073166 | 0.141813 | 0.51594× |
| [BA](../ties/cases/confirmation/BA.py) | [Stable shipper groups with shared waybill mass buckets](entries/BA.py) | 1.870812 | 1.117438 | 1.123042 | 1.012666 | 0.252104 | 4.01686× |
| [BB](../ties/cases/development/BB.py) | [Unused recipes first with stable cooking time buckets](entries/BB.py) | 0.433875 | 0.266541 | 0.229792 | 0.158667 | 0.065604 | 2.41856× |
| [BC](../ties/cases/confirmation/BC.py) | [Weight buckets and a stable sort for delayed pickups](entries/BC.py) | 0.423876 | 0.262605 | 0.224979 | 0.156938 | 0.105646 | 1.48550× |
| [BD](../ties/cases/confirmation/BD.py) | [Stable tank groups with shared playback decoding](entries/BD.py) | 1.908604 | 0.147333 | 0.226980 | 0.160395 | 0.099792 | 1.60730× |
| [BE](../ties/cases/confirmation/BE.py) | [Deferred gift title comparison by match tier](entries/BE.py) | 0.873521 | 0.105688 | 0.104625 | 0.099020 | 0.062750 | 1.57802× |
| [BF](../ties/cases/development/BF.py) | [Stable frame ordering within render batches](entries/BF.py) | 0.470750 | 0.098937 | 0.096729 | 0.090666 | 0.055479 | 1.63425× |
| [BG](../ties/cases/confirmation/BG.py) | [District prefixes with local defect sorting](entries/BG.py) | 0.416542 | 0.099271 | 0.086167 | 0.075396 | 0.024521 | 3.07479× |
| [BH](../ties/cases/confirmation/BH.py) | [Group by model and sort only the requested groups](entries/BH.py) | 0.503916 | 0.104959 | 0.102208 | 0.114334 | 0.062354 | 1.83362× |
| [BI](../ties/cases/confirmation/BI.py) | [Stable suffix groups with deferred block counts](entries/BI.py) | 0.620708 | 0.106125 | 0.100792 | 0.114542 | 0.062937 | 1.81992× |
| [BJ](../ties/cases/development/BJ.py) | [Trade package buckets with stable cost ordering](entries/BJ.py) | 0.569708 | 0.107730 | 0.099146 | 0.111562 | 0.062937 | 1.77261× |
| [BK](../ties/cases/confirmation/BK.py) | [Stable tile buckets by sheet and local row](entries/BK.py) | 0.555333 | 0.106438 | 0.103375 | 0.118291 | 0.123208 | 0.96009× |
| [BL](../ties/cases/confirmation/BL.py) | [Stable bird name and walk buckets](entries/BL.py) | 0.774375 | 0.102500 | 0.101417 | 0.095896 | 0.149062 | 0.64333× |
| [BM](../ties/cases/development/BM.py) | [Two-ended aisle cutoff and stable stock selection](entries/BM.py) | 0.936791 | 0.116750 | 0.201042 | 0.131917 | 0.043167 | 3.05597× |
| [BN](../ties/cases/confirmation/BN.py) | [Market date groups with stable unloading windows](entries/BN.py) | 0.567272 | 0.112917 | 0.104813 | 0.114895 | 0.065750 | 1.74746× |
| [BO](../ties/cases/confirmation/BO.py) | [Stable weekly view buckets for help articles](entries/BO.py) | 0.603271 | 0.387020 | 0.428021 | 0.244291 | 0.231375 | 1.05583× |
| [BP](../ties/cases/confirmation/BP.py) | [Stable cutoff for rehearsal room quotes](entries/BP.py) | 0.469834 | 0.269354 | 0.327188 | 0.136187 | 0.089708 | 1.51812× |
| [BQ](../ties/cases/development/BQ.py) | [Stable glaze buckets by recipe and net mass](entries/BQ.py) | 1.938250 | 1.758458 | 1.802771 | 1.647229 | 0.264354 | 6.23115× |
| [BR](../ties/cases/confirmation/BR.py) | [Single hall check for stable booth ranking](entries/BR.py) | 0.476938 | 0.275292 | 0.314479 | 0.134876 | 0.087480 | 1.54180× |
| [BS](../ties/cases/confirmation/BS.py) | [Round-one cutoff and stable award buckets](entries/BS.py) | 0.363250 | 0.223687 | 0.271854 | 0.127521 | 0.003916 | 32.55994× |
| [BT](../ties/cases/confirmation/BT.py) | [Shared assembly label buckets by cut length](entries/BT.py) | 0.882812 | 0.707271 | 0.759541 | 0.518397 | 0.143104 | 3.62250× |
| [BU](../ties/cases/development/BU.py) | [Stable meter differences within each interval](entries/BU.py) | 0.802771 | 0.578937 | 0.628938 | 0.444667 | 0.368667 | 1.20615× |
| [BV](../ties/cases/confirmation/BV.py) | [Skip rental count comparisons after finding an unused pack](entries/BV.py) | 0.402833 | 0.240980 | 0.295604 | 0.127271 | 0.082021 | 1.55169× |
| [BW](../ties/cases/confirmation/BW.py) | [Stable reel groups with direct scan number extraction](entries/BW.py) | 1.898021 | 1.699791 | 1.732437 | 1.601062 | 0.511188 | 3.13204× |
| [BX](../ties/cases/confirmation/BX.py) | [Stable paper size buckets with a raw label lookup](entries/BX.py) | 0.689333 | 0.523646 | 0.573291 | 0.375375 | 0.087291 | 4.30025× |
| [BY](../ties/cases/development/BY.py) | [Stable item buckets for one recycling stream](entries/BY.py) | 0.405750 | 0.310021 | 0.348355 | 0.134375 | 0.062959 | 2.13434× |
| [BZ](../ties/cases/confirmation/BZ.py) | [Hex colour buckets with stable arm ordering](entries/BZ.py) | 0.478187 | 0.153312 | 0.104896 | 0.087896 | 0.071563 | 1.22824× |
| [CA](../ties/cases/confirmation/CA.py) | [Stable trainset ordering by minute of day](entries/CA.py) | 0.414917 | 0.129000 | 0.105875 | 0.076083 | 0.124063 | 0.61327× |
| [CB](../ties/cases/confirmation/CB.py) | [Lowest berth with deferred commodity normalization](entries/CB.py) | 0.532500 | 0.114292 | 0.088791 | 0.072458 | 0.086938 | 0.83346× |
| [CC](../ties/cases/development/CC.py) | [Stable paint panel ranking with a distance suffix](entries/CC.py) | 1.078437 | 0.173354 | 0.116479 | 0.101021 | 0.120750 | 0.83661× |
| [CD](../ties/cases/confirmation/CD.py) | [Verified scene cutoff with stable field sorts](entries/CD.py) | 0.461729 | 0.159688 | 0.120396 | 0.090521 | 0.058500 | 1.54737× |
| [CE](../ties/cases/confirmation/CE.py) | [Group bins by product and share stock report decoding](entries/CE.py) | 1.964146 | 0.173020 | 0.112021 | 0.098104 | 0.147563 | 0.66483× |
| [CF](../ties/cases/development/CF.py) | [Group fitting aliases before sorting by connector size](entries/CF.py) | 0.693041 | 0.163250 | 0.105917 | 0.090396 | 0.159376 | 0.56719× |
| [CG](../ties/cases/confirmation/CG.py) | [Verified star cutoff for campaign unlocks](entries/CG.py) | 0.428916 | 0.148605 | 0.114917 | 0.081333 | 0.045375 | 1.79246× |
| [CH](../ties/cases/confirmation/CH.py) | [Packed book numbers and active hold days](entries/CH.py) | 0.379584 | 0.117230 | 0.274479 | 0.139458 | 0.026187 | 5.32537× |
| [CI](../ties/cases/confirmation/CI.py) | [Interleaved forecast buckets by station](entries/CI.py) | 0.402834 | 0.126854 | 0.104625 | 0.074999 | 0.113979 | 0.65801× |
| [CJ](../ties/cases/development/CJ.py) | [Heap cutoff with stable survey field groups](entries/CJ.py) | 2.320895 | 0.172563 | 0.136730 | 0.106480 | 0.083376 | 1.27711× |
| [CK](../ties/cases/confirmation/CK.py) | [Tea offers grouped by base with shared case weights](entries/CK.py) | 1.137792 | 0.679542 | 0.717187 | 0.602958 | 0.369000 | 1.63403× |
| [CL](../ties/cases/confirmation/CL.py) | [Stable wait ranking by ski lift report source](entries/CL.py) | 0.499958 | 0.257312 | 0.303000 | 0.138209 | 0.094854 | 1.45707× |
| [CM](../ties/cases/confirmation/CM.py) | [Service tiers and fixed-width print ticket keys](entries/CM.py) | 2.028354 | 0.124021 | 0.146708 | 0.110834 | 0.029646 | 3.73857× |
| [CN](../ties/cases/development/CN.py) | [Stable rack runs with local supplier code sorting](entries/CN.py) | 0.728209 | 0.324042 | 0.380771 | 0.237396 | 0.188000 | 1.26274× |
| [CO](../ties/cases/confirmation/CO.py) | [Sort garden sign panels by post within each colour](entries/CO.py) | 0.493688 | 0.111604 | 0.124021 | 0.104833 | 0.060375 | 1.73637× |
| [CP](../ties/cases/confirmation/CP.py) | [Select toy trains within car count groups](entries/CP.py) | 0.613021 | 0.106333 | 0.120313 | 0.108583 | 0.078375 | 1.38544× |
| [CQ](../ties/cases/confirmation/CQ.py) | [Checkpoint groups and elapsed time bands](entries/CQ.py) | 0.450042 | 0.208541 | 0.242312 | 0.113250 | 0.096396 | 1.17484× |
| [CR](../ties/cases/development/CR.py) | [District buckets with direct traffic count parsing](entries/CR.py) | 1.983667 | 1.337896 | 1.372605 | 1.274750 | 0.487479 | 2.61498× |
| [CS](../ties/cases/confirmation/CS.py) | [Select rolls using the minimum cut dimensions](entries/CS.py) | 0.504791 | 0.210896 | 0.252083 | 0.141958 | 0.034771 | 4.08261× |
| [CT](../ties/cases/confirmation/CT.py) | [Stable cart order within loading waves](entries/CT.py) | 0.504813 | 0.099375 | 0.105855 | 0.088938 | 0.041687 | 2.13346× |
| [CU](../ties/cases/development/CU.py) | [Watering schedule with a partial radix sort](entries/CU.py) | 1.032895 | 0.553771 | 0.592041 | 0.395083 | 0.252480 | 1.56481× |

### Python 3.15.3 · All rows

| App | Specialist method | Pairs | Buckets | Portable | Native | Specialist | Ratio |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](../ties/cases/development/A.py) | [One integer key for three loading tiers](entries/A.py) | 0.472146 | 0.488729 | 0.460854 | 0.169937 | 0.251792 | 0.67491× |
| [B](../ties/cases/confirmation/B.py) | [Catalogue ranking with a strict cutoff bound](entries/B.py) | 0.508042 | 0.389667 | 0.355688 | 0.105541 | 0.168730 | 0.62551× |
| [C](../ties/cases/confirmation/C.py) | [Partition by performance date and resolve door times on ties](entries/C.py) | 1.057834 | 0.625521 | 0.592959 | 0.462021 | 0.379624 | 1.21705× |
| [D](../ties/cases/confirmation/D.py) | [Ticket offsets with stable urgency groups](entries/D.py) | 0.459479 | 0.485791 | 0.467875 | 0.163812 | 0.196459 | 0.83383× |
| [E](../ties/cases/development/E.py) | [Minimum stock code with deferred dispatch decoding](entries/E.py) | 2.120938 | 0.647354 | 0.639021 | 0.478791 | 0.386979 | 1.23725× |
| [F](../ties/cases/confirmation/F.py) | [Minute slots with stable station tie breaks](entries/F.py) | 0.728000 | 0.504625 | 0.475813 | 0.191271 | 0.204792 | 0.93398× |
| [G](../ties/cases/confirmation/G.py) | [Sampled session cutoff with stable burst ordering](entries/G.py) | 0.540875 | 0.596188 | 0.581376 | 0.432021 | 0.445729 | 0.96925× |
| [H](../ties/cases/confirmation/H.py) | [Conveyor slot sort with local length comparisons](entries/H.py) | 0.328979 | 0.327375 | 0.303687 | 0.138709 | 0.081896 | 1.69370× |
| [I](../ties/cases/development/I.py) | [Stable take buckets and one catalogue sort](entries/I.py) | 0.524583 | 0.558187 | 0.532520 | 0.397334 | 0.292166 | 1.35996× |
| [J](../ties/cases/confirmation/J.py) | [Shortlist map codes before decoding bike counts](entries/J.py) | 2.113208 | 0.688334 | 0.668708 | 0.523396 | 0.470562 | 1.11228× |
| [K](../ties/cases/confirmation/K.py) | [Oven ticket sort with pickup order repair](entries/K.py) | 0.245501 | 0.383416 | 0.360479 | 0.107188 | 0.109646 | 0.97758× |
| [L](../ties/cases/confirmation/L.py) | [Stock buckets followed by a stable part code sort](entries/L.py) | 0.524791 | 0.445229 | 0.433563 | 0.311292 | 0.271771 | 1.14542× |
| [M](../ties/cases/development/M.py) | [Sampled arrival cutoff with shared delay decoding](entries/M.py) | 2.044333 | 1.992020 | 1.972897 | 1.755604 | 0.405188 | 4.33281× |
| [N](../ties/cases/confirmation/N.py) | [Category runs with lazy title comparison](entries/N.py) | 0.716792 | 0.738812 | 0.724458 | 0.570062 | 0.319188 | 1.78598× |
| [O](../ties/cases/confirmation/O.py) | [Frame width buckets and stable slot sort](entries/O.py) | 0.528146 | 0.450875 | 0.439292 | 0.313978 | 0.273917 | 1.14625× |
| [P](../ties/cases/development/P.py) | [Whole price bands from a checked sample cutoff](entries/P.py) | 0.564063 | 0.527563 | 0.507646 | 0.291750 | 0.446000 | 0.65415× |
| [Q](../ties/cases/confirmation/Q.py) | [Service codes in unused window minutes](entries/Q.py) | 0.249000 | 0.328083 | 0.313729 | 0.145084 | 0.111708 | 1.29877× |
| [R](../ties/cases/confirmation/R.py) | [Bucket patterns by yarn total before sorting by code](entries/R.py) | 2.122604 | 2.047417 | 2.035251 | 1.899083 | 0.378917 | 5.01187× |
| [S](../ties/cases/confirmation/S.py) | [Buffered cutoff for practice sessions](entries/S.py) | 0.555416 | 0.446479 | 0.433667 | 0.300396 | 0.348166 | 0.86279× |
| [T](../ties/cases/development/T.py) | [Sampled variety cutoff and stable delivery day buckets](entries/T.py) | 0.599813 | 0.459271 | 0.446313 | 0.324187 | 0.293959 | 1.10283× |
| [U](../ties/cases/confirmation/U.py) | [Shared destination buckets and a stable post sort](entries/U.py) | 0.736355 | 0.658166 | 0.647292 | 0.449854 | 0.240771 | 1.86839× |
| [V](../ties/cases/confirmation/V.py) | [Defer quote parsing until the first design is known](entries/V.py) | 0.806230 | 0.697542 | 0.680229 | 0.554021 | 0.668083 | 0.82927× |
| [W](../ties/cases/confirmation/W.py) | [Weekday buckets with stable start-time groups](entries/W.py) | 0.425416 | 0.272292 | 0.270145 | 0.187771 | 0.135354 | 1.38725× |
| [X](../ties/cases/development/X.py) | [Stable standings by fleet with a partial final fleet](entries/X.py) | 0.815000 | 0.513667 | 0.514500 | 0.432041 | 0.463417 | 0.93229× |
| [Y](../ties/cases/confirmation/Y.py) | [Stable week and fixture buckets with a moving cutoff](entries/Y.py) | 0.441520 | 0.249958 | 0.247145 | 0.176604 | 0.081562 | 2.16527× |
| [Z](../ties/cases/confirmation/Z.py) | [Room buckets with shared booking totals](entries/Z.py) | 2.360229 | 2.063916 | 2.053542 | 1.973333 | 0.859313 | 2.29641× |
| [AA](../ties/cases/confirmation/AA.py) | [Direct crate and arrival minute buckets](entries/AA.py) | 0.507604 | 0.269313 | 0.270166 | 0.192625 | 0.115437 | 1.66866× |
| [AB](../ties/cases/development/AB.py) | [Layer pruning and stable bin lists](entries/AB.py) | 0.378146 | 0.221626 | 0.222959 | 0.166480 | 0.110417 | 1.50774× |
| [AC](../ties/cases/confirmation/AC.py) | [Shared site ordering across pickup days](entries/AC.py) | 0.861271 | 0.697750 | 0.692312 | 0.712499 | 0.298999 | 2.38295× |
| [AD](../ties/cases/confirmation/AD.py) | [Season groups and stable stock margin buckets](entries/AD.py) | 0.960354 | 0.722626 | 0.721271 | 0.637709 | 0.467604 | 1.36378× |
| [AE](../ties/cases/development/AE.py) | [Window buckets with stable wall groups](entries/AE.py) | 0.594417 | 0.313563 | 0.315729 | 0.349855 | 0.208021 | 1.68182× |
| [AF](../ties/cases/confirmation/AF.py) | [Stable filament buckets with shared duration parsing](entries/AF.py) | 1.981104 | 1.830042 | 1.825209 | 1.734604 | 0.584770 | 2.96630× |
| [AG](../ties/cases/confirmation/AG.py) | [Camera model aliases with stable condition buckets](entries/AG.py) | 1.036667 | 0.805959 | 0.805479 | 0.788667 | 0.223042 | 3.53597× |
| [AH](../ties/cases/confirmation/AH.py) | [File-first selection with deferred diagnostic parsing](entries/AH.py) | 2.331292 | 0.844646 | 0.821271 | 0.669833 | 0.797917 | 0.83948× |
| [AI](../ties/cases/development/AI.py) | [Group aisles before sorting by order number](entries/AI.py) | 0.218688 | 0.328958 | 0.304875 | 0.132959 | 0.128875 | 1.03169× |
| [AJ](../ties/cases/confirmation/AJ.py) | [Stable accession shortlist with a replacement budget](entries/AJ.py) | 0.526250 | 0.570708 | 0.531645 | 0.401645 | 0.430146 | 0.93374× |
| [AK](../ties/cases/confirmation/AK.py) | [Relay seeding with club checks on tied times](entries/AK.py) | 0.826375 | 0.544125 | 0.519146 | 0.219916 | 0.281000 | 0.78262× |
| [AL](../ties/cases/confirmation/AL.py) | [Chapter sorting with page range checks only on ties](entries/AL.py) | 0.500667 | 0.420397 | 0.397313 | 0.144313 | 0.130478 | 1.10603× |
| [AM](../ties/cases/development/AM.py) | [Verified lake level cutoff and stable integer sorts](entries/AM.py) | 0.455604 | 0.465355 | 0.438479 | 0.153958 | 0.185375 | 0.83052× |
| [AN](../ties/cases/confirmation/AN.py) | [Ticket sort with receipt line lookup on ties](entries/AN.py) | 1.945334 | 0.648334 | 0.624854 | 0.344896 | 0.266229 | 1.29549× |
| [AO](../ties/cases/confirmation/AO.py) | [Group panel tag aliases before sorting by site](entries/AO.py) | 0.606417 | 0.472896 | 0.447730 | 0.174458 | 0.233229 | 0.74801× |
| [AP](../ties/cases/confirmation/AP.py) | [Sampled ticket cutoff with stable boundary ties](entries/AP.py) | 0.437501 | 0.450791 | 0.424208 | 0.154208 | 0.340834 | 0.45245× |
| [AQ](../ties/cases/development/AQ.py) | [Section buckets and lazy spine ordering](entries/AQ.py) | 0.793292 | 0.583396 | 0.562958 | 0.428229 | 0.368291 | 1.16274× |
| [AR](../ties/cases/confirmation/AR.py) | [Verify time order and sort routes within tied minutes](entries/AR.py) | 0.200396 | 0.349438 | 0.326271 | 0.138042 | 0.070375 | 1.96153× |
| [AS](../ties/cases/confirmation/AS.py) | [Zone selection with case-folded initial buckets](entries/AS.py) | 1.024166 | 0.720063 | 0.715104 | 0.645853 | 0.713000 | 0.90583× |
| [AT](../ties/cases/confirmation/AT.py) | [Shift start buckets and stable reporting point sort](entries/AT.py) | 1.034354 | 0.702000 | 0.697626 | 0.544313 | 0.302604 | 1.79876× |
| [AU](../ties/cases/development/AU.py) | [Pack platform and arrival minute into one key](entries/AU.py) | 0.497146 | 0.337896 | 0.332813 | 0.192729 | 0.237708 | 0.81078× |
| [AV](../ties/cases/confirmation/AV.py) | [Night cutoff and batched star width decoding](entries/AV.py) | 2.059250 | 1.431625 | 1.412687 | 1.247958 | 0.708458 | 1.76151× |
| [AW](../ties/cases/confirmation/AW.py) | [Shared route buckets for the earliest release](entries/AW.py) | 0.849730 | 0.593041 | 0.582770 | 0.500355 | 0.376354 | 1.32948× |
| [AX](../ties/cases/development/AX.py) | [Lightness buckets and a stable sort for custom dye requests](entries/AX.py) | 0.342979 | 0.277208 | 0.268541 | 0.166062 | 0.091688 | 1.81116× |
| [AY](../ties/cases/confirmation/AY.py) | [Bowling leader scan with a deferred playoff score](entries/AY.py) | 0.820562 | 0.517104 | 0.511125 | 0.336438 | 0.441916 | 0.76132× |
| [AZ](../ties/cases/confirmation/AZ.py) | [Buoy buckets followed by a stable tide sort](entries/AZ.py) | 0.451228 | 0.336729 | 0.324042 | 0.188208 | 0.151562 | 1.24178× |
| [BA](../ties/cases/confirmation/BA.py) | [Stable shipper groups with shared waybill mass buckets](entries/BA.py) | 1.998188 | 1.412375 | 1.404875 | 1.251292 | 0.333562 | 3.75130× |
| [BB](../ties/cases/development/BB.py) | [Unused recipes first with stable cooking time buckets](entries/BB.py) | 0.462896 | 0.354459 | 0.348396 | 0.195188 | 0.212522 | 0.91844× |
| [BC](../ties/cases/confirmation/BC.py) | [Weight buckets and a stable sort for delayed pickups](entries/BC.py) | 0.470125 | 0.364999 | 0.352438 | 0.201584 | 0.180395 | 1.11746× |
| [BD](../ties/cases/confirmation/BD.py) | [Stable tank groups with shared playback decoding](entries/BD.py) | 2.016230 | 1.922604 | 1.923312 | 1.846062 | 0.361687 | 5.10403× |
| [BE](../ties/cases/confirmation/BE.py) | [Deferred gift title comparison by match tier](entries/BE.py) | 0.944334 | 0.697479 | 0.693770 | 0.672021 | 0.638000 | 1.05332× |
| [BF](../ties/cases/development/BF.py) | [Stable frame ordering within render batches](entries/BF.py) | 0.509709 | 0.243250 | 0.248500 | 0.168313 | 0.155062 | 1.08545× |
| [BG](../ties/cases/confirmation/BG.py) | [District prefixes with local defect sorting](entries/BG.py) | 0.450958 | 0.330625 | 0.330041 | 0.246104 | 0.264062 | 0.93199× |
| [BH](../ties/cases/confirmation/BH.py) | [Group by model and sort only the requested groups](entries/BH.py) | 0.532062 | 0.251041 | 0.247375 | 0.166292 | 0.164354 | 1.01179× |
| [BI](../ties/cases/confirmation/BI.py) | [Stable suffix groups with deferred block counts](entries/BI.py) | 0.661583 | 0.351604 | 0.350625 | 0.277083 | 0.309397 | 0.89556× |
| [BJ](../ties/cases/development/BJ.py) | [Trade package buckets with stable cost ordering](entries/BJ.py) | 0.624542 | 0.273542 | 0.273313 | 0.188021 | 0.176708 | 1.06402× |
| [BK](../ties/cases/confirmation/BK.py) | [Stable tile buckets by sheet and local row](entries/BK.py) | 0.609021 | 0.254146 | 0.254667 | 0.170687 | 0.163355 | 1.04489× |
| [BL](../ties/cases/confirmation/BL.py) | [Stable bird name and walk buckets](entries/BL.py) | 0.834874 | 0.559813 | 0.558230 | 0.537313 | 0.170917 | 3.14371× |
| [BM](../ties/cases/development/BM.py) | [Two-ended aisle cutoff and stable stock selection](entries/BM.py) | 0.912771 | 0.812500 | 0.808791 | 0.692458 | 0.766146 | 0.90382× |
| [BN](../ties/cases/confirmation/BN.py) | [Market date groups with stable unloading windows](entries/BN.py) | 0.561229 | 0.257584 | 0.253333 | 0.170500 | 0.169750 | 1.00442× |
| [BO](../ties/cases/confirmation/BO.py) | [Stable weekly view buckets for help articles](entries/BO.py) | 0.620562 | 0.387458 | 0.386896 | 0.290750 | 0.237750 | 1.22292× |
| [BP](../ties/cases/confirmation/BP.py) | [Stable cutoff for rehearsal room quotes](entries/BP.py) | 0.492354 | 0.281500 | 0.285959 | 0.188521 | 0.154583 | 1.21955× |
| [BQ](../ties/cases/development/BQ.py) | [Stable glaze buckets by recipe and net mass](entries/BQ.py) | 2.015062 | 1.825708 | 1.810896 | 1.737417 | 0.289479 | 6.00188× |
| [BR](../ties/cases/confirmation/BR.py) | [Single hall check for stable booth ranking](entries/BR.py) | 0.522875 | 0.289083 | 0.289708 | 0.196063 | 0.164916 | 1.18886× |
| [BS](../ties/cases/confirmation/BS.py) | [Round-one cutoff and stable award buckets](entries/BS.py) | 0.395145 | 0.254958 | 0.250688 | 0.185584 | 0.056771 | 3.26898× |
| [BT](../ties/cases/confirmation/BT.py) | [Shared assembly label buckets by cut length](entries/BT.py) | 0.973292 | 0.785084 | 0.787875 | 0.855854 | 0.159104 | 5.37921× |
| [BU](../ties/cases/development/BU.py) | [Stable meter differences within each interval](entries/BU.py) | 0.867084 | 0.598063 | 0.593708 | 0.499021 | 0.477125 | 1.04589× |
| [BV](../ties/cases/confirmation/BV.py) | [Skip rental count comparisons after finding an unused pack](entries/BV.py) | 0.436792 | 0.264125 | 0.263188 | 0.189021 | 0.112812 | 1.67553× |
| [BW](../ties/cases/confirmation/BW.py) | [Stable reel groups with direct scan number extraction](entries/BW.py) | 2.048792 | 1.804042 | 1.816729 | 1.707979 | 0.583792 | 2.92567× |
| [BX](../ties/cases/confirmation/BX.py) | [Stable paper size buckets with a raw label lookup](entries/BX.py) | 0.728876 | 0.554417 | 0.554480 | 0.635396 | 0.119042 | 5.33758× |
| [BY](../ties/cases/development/BY.py) | [Stable item buckets for one recycling stream](entries/BY.py) | 0.437480 | 0.335562 | 0.334896 | 0.350791 | 0.077500 | 4.52634× |
| [BZ](../ties/cases/confirmation/BZ.py) | [Hex colour buckets with stable arm ordering](entries/BZ.py) | 0.625062 | 0.393937 | 0.399355 | 0.255875 | 0.380042 | 0.67328× |
| [CA](../ties/cases/confirmation/CA.py) | [Stable trainset ordering by minute of day](entries/CA.py) | 0.466562 | 0.302084 | 0.303355 | 0.179062 | 0.250896 | 0.71369× |
| [CB](../ties/cases/confirmation/CB.py) | [Lowest berth with deferred commodity normalization](entries/CB.py) | 0.558437 | 0.542937 | 0.545146 | 0.449562 | 0.279166 | 1.61037× |
| [CC](../ties/cases/development/CC.py) | [Stable paint panel ranking with a distance suffix](entries/CC.py) | 1.103730 | 0.830250 | 0.816708 | 0.746729 | 0.495208 | 1.50791× |
| [CD](../ties/cases/confirmation/CD.py) | [Verified scene cutoff with stable field sorts](entries/CD.py) | 0.486375 | 0.311250 | 0.307459 | 0.196000 | 0.311791 | 0.62863× |
| [CE](../ties/cases/confirmation/CE.py) | [Group bins by product and share stock report decoding](entries/CE.py) | 2.114937 | 1.893542 | 1.886459 | 1.829813 | 0.522875 | 3.49952× |
| [CF](../ties/cases/development/CF.py) | [Group fitting aliases before sorting by connector size](entries/CF.py) | 0.739729 | 0.470021 | 0.468666 | 0.380271 | 0.325709 | 1.16752× |
| [CG](../ties/cases/confirmation/CG.py) | [Verified star cutoff for campaign unlocks](entries/CG.py) | 0.483521 | 0.314354 | 0.308020 | 0.196396 | 0.258563 | 0.75957× |
| [CH](../ties/cases/confirmation/CH.py) | [Packed book numbers and active hold days](entries/CH.py) | 0.423750 | 0.360521 | 0.355771 | 0.268583 | 0.264230 | 1.01648× |
| [CI](../ties/cases/confirmation/CI.py) | [Interleaved forecast buckets by station](entries/CI.py) | 0.447229 | 0.286958 | 0.281375 | 0.171125 | 0.234000 | 0.73130× |
| [CJ](../ties/cases/development/CJ.py) | [Heap cutoff with stable survey field groups](entries/CJ.py) | 2.296167 | 2.130875 | 2.127687 | 2.025375 | 0.358917 | 5.64303× |
| [CK](../ties/cases/confirmation/CK.py) | [Tea offers grouped by base with shared case weights](entries/CK.py) | 1.157083 | 0.866501 | 0.865645 | 0.777958 | 0.605604 | 1.28460× |
| [CL](../ties/cases/confirmation/CL.py) | [Stable wait ranking by ski lift report source](entries/CL.py) | 0.580167 | 0.320187 | 0.320437 | 0.214646 | 0.201604 | 1.06469× |
| [CM](../ties/cases/confirmation/CM.py) | [Service tiers and fixed-width print ticket keys](entries/CM.py) | 2.237708 | 2.030480 | 1.961313 | 1.869625 | 0.851209 | 2.19644× |
| [CN](../ties/cases/development/CN.py) | [Stable rack runs with local supplier code sorting](entries/CN.py) | 0.777250 | 0.522271 | 0.514563 | 0.553312 | 0.433875 | 1.27528× |
| [CO](../ties/cases/confirmation/CO.py) | [Sort garden sign panels by post within each colour](entries/CO.py) | 0.600938 | 0.329229 | 0.322292 | 0.225417 | 0.220937 | 1.02028× |
| [CP](../ties/cases/confirmation/CP.py) | [Select toy trains within car count groups](entries/CP.py) | 0.706354 | 0.452458 | 0.456667 | 0.359521 | 0.427021 | 0.84193× |
| [CQ](../ties/cases/confirmation/CQ.py) | [Checkpoint groups and elapsed time bands](entries/CQ.py) | 0.503021 | 0.286354 | 0.283229 | 0.188375 | 0.203167 | 0.92719× |
| [CR](../ties/cases/development/CR.py) | [District buckets with direct traffic count parsing](entries/CR.py) | 2.131916 | 1.868458 | 1.866375 | 1.780709 | 0.756709 | 2.35323× |
| [CS](../ties/cases/confirmation/CS.py) | [Select rolls using the minimum cut dimensions](entries/CS.py) | 0.555438 | 0.284875 | 0.287125 | 0.199959 | 0.235208 | 0.85013× |
| [CT](../ties/cases/confirmation/CT.py) | [Stable cart order within loading waves](entries/CT.py) | 0.547458 | 0.296042 | 0.295687 | 0.203396 | 0.189438 | 1.07368× |
| [CU](../ties/cases/development/CU.py) | [Watering schedule with a partial radix sort](entries/CU.py) | 1.088979 | 0.797271 | 0.801729 | 0.831146 | 0.752708 | 1.10421× |

### Python 3.15.3 · First 16

| App | Specialist method | Pairs | Buckets | Portable | Native | Specialist | Ratio |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](../ties/cases/development/A.py) | [One integer key for three loading tiers](entries/A.py) | 0.478042 | 0.313416 | 0.102750 | 0.093896 | 0.116270 | 0.80757× |
| [B](../ties/cases/confirmation/B.py) | [Catalogue ranking with a strict cutoff bound](entries/B.py) | 0.497208 | 0.192959 | 0.069812 | 0.082229 | 0.030313 | 2.71268× |
| [C](../ties/cases/confirmation/C.py) | [Partition by performance date and resolve door times on ties](entries/C.py) | 1.044520 | 0.401666 | 0.111000 | 0.094375 | 0.073500 | 1.28401× |
| [D](../ties/cases/confirmation/D.py) | [Ticket offsets with stable urgency groups](entries/D.py) | 0.440916 | 0.290146 | 0.095334 | 0.086354 | 0.127542 | 0.67706× |
| [E](../ties/cases/development/E.py) | [Minimum stock code with deferred dispatch decoding](entries/E.py) | 2.165895 | 0.399229 | 0.110708 | 0.097604 | 0.234854 | 0.41559× |
| [F](../ties/cases/confirmation/F.py) | [Minute slots with stable station tie breaks](entries/F.py) | 0.732229 | 0.324520 | 0.105979 | 0.104063 | 0.211438 | 0.49217× |
| [G](../ties/cases/confirmation/G.py) | [Sampled session cutoff with stable burst ordering](entries/G.py) | 0.545979 | 0.385938 | 0.106146 | 0.092271 | 0.074333 | 1.24130× |
| [H](../ties/cases/confirmation/H.py) | [Conveyor slot sort with local length comparisons](entries/H.py) | 0.327979 | 0.157626 | 0.396041 | 0.181334 | 0.022125 | 8.19568× |
| [I](../ties/cases/development/I.py) | [Stable take buckets and one catalogue sort](entries/I.py) | 0.525250 | 0.383812 | 0.107563 | 0.092812 | 0.157667 | 0.58866× |
| [J](../ties/cases/confirmation/J.py) | [Shortlist map codes before decoding bike counts](entries/J.py) | 2.106021 | 0.386458 | 0.104688 | 0.092708 | 0.074666 | 1.24163× |
| [K](../ties/cases/confirmation/K.py) | [Oven ticket sort with pickup order repair](entries/K.py) | 0.243145 | 0.219750 | 0.080812 | 0.085562 | 0.046458 | 1.84170× |
| [L](../ties/cases/confirmation/L.py) | [Stock buckets followed by a stable part code sort](entries/L.py) | 0.521937 | 0.250541 | 0.105208 | 0.093146 | 0.158209 | 0.58875× |
| [M](../ties/cases/development/M.py) | [Sampled arrival cutoff with shared delay decoding](entries/M.py) | 2.037584 | 0.235750 | 0.110938 | 0.104833 | 0.048001 | 2.18400× |
| [N](../ties/cases/confirmation/N.py) | [Category runs with lazy title comparison](entries/N.py) | 0.712479 | 0.134229 | 0.293542 | 0.163438 | 0.021396 | 7.63869× |
| [O](../ties/cases/confirmation/O.py) | [Frame width buckets and stable slot sort](entries/O.py) | 0.524312 | 0.256958 | 0.108229 | 0.094729 | 0.268041 | 0.35341× |
| [P](../ties/cases/development/P.py) | [Whole price bands from a checked sample cutoff](entries/P.py) | 0.560229 | 0.265896 | 0.126729 | 0.121771 | 0.042625 | 2.85680× |
| [Q](../ties/cases/confirmation/Q.py) | [Service codes in unused window minutes](entries/Q.py) | 0.248104 | 0.142979 | 0.069083 | 0.080479 | 0.076166 | 1.05662× |
| [R](../ties/cases/confirmation/R.py) | [Bucket patterns by yarn total before sorting by code](entries/R.py) | 2.116562 | 0.274021 | 0.121813 | 0.109937 | 0.128792 | 0.85361× |
| [S](../ties/cases/confirmation/S.py) | [Buffered cutoff for practice sessions](entries/S.py) | 0.551312 | 0.249750 | 0.105521 | 0.095333 | 0.070395 | 1.35425× |
| [T](../ties/cases/development/T.py) | [Sampled variety cutoff and stable delivery day buckets](entries/T.py) | 0.593000 | 0.267521 | 0.112417 | 0.101688 | 0.069709 | 1.45875× |
| [U](../ties/cases/confirmation/U.py) | [Shared destination buckets and a stable post sort](entries/U.py) | 0.732708 | 0.201292 | 0.092105 | 0.090624 | 0.237604 | 0.38141× |
| [V](../ties/cases/confirmation/V.py) | [Defer quote parsing until the first design is known](entries/V.py) | 0.803896 | 0.245041 | 0.104917 | 0.096187 | 0.185521 | 0.51847× |
| [W](../ties/cases/confirmation/W.py) | [Weekday buckets with stable start-time groups](entries/W.py) | 0.419354 | 0.129271 | 0.095375 | 0.099500 | 0.112271 | 0.88624× |
| [X](../ties/cases/development/X.py) | [Stable standings by fleet with a partial final fleet](entries/X.py) | 0.805937 | 0.174062 | 0.165896 | 0.188229 | 0.125333 | 1.50183× |
| [Y](../ties/cases/confirmation/Y.py) | [Stable week and fixture buckets with a moving cutoff](entries/Y.py) | 0.434896 | 0.123791 | 0.095958 | 0.131083 | 0.026854 | 4.88134× |
| [Z](../ties/cases/confirmation/Z.py) | [Room buckets with shared booking totals](entries/Z.py) | 2.338271 | 0.357917 | 0.337334 | 0.376396 | 0.163083 | 2.30800× |
| [AA](../ties/cases/confirmation/AA.py) | [Direct crate and arrival minute buckets](entries/AA.py) | 0.496875 | 0.129709 | 0.105625 | 0.133770 | 0.094354 | 1.41775× |
| [AB](../ties/cases/development/AB.py) | [Layer pruning and stable bin lists](entries/AB.py) | 0.378105 | 0.126584 | 0.103896 | 0.125959 | 0.092791 | 1.35744× |
| [AC](../ties/cases/confirmation/AC.py) | [Shared site ordering across pickup days](entries/AC.py) | 0.858187 | 0.219876 | 0.227437 | 0.179437 | 0.155875 | 1.15116× |
| [AD](../ties/cases/confirmation/AD.py) | [Season groups and stable stock margin buckets](entries/AD.py) | 0.954250 | 0.258230 | 0.243062 | 0.234834 | 0.143875 | 1.63221× |
| [AE](../ties/cases/development/AE.py) | [Window buckets with stable wall groups](entries/AE.py) | 0.588666 | 0.140229 | 0.118500 | 0.134458 | 0.066146 | 2.03275× |
| [AF](../ties/cases/confirmation/AF.py) | [Stable filament buckets with shared duration parsing](entries/AF.py) | 1.985292 | 0.303417 | 0.295708 | 0.284896 | 0.122896 | 2.31820× |
| [AG](../ties/cases/confirmation/AG.py) | [Camera model aliases with stable condition buckets](entries/AG.py) | 1.024167 | 0.172771 | 0.142874 | 0.170146 | 0.071938 | 2.36519× |
| [AH](../ties/cases/confirmation/AH.py) | [File-first selection with deferred diagnostic parsing](entries/AH.py) | 2.335666 | 0.453958 | 0.114437 | 0.100333 | 0.197500 | 0.50802× |
| [AI](../ties/cases/development/AI.py) | [Group aisles before sorting by order number](entries/AI.py) | 0.216417 | 0.165437 | 0.409104 | 0.184646 | 0.125479 | 1.47152× |
| [AJ](../ties/cases/confirmation/AJ.py) | [Stable accession shortlist with a replacement budget](entries/AJ.py) | 0.537250 | 0.392583 | 0.106541 | 0.094292 | 0.064167 | 1.46949× |
| [AK](../ties/cases/confirmation/AK.py) | [Relay seeding with club checks on tied times](entries/AK.py) | 0.881708 | 0.343750 | 0.100104 | 0.093166 | 0.171916 | 0.54193× |
| [AL](../ties/cases/confirmation/AL.py) | [Chapter sorting with page range checks only on ties](entries/AL.py) | 0.503000 | 0.212188 | 0.084126 | 0.085479 | 0.035542 | 2.40501× |
| [AM](../ties/cases/development/AM.py) | [Verified lake level cutoff and stable integer sorts](entries/AM.py) | 0.451145 | 0.290542 | 0.088666 | 0.085125 | 0.034167 | 2.49144× |
| [AN](../ties/cases/confirmation/AN.py) | [Ticket sort with receipt line lookup on ties](entries/AN.py) | 1.956084 | 0.291187 | 0.088375 | 0.085187 | 0.155604 | 0.54746× |
| [AO](../ties/cases/confirmation/AO.py) | [Group panel tag aliases before sorting by site](entries/AO.py) | 0.602500 | 0.286645 | 0.088875 | 0.086020 | 0.139083 | 0.61848× |
| [AP](../ties/cases/confirmation/AP.py) | [Sampled ticket cutoff with stable boundary ties](entries/AP.py) | 0.440333 | 0.286917 | 0.092750 | 0.085709 | 0.047709 | 1.79650× |
| [AQ](../ties/cases/development/AQ.py) | [Section buckets and lazy spine ordering](entries/AQ.py) | 0.789125 | 0.374333 | 0.102583 | 0.092146 | 0.092646 | 0.99461× |
| [AR](../ties/cases/confirmation/AR.py) | [Verify time order and sort routes within tied minutes](entries/AR.py) | 0.198875 | 0.184521 | 0.425938 | 0.181146 | 0.057521 | 3.14922× |
| [AS](../ties/cases/confirmation/AS.py) | [Zone selection with case-folded initial buckets](entries/AS.py) | 1.020042 | 0.613645 | 0.548542 | 0.443624 | 0.226729 | 1.95663× |
| [AT](../ties/cases/confirmation/AT.py) | [Shift start buckets and stable reporting point sort](entries/AT.py) | 1.034542 | 0.593896 | 0.530000 | 0.485833 | 0.220355 | 2.20478× |
| [AU](../ties/cases/development/AU.py) | [Pack platform and arrival minute into one key](entries/AU.py) | 0.493521 | 0.276167 | 0.231813 | 0.183500 | 0.109792 | 1.67134× |
| [AV](../ties/cases/confirmation/AV.py) | [Night cutoff and batched star width decoding](entries/AV.py) | 2.029958 | 1.198041 | 1.119209 | 1.083209 | 0.297000 | 3.64717× |
| [AW](../ties/cases/confirmation/AW.py) | [Shared route buckets for the earliest release](entries/AW.py) | 0.842604 | 0.497937 | 0.413562 | 0.339146 | 0.184208 | 1.84110× |
| [AX](../ties/cases/development/AX.py) | [Lightness buckets and a stable sort for custom dye requests](entries/AX.py) | 0.341979 | 0.206625 | 0.300396 | 0.195792 | 0.063125 | 3.10167× |
| [AY](../ties/cases/confirmation/AY.py) | [Bowling leader scan with a deferred playoff score](entries/AY.py) | 0.819209 | 0.445375 | 0.352458 | 0.321126 | 0.314895 | 1.01978× |
| [AZ](../ties/cases/confirmation/AZ.py) | [Buoy buckets followed by a stable tide sort](entries/AZ.py) | 0.447292 | 0.179334 | 0.094750 | 0.085167 | 0.145271 | 0.58626× |
| [BA](../ties/cases/confirmation/BA.py) | [Stable shipper groups with shared waybill mass buckets](entries/BA.py) | 2.011855 | 1.201625 | 1.167687 | 1.084083 | 0.260813 | 4.15656× |
| [BB](../ties/cases/development/BB.py) | [Unused recipes first with stable cooking time buckets](entries/BB.py) | 0.462000 | 0.284521 | 0.212625 | 0.185124 | 0.071938 | 2.57341× |
| [BC](../ties/cases/confirmation/BC.py) | [Weight buckets and a stable sort for delayed pickups](entries/BC.py) | 0.464625 | 0.288521 | 0.206730 | 0.185521 | 0.112208 | 1.65336× |
| [BD](../ties/cases/confirmation/BD.py) | [Stable tank groups with shared playback decoding](entries/BD.py) | 2.021666 | 0.164854 | 0.196083 | 0.184708 | 0.110312 | 1.67441× |
| [BE](../ties/cases/confirmation/BE.py) | [Deferred gift title comparison by match tier](entries/BE.py) | 0.928396 | 0.121375 | 0.086500 | 0.115917 | 0.073104 | 1.58564× |
| [BF](../ties/cases/development/BF.py) | [Stable frame ordering within render batches](entries/BF.py) | 0.508750 | 0.110959 | 0.079145 | 0.106480 | 0.064562 | 1.64925× |
| [BG](../ties/cases/confirmation/BG.py) | [District prefixes with local defect sorting](entries/BG.py) | 0.443063 | 0.112625 | 0.069062 | 0.087333 | 0.023959 | 3.64520× |
| [BH](../ties/cases/confirmation/BH.py) | [Group by model and sort only the requested groups](entries/BH.py) | 0.528229 | 0.120647 | 0.097770 | 0.123479 | 0.072584 | 1.70119× |
| [BI](../ties/cases/confirmation/BI.py) | [Stable suffix groups with deferred block counts](entries/BI.py) | 0.652417 | 0.116812 | 0.095792 | 0.125000 | 0.068687 | 1.81984× |
| [BJ](../ties/cases/development/BJ.py) | [Trade package buckets with stable cost ordering](entries/BJ.py) | 0.613229 | 0.123250 | 0.096126 | 0.121666 | 0.073896 | 1.64647× |
| [BK](../ties/cases/confirmation/BK.py) | [Stable tile buckets by sheet and local row](entries/BK.py) | 0.593896 | 0.121146 | 0.100229 | 0.130375 | 0.137230 | 0.95005× |
| [BL](../ties/cases/confirmation/BL.py) | [Stable bird name and walk buckets](entries/BL.py) | 0.829958 | 0.116750 | 0.084500 | 0.112187 | 0.156333 | 0.71762× |
| [BM](../ties/cases/development/BM.py) | [Two-ended aisle cutoff and stable stock selection](entries/BM.py) | 0.892645 | 0.126376 | 0.153667 | 0.143479 | 0.037771 | 3.79866× |
| [BN](../ties/cases/confirmation/BN.py) | [Market date groups with stable unloading windows](entries/BN.py) | 0.556480 | 0.125375 | 0.097521 | 0.121333 | 0.074833 | 1.62137× |
| [BO](../ties/cases/confirmation/BO.py) | [Stable weekly view buckets for help articles](entries/BO.py) | 0.622354 | 0.373167 | 0.406542 | 0.230916 | 0.205938 | 1.12129× |
| [BP](../ties/cases/confirmation/BP.py) | [Stable cutoff for rehearsal room quotes](entries/BP.py) | 0.488395 | 0.281021 | 0.287979 | 0.145396 | 0.055916 | 2.60025× |
| [BQ](../ties/cases/development/BQ.py) | [Stable glaze buckets by recipe and net mass](entries/BQ.py) | 2.006750 | 1.795542 | 1.833125 | 1.675625 | 0.275521 | 6.08166× |
| [BR](../ties/cases/confirmation/BR.py) | [Single hall check for stable booth ranking](entries/BR.py) | 0.508292 | 0.281313 | 0.312084 | 0.139896 | 0.073771 | 1.89637× |
| [BS](../ties/cases/confirmation/BS.py) | [Round-one cutoff and stable award buckets](entries/BS.py) | 0.387937 | 0.243250 | 0.250688 | 0.140812 | 0.002605 | 54.06489× |
| [BT](../ties/cases/confirmation/BT.py) | [Shared assembly label buckets by cut length](entries/BT.py) | 0.950334 | 0.761188 | 0.764875 | 0.557875 | 0.143896 | 3.87695× |
| [BU](../ties/cases/development/BU.py) | [Stable meter differences within each interval](entries/BU.py) | 0.862896 | 0.596000 | 0.622437 | 0.451479 | 0.365708 | 1.23453× |
| [BV](../ties/cases/confirmation/BV.py) | [Skip rental count comparisons after finding an unused pack](entries/BV.py) | 0.434229 | 0.261021 | 0.266666 | 0.141375 | 0.094375 | 1.49801× |
| [BW](../ties/cases/confirmation/BW.py) | [Stable reel groups with direct scan number extraction](entries/BW.py) | 2.072583 | 1.832687 | 1.863604 | 1.697958 | 0.485208 | 3.49944× |
| [BX](../ties/cases/confirmation/BX.py) | [Stable paper size buckets with a raw label lookup](entries/BX.py) | 0.726187 | 0.547854 | 0.556208 | 0.397626 | 0.106313 | 3.74016× |
| [BY](../ties/cases/development/BY.py) | [Stable item buckets for one recycling stream](entries/BY.py) | 0.437188 | 0.325605 | 0.358063 | 0.145500 | 0.067437 | 2.15755× |
| [BZ](../ties/cases/confirmation/BZ.py) | [Hex colour buckets with stable arm ordering](entries/BZ.py) | 0.500270 | 0.173646 | 0.102188 | 0.094187 | 0.096896 | 0.97205× |
| [CA](../ties/cases/confirmation/CA.py) | [Stable trainset ordering by minute of day](entries/CA.py) | 0.454458 | 0.150291 | 0.090291 | 0.091250 | 0.105208 | 0.86733× |
| [CB](../ties/cases/confirmation/CB.py) | [Lowest berth with deferred commodity normalization](entries/CB.py) | 0.558875 | 0.124771 | 0.070541 | 0.084167 | 0.088375 | 0.95238× |
| [CC](../ties/cases/development/CC.py) | [Stable paint panel ranking with a distance suffix](entries/CC.py) | 1.098750 | 0.193938 | 0.115729 | 0.107000 | 0.134208 | 0.79727× |
| [CD](../ties/cases/confirmation/CD.py) | [Verified scene cutoff with stable field sorts](entries/CD.py) | 0.481063 | 0.154105 | 0.085792 | 0.089750 | 0.042355 | 2.11903× |
| [CE](../ties/cases/confirmation/CE.py) | [Group bins by product and share stock report decoding](entries/CE.py) | 2.125708 | 0.190875 | 0.111250 | 0.106688 | 0.155729 | 0.68508× |
| [CF](../ties/cases/development/CF.py) | [Group fitting aliases before sorting by connector size](entries/CF.py) | 0.717479 | 0.178563 | 0.102146 | 0.100125 | 0.166646 | 0.60082× |
| [CG](../ties/cases/confirmation/CG.py) | [Verified star cutoff for campaign unlocks](entries/CG.py) | 0.473271 | 0.172813 | 0.104480 | 0.103021 | 0.048792 | 2.11142× |
| [CH](../ties/cases/confirmation/CH.py) | [Packed book numbers and active hold days](entries/CH.py) | 0.422063 | 0.140354 | 0.240563 | 0.180167 | 0.026646 | 6.76148× |
| [CI](../ties/cases/confirmation/CI.py) | [Interleaved forecast buckets by station](entries/CI.py) | 0.439958 | 0.148146 | 0.088416 | 0.088396 | 0.146041 | 0.60528× |
| [CJ](../ties/cases/development/CJ.py) | [Heap cutoff with stable survey field groups](entries/CJ.py) | 2.333396 | 0.166917 | 0.102500 | 0.107083 | 0.058062 | 1.84430× |
| [CK](../ties/cases/confirmation/CK.py) | [Tea offers grouped by base with shared case weights](entries/CK.py) | 1.205416 | 0.700542 | 0.704209 | 0.617125 | 0.390834 | 1.57900× |
| [CL](../ties/cases/confirmation/CL.py) | [Stable wait ranking by ski lift report source](entries/CL.py) | 0.581874 | 0.295709 | 0.304042 | 0.166499 | 0.107188 | 1.55335× |
| [CM](../ties/cases/confirmation/CM.py) | [Service tiers and fixed-width print ticket keys](entries/CM.py) | 2.241146 | 0.142584 | 0.132126 | 0.124625 | 0.030520 | 4.08332× |
| [CN](../ties/cases/development/CN.py) | [Stable rack runs with local supplier code sorting](entries/CN.py) | 0.772417 | 0.347291 | 0.351875 | 0.256583 | 0.209188 | 1.22657× |
| [CO](../ties/cases/confirmation/CO.py) | [Sort garden sign panels by post within each colour](entries/CO.py) | 0.580188 | 0.128500 | 0.130375 | 0.118291 | 0.070791 | 1.67098× |
| [CP](../ties/cases/confirmation/CP.py) | [Select toy trains within car count groups](entries/CP.py) | 0.692520 | 0.133230 | 0.102396 | 0.132000 | 0.079271 | 1.66516× |
| [CQ](../ties/cases/confirmation/CQ.py) | [Checkpoint groups and elapsed time bands](entries/CQ.py) | 0.497812 | 0.231270 | 0.224562 | 0.125437 | 0.114125 | 1.09912× |
| [CR](../ties/cases/development/CR.py) | [District buckets with direct traffic count parsing](entries/CR.py) | 2.125459 | 1.429292 | 1.451000 | 1.352146 | 0.513167 | 2.63490× |
| [CS](../ties/cases/confirmation/CS.py) | [Select rolls using the minimum cut dimensions](entries/CS.py) | 0.566001 | 0.237750 | 0.244584 | 0.161604 | 0.030854 | 5.23768× |
| [CT](../ties/cases/confirmation/CT.py) | [Stable cart order within loading waves](entries/CT.py) | 0.543583 | 0.114875 | 0.086291 | 0.099104 | 0.044916 | 2.20642× |
| [CU](../ties/cases/development/CU.py) | [Watering schedule with a partial radix sort](entries/CU.py) | 1.089813 | 0.587229 | 0.591417 | 0.434188 | 0.257604 | 1.68548× |
