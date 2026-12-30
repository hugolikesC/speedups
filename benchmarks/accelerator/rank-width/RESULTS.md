# What changes between a short list and all rows?

[Decision and workloads](PLAN.md) · [Locked answers](jobs.json) · [3.13 observations](py313.json) · [3.15 observations](py315.json)

**Width missed the combined target.** The best single control must take at least 1.10 times as long as Width across the eight intermediate limits on the 18 new applications on each build. The other 99 applications form a separate diagnostic.

All 140,400 calls returned the required original objects in order. Each application uses the same 4,096 input records at every limit. Each cell sums one median of ten calls per application and limit, then converts nanoseconds to milliseconds. Rows, bound methods and external getters were ready. The timer includes the complete returned tuple. No installation, imports or process startup are timed.

Best means the fastest control across that row. The first ratio divides its time by Width. The next divides its time by Automatic. A ratio above one favors the denominator. Wins compare Width with the fixed control shown for that row. The eight-limit subtotal selects its own single control.

## 18 independent domains on CPython 3.13.18

| Limit | Automatic | Columns | Getters | Sort | Width | Best | Best ÷ Width | Best ÷ Automatic | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 7.55906 | 7.68246 | 8.32590 | 26.95088 | 7.50419 | Automatic | 1.0073× | 1.0000× | 9/18 |
| 16 | 7.70010 | 7.64917 | 8.90458 | 26.81279 | 7.62781 | Columns | 1.0028× | 0.9934× | 8/18 |
| 64 | 8.25127 | 8.22035 | 9.63777 | 27.10088 | 8.13627 | Columns | 1.0103× | 0.9963× | 8/18 |
| 65 | 8.24675 | 8.25117 | 10.05227 | 27.04833 | 11.69733 | Automatic | 0.7050× | 1.0000× | 3/18 |
| 128 | 9.04589 | 9.01583 | 9.99050 | 26.91792 | 11.72056 | Columns | 0.7692× | 0.9967× | 5/18 |
| 256 | 10.00779 | 9.92363 | 10.03615 | 26.99925 | 11.67294 | Columns | 0.8501× | 0.9916× | 8/18 |
| 512 | 11.60477 | 11.59796 | 10.29919 | 27.24148 | 11.84737 | Getters | 0.8693× | 0.8875× | 9/18 |
| 1024 | 14.77700 | 14.63498 | 10.91929 | 27.05519 | 12.49435 | Getters | 0.8739× | 0.7389× | 9/18 |
| 1025 | 10.85167 | 19.49677 | 10.78200 | 26.98096 | 12.47858 | Getters | 0.8640× | 0.9936× | 9/18 |
| 2048 | 12.80017 | 21.48375 | 12.76088 | 27.09148 | 14.25204 | Getters | 0.8954× | 0.9969× | 9/18 |
| 3072 | 14.62158 | 23.38417 | 14.62731 | 27.12714 | 15.94165 | Automatic | 0.9172× | 1.0000× | 10/18 |
| All | 16.21773 | 25.01194 | 16.08433 | 27.00600 | 17.44139 | Getters | 0.9222× | 0.9918× | 10/18 |
| Middle | 91.95562 | 117.78825 | 89.46758 | 216.46175 | 102.10483 | Getters | 0.8762× | 0.9729× | 72/144 |

### Each application across the eight intermediate limits

| Case | Primary | Distinct | Best | Best ms | Width ms | Ratio |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| gates · Metro counts by quarter hour and gate address | int | 86 | Getters | 0.98060 | 0.78871 | 1.2433× |
| lidar · Terrain survey returns by elevation in millimetres and flight strip | int | 4094 | Columns | 0.53348 | 0.39679 | 1.3445× |
| render · Render farm jobs by latest start and production code | int | 3609 | Columns | 3.32025 | 3.20973 | 1.0344× |
| motors · Motor test traces by distance from a reference spectrum and bench | int | 3809 | Columns | 18.27208 | 17.93577 | 1.0188× |
| debate · Debate league standings by losses then strongest opposition | int | 9 | Columns | 1.33110 | 1.06673 | 1.2478× |
| acoustic · Acoustic events by sensor bank and decreasing signal energy | int | 4 | Columns | 7.08688 | 7.02265 | 1.0091× |
| build · Build logs by timestamp and worker number | str | 4096 | Sort | 1.69200 | 1.20048 | 1.4094× |
| bags · Airport bag transfer board by destination and flight | str | 8 | Getters | 1.43231 | 4.06467 | 0.3524× |
| byline · Contributor index by normalized family and given names then year | str | 63 | Getters | 7.20188 | 11.88183 | 0.6061× |
| parts · Connector cross references by normalized part code and source bin | str | 2397 | Automatic | 15.81652 | 18.42898 | 0.8582× |
| captions · Subtitle translations by target locale and source word count | str | 5 | Getters | 7.23808 | 7.55040 | 0.9586× |
| recycling · Recycling loads by waste stream and rejects per thousand kilograms | str | 4 | Getters | 1.33760 | 3.08296 | 0.4339× |
| font · Font inspection report by OpenType table tag and face number | bytes | 7 | Getters | 0.44260 | 2.59460 | 0.1706× |
| tiles · Raster tile cache by packed tile address and revision | bytes | 2048 | Getters | 0.77510 | 0.50519 | 1.5343× |
| transponder · Race timing records by decoded transponder ID and crossing time | bytes | 1759 | Getters | 5.18608 | 7.09267 | 0.7312× |
| sonar · Multibeam survey by packed ping and beam address then depth | bytes | 4096 | Automatic | 6.55102 | 7.11310 | 0.9210× |
| telemetry · Satellite telemetry by stream ID and reconstructed clock ticks | bytes | 12 | Getters | 1.11723 | 4.32592 | 0.2583× |
| textures · Texture atlas by compression format and number of four by four blocks | bytes | 3 | Getters | 2.40648 | 3.84367 | 0.6261× |

## 18 independent domains on CPython 3.15.3

| Limit | Automatic | Columns | Getters | Sort | Width | Best | Best ÷ Width | Best ÷ Automatic | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8.05929 | 8.04592 | 8.93383 | 27.40975 | 7.96604 | Columns | 1.0100× | 0.9983× | 8/18 |
| 16 | 8.16248 | 8.20038 | 9.64894 | 27.33588 | 8.06162 | Automatic | 1.0125× | 1.0000× | 9/18 |
| 64 | 8.78558 | 8.76248 | 10.58254 | 27.46637 | 8.56810 | Columns | 1.0227× | 0.9974× | 9/18 |
| 65 | 9.18336 | 8.82702 | 10.89031 | 28.12815 | 12.25567 | Columns | 0.7202× | 0.9612× | 3/18 |
| 128 | 9.51400 | 9.53619 | 10.90781 | 27.63856 | 12.22981 | Automatic | 0.7779× | 1.0000× | 4/18 |
| 256 | 10.56642 | 10.49925 | 10.83475 | 27.48581 | 12.20519 | Columns | 0.8602× | 0.9936× | 7/18 |
| 512 | 12.21758 | 12.16863 | 11.01094 | 27.54229 | 12.34533 | Getters | 0.8919× | 0.9012× | 9/18 |
| 1024 | 15.55240 | 15.47146 | 11.74977 | 27.57360 | 13.04948 | Getters | 0.9004× | 0.7555× | 9/18 |
| 1025 | 11.83275 | 20.82675 | 11.76277 | 27.67329 | 13.07758 | Getters | 0.8995× | 0.9941× | 9/18 |
| 2048 | 13.74698 | 22.87252 | 13.73054 | 27.90365 | 14.85906 | Getters | 0.9241× | 0.9988× | 9/18 |
| 3072 | 15.62033 | 24.67881 | 15.60350 | 27.74460 | 16.45792 | Getters | 0.9481× | 0.9989× | 10/18 |
| All | 17.09698 | 26.20102 | 17.02006 | 27.57008 | 17.87483 | Getters | 0.9522× | 0.9955× | 10/18 |
| Middle | 98.23381 | 124.88062 | 96.49039 | 221.68996 | 106.48004 | Getters | 0.9062× | 0.9823× | 73/144 |

### Each application across the eight intermediate limits

| Case | Primary | Distinct | Best | Best ms | Width ms | Ratio |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| gates · Metro counts by quarter hour and gate address | int | 86 | Getters | 0.96810 | 0.76146 | 1.2714× |
| lidar · Terrain survey returns by elevation in millimetres and flight strip | int | 4094 | Columns | 0.51912 | 0.38331 | 1.3543× |
| render · Render farm jobs by latest start and production code | int | 3609 | Columns | 3.15254 | 3.23042 | 0.9759× |
| motors · Motor test traces by distance from a reference spectrum and bench | int | 3809 | Columns | 19.59763 | 19.53406 | 1.0033× |
| debate · Debate league standings by losses then strongest opposition | int | 9 | Columns | 1.34358 | 1.09665 | 1.2252× |
| acoustic · Acoustic events by sensor bank and decreasing signal energy | int | 4 | Columns | 6.44642 | 6.34448 | 1.0161× |
| build · Build logs by timestamp and worker number | str | 4096 | Sort | 1.76867 | 1.21671 | 1.4537× |
| bags · Airport bag transfer board by destination and flight | str | 8 | Getters | 1.54787 | 4.18037 | 0.3703× |
| byline · Contributor index by normalized family and given names then year | str | 63 | Getters | 7.97960 | 12.38435 | 0.6443× |
| parts · Connector cross references by normalized part code and source bin | str | 2397 | Automatic | 17.27606 | 19.56327 | 0.8831× |
| captions · Subtitle translations by target locale and source word count | str | 5 | Getters | 7.79446 | 8.10233 | 0.9620× |
| recycling · Recycling loads by waste stream and rejects per thousand kilograms | str | 4 | Getters | 1.36225 | 3.18254 | 0.4280× |
| font · Font inspection report by OpenType table tag and face number | bytes | 7 | Getters | 0.43185 | 2.60556 | 0.1657× |
| tiles · Raster tile cache by packed tile address and revision | bytes | 2048 | Getters | 0.80815 | 0.52450 | 1.5408× |
| transponder · Race timing records by decoded transponder ID and crossing time | bytes | 1759 | Getters | 6.00160 | 7.47373 | 0.8030× |
| sonar · Multibeam survey by packed ping and beam address then depth | bytes | 4096 | Automatic | 7.86535 | 7.86013 | 1.0007× |
| telemetry · Satellite telemetry by stream ID and reconstructed clock ticks | bytes | 12 | Getters | 1.14535 | 4.30881 | 0.2658× |
| textures · Texture atlas by compression format and number of four by four blocks | bytes | 3 | Getters | 2.32198 | 3.72735 | 0.6230× |

## 99 familiar domains on CPython 3.13.18

| Limit | Automatic | Columns | Getters | Sort | Width | Best | Best ÷ Width | Best ÷ Automatic | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 9.40098 | 9.28217 | 13.66273 | 106.56852 | 9.45405 | Columns | 0.9818× | 0.9874× | 14/99 |
| 16 | 9.75602 | 9.62783 | 19.87200 | 106.65317 | 9.87008 | Columns | 0.9755× | 0.9869× | 13/99 |
| 64 | 10.90887 | 10.71015 | 24.01286 | 106.87402 | 11.22833 | Columns | 0.9538× | 0.9818× | 9/99 |
| 65 | 10.90875 | 10.73161 | 12.86335 | 106.64523 | 19.95885 | Columns | 0.5377× | 0.9838× | 31/99 |
| 128 | 12.53423 | 12.33550 | 13.09156 | 107.06996 | 20.23429 | Columns | 0.6096× | 0.9841× | 53/99 |
| 256 | 15.69277 | 15.49065 | 13.60081 | 107.04233 | 20.48894 | Getters | 0.6638× | 0.8667× | 64/99 |
| 512 | 21.53066 | 21.31998 | 15.04881 | 107.38421 | 21.63162 | Getters | 0.6957× | 0.6989× | 68/99 |
| 1024 | 31.52816 | 31.41440 | 18.85325 | 107.71038 | 24.32264 | Getters | 0.7751× | 0.5980× | 68/99 |
| 1025 | 18.75746 | 30.02108 | 18.47183 | 107.33856 | 24.29295 | Getters | 0.7604× | 0.9848× | 67/99 |
| 2048 | 25.94248 | 35.43011 | 25.65580 | 107.86646 | 29.47385 | Getters | 0.8705× | 0.9889× | 67/99 |
| 3072 | 32.33769 | 40.23319 | 32.08094 | 108.55481 | 33.98120 | Getters | 0.9441× | 0.9921× | 64/99 |
| All | 37.81213 | 44.47719 | 37.59325 | 108.39460 | 38.09031 | Getters | 0.9870× | 0.9942× | 66/99 |
| Middle | 169.23220 | 196.97651 | 149.66636 | 859.61195 | 194.38436 | Getters | 0.7700× | 0.8844× | 520/792 |

### Each application across the eight intermediate limits

| Case | Primary | Distinct | Best | Best ms | Width ms | Ratio |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| A · Loading the projection cart at an independent cinema | int | 742 | Columns | 0.73750 | 0.63441 | 1.1625× |
| B · Packing tool chests at a repair cafe | int | 376 | Getters | 1.13664 | 1.03498 | 1.0982× |
| C · Ten easy geocaches for a regional trail guide | int | 9 | Columns | 1.25400 | 0.99796 | 1.2566× |
| D · Rooftop planter bays by shade and tap distance | int | 11 | Columns | 1.01048 | 0.73833 | 1.3686× |
| E · Weaving studio swatches for a slate blue sample board | int | 246 | Getters | 2.94310 | 3.03915 | 0.9684× |
| F · Food truck parking at the weekly market | int | 5 | Columns | 1.97706 | 1.74848 | 1.1307× |
| G · Cheese counter packing trays by pickup window | int | 18 | Getters | 1.16965 | 0.97417 | 1.2007× |
| H · Nature exhibition shortlist for landscape frames | str | 5 | Getters | 2.17273 | 4.37119 | 0.4971× |
| I · Shared kiln firing slots for a pottery cooperative | int | 5 | Columns | 0.74400 | 0.42290 | 1.7593× |
| J · Campsite tent hire requests for the packing board | int | 168 | Getters | 0.98908 | 0.90102 | 1.0977× |
| K · Brass band rehearsal case issue queue | str | 3 | Getters | 0.98450 | 2.27683 | 0.4324× |
| L · Hostel laundry bags for the next cart | str | 5 | Getters | 1.34985 | 3.20850 | 0.4207× |
| M · Bread tray deadlines for morning delivery rounds | int | 102 | Getters | 3.07206 | 3.11181 | 0.9872× |
| N · Weekly glasshouse rotation by bloom and display history | int | 29 | Columns | 1.47317 | 1.19444 | 1.2334× |
| O · Backstage puppet rail by rigging start and entrance | int | 2645 | Columns | 1.79015 | 1.66158 | 1.0774× |
| P · Rink sharpening queue by next rental and ice time | int | 24 | Columns | 1.41054 | 1.25573 | 1.1233× |
| Q · Spare clock arbor shims for adjusting end play | int | 18 | Getters | 1.81381 | 1.65950 | 1.0930× |
| R · Wallpaper cartons for the next loading dock transfer | str | 5 | Getters | 1.53196 | 3.45679 | 0.4432× |
| S · Community radio catch-up index by programme and air date | str | 14 | Getters | 0.92727 | 3.20465 | 0.2894× |
| T · Stage prop returns by storage aisle and bay | int | 8 | Columns | 1.03179 | 0.76010 | 1.3574× |
| U · Boardwalk timber cut list by profile and length | str | 4 | Getters | 1.25302 | 2.97308 | 0.4215× |
| V · Art shop shelf refills for one restock cart | int | 107 | Getters | 2.06119 | 1.96244 | 1.0503× |
| W · Aquarium tank labels by gallery and tank number | str | 12 | Getters | 0.63323 | 2.67179 | 0.2370× |
| X · Vintage computer museum photo loop by release year | int | 24 | Getters | 1.17446 | 0.93812 | 1.2519× |
| Y · Bicycle co-op tool repairs by bench and booking slack | str | 4 | Getters | 1.45548 | 3.32702 | 0.4375× |
| Z · Rescue centre dog blanket rotation | int | 21 | Columns | 0.58498 | 0.33367 | 1.7532× |
| AA · Trailer bay shortlist for a hot-air balloon basket | int | 24 | Columns | 0.98162 | 0.81023 | 1.2115× |
| AB · Comic fair table directory in walking order | int | 137 | Getters | 0.93877 | 0.92802 | 1.0116× |
| AC · Site survey shortlist for new public drinking fountains | int | 4 | Columns | 1.91240 | 1.60529 | 1.1913× |
| AD · Campground boat rental pickup queue | int | 682 | Columns | 1.00400 | 0.79114 | 1.2690× |
| AE · Chess puzzle warmups near rating 1600 | int | 656 | Columns | 2.25683 | 2.05683 | 1.0972× |
| AF · New zines for a library quick-read display | int | 156 | Getters | 0.62075 | 0.54840 | 1.1319× |
| AG · Bakery tasting trays by serving round and table route | int | 4 | Columns | 1.38921 | 1.16746 | 1.1899× |
| AH · Matching donated pots for a garden club display | int | 23 | Getters | 1.85079 | 1.66625 | 1.1108× |
| AI · Velodrome pursuit quartet by pace and lap consistency | int | 133 | Getters | 1.84829 | 1.92939 | 0.9580× |
| AJ · Woodwind repair queue by time left to start | int | 19 | Getters | 1.57773 | 1.35496 | 1.1644× |
| AK · Short detours on a self-guided public art walk | int | 14 | Getters | 2.84046 | 2.64812 | 1.0726× |
| AL · Front table selections at an independent bookstore | int | 15 | Columns | 2.54412 | 2.40977 | 1.0558× |
| AM · Wash rack priority for reusable shipping crates | str | 7 | Getters | 1.52556 | 3.81702 | 0.3997× |
| AN · Paint chips for a warm linen sample card | int | 504 | Getters | 3.87087 | 3.77379 | 1.0257× |
| AO · Community projector loan desk pickup queue | str | 56 | Getters | 1.06608 | 5.47325 | 0.1948× |
| AP · Flower show ribbon print queue by pickup time and roll color | int | 15 | Getters | 1.00935 | 0.91746 | 1.1002× |
| AQ · Counting trays for the board game return shelf | int | 9 | Columns | 1.26373 | 1.06925 | 1.1819× |
| AR · Atlas gazetteer by place name and map reference | str | 1861 | Automatic | 2.61948 | 5.46615 | 0.4792× |
| AS · Balloon artist pickup queue by window and shaping time | int | 819 | Columns | 0.81825 | 0.87860 | 0.9313× |
| AT · Reassigning borrowed power tools by handoff margin | int | 24 | Getters | 1.78775 | 1.58844 | 1.1255× |
| AU · Hiking map loops closest to six kilometres | int | 80 | Getters | 2.16256 | 2.26925 | 0.9530× |
| AV · Public piano tune-ups before booked performances | int | 28 | Columns | 1.48092 | 1.21631 | 1.2175× |
| AW · Sleeping bags for the compact gear display | int | 15 | Columns | 0.93290 | 0.70088 | 1.3310× |
| AX · Miniature railway packing sheet by case and padded footprint | int | 513 | Columns | 1.45681 | 1.29960 | 1.1210× |
| AY · Paper mill cutting list by dispatch shift and trim area | int | 18 | Columns | 1.15861 | 0.91225 | 1.2701× |
| AZ · Opening page of a commemorative stamp album | str | 1014 | Getters | 1.67000 | 3.53342 | 0.4726× |
| BA · Travelling circus scenery wagon loading order | str | 18 | Getters | 0.99565 | 4.39965 | 0.2263× |
| BB · Wind observation catalogue by compass sector and speed | int | 16 | Getters | 2.44304 | 2.25931 | 1.0813× |
| BC · Puzzle swap assembly by set and flat edges | str | 188 | Getters | 0.90402 | 4.41400 | 0.2048× |
| BD · Weekly inspections of street tree planting sites | int | 46 | Getters | 0.86640 | 0.92910 | 0.9325× |
| BE · Ice cream van stops by latest departure time | int | 339 | Getters | 2.27092 | 2.25631 | 1.0065× |
| BF · Used camera rotation for an eight-stand shop window | int | 26 | Getters | 0.86802 | 0.66644 | 1.3025× |
| BG · Oboe reed trial tray by response grade and pitch | str | 3 | Getters | 1.56450 | 3.10504 | 0.5039× |
| BH · Next six cans for the hardware shop paint shakers | int | 8 | Columns | 0.63583 | 0.39621 | 1.6048× |
| BI · Golf course obstacle maintenance shortlist | int | 3 | Columns | 1.04667 | 0.79067 | 1.3238× |
| BJ · Frisbee rotation for a twelve-slot loan stand | int | 8 | Columns | 0.59052 | 0.35965 | 1.6419× |
| BK · Spur gears by pitch diameter for a mechanical exhibit | int | 37 | Getters | 1.68067 | 1.61035 | 1.0437× |
| BL · Market stall tea tins for the next refill tray | int | 26 | Getters | 1.55446 | 1.29889 | 1.1968× |
| BM · Print studio stencil returns by drawer and sheet area | str | 48 | Getters | 1.27310 | 6.01839 | 0.2115× |
| BN · Island ferry cargo manifests in unloading order | str | 307 | Getters | 1.15254 | 3.65933 | 0.3150× |
| BO · Bookcloth remnants for a twelve-seat binding workshop | int | 461 | Columns | 2.35221 | 2.16754 | 1.0852× |
| BP · Audio stops along a city walking trail | int | 13 | Columns | 0.65219 | 0.37746 | 1.7278× |
| BQ · Museum conservation queue by condition and start deadline | int | 3 | Columns | 1.03831 | 0.81321 | 1.2768× |
| BR · Toy repair parts tray by pickup round and drawer | int | 4 | Automatic | 1.63946 | 1.34211 | 1.2216× |
| BS · Common rock field guide from outcrop to close-up | str | 15 | Getters | 0.96350 | 3.39838 | 0.2835× |
| BT · Practice bay allocation at a climbing club | int | 5 | Columns | 0.63948 | 0.42419 | 1.5075× |
| BU · Patchwork remnants by spare area and storage bin | int | 384 | Getters | 2.49640 | 2.33127 | 1.0708× |
| BV · Seafront postcards for the 1932 pier opening exhibit | int | 26 | Getters | 1.88823 | 1.71219 | 1.1028× |
| BW · Regatta oar bundles for the staging racks | int | 60 | Getters | 0.94456 | 0.93019 | 1.0155× |
| BX · Gallery framing requests for the next glazing shift | int | 21 | Getters | 1.10444 | 0.86000 | 1.2842× |
| BY · Market garden pick list by van departure and bed route | int | 4 | Columns | 1.60854 | 1.59481 | 1.0086× |
| BZ · Vintage sign exhibition wall plans by display area | str | 24 | Getters | 1.27171 | 5.52869 | 0.2300× |
| CA · Soap batches for the wrapping cart | int | 14 | Getters | 1.16079 | 0.95800 | 1.2117× |
| CB · Kite festival demonstration shortlist | int | 27 | Columns | 2.05650 | 1.78587 | 1.1515× |
| CC · Sports equipment loans awaiting return | str | 30 | Getters | 1.17112 | 5.45098 | 0.2148× |
| CD · Model workshop bench queue by latest start | int | 2239 | Columns | 2.54821 | 2.35563 | 1.0818× |
| CE · First sheet of herb labels in display order | int | 342 | Getters | 1.43071 | 1.27500 | 1.1221× |
| CF · Wettest stations in the overnight rainfall bulletin | int | 276 | Getters | 1.72044 | 1.64731 | 1.0444× |
| CG · Puppet show backdrop painting queue | int | 8 | Columns | 0.99590 | 0.76935 | 1.2945× |
| CH · Aisle seat requests at a theatre ticket desk | str | 5 | Getters | 0.86335 | 2.69677 | 0.3201× |
| CI · Kayak club paddle locker restocking trolley | str | 5 | Getters | 0.82356 | 3.01771 | 0.2729× |
| CJ · Packing donated stationery by pickup time and weight | str | 5 | Getters | 1.41504 | 3.31277 | 0.4271× |
| CK · Campsite cooking kits for the packing queue | str | 17 | Getters | 1.37908 | 4.86877 | 0.2833× |
| CL · Landscape sketch selection for a print proof sheet | int | 4 | Columns | 2.44540 | 2.22685 | 1.0981× |
| CM · Arts festival rehearsal room allocation queue | int | 210 | Getters | 0.97340 | 0.86437 | 1.1261× |
| CN · Amateur sky survey photo catalogue contact sheet | int | 24 | Columns | 0.60373 | 0.41283 | 1.4624× |
| CO · Community garden watering shortlist by bed moisture | int | 36 | Getters | 0.83658 | 0.68927 | 1.2137× |
| CP · Next six jobs for the shared 3D print queue | int | 5 | Columns | 1.13188 | 0.91458 | 1.2376× |
| CQ · Antique map exhibition by gallery and publication period | int | 5 | Columns | 1.12752 | 0.86762 | 1.2996× |
| CR · Chandlery rope offcuts by diameter and price per metre | int | 9 | Columns | 1.34315 | 1.06514 | 1.2610× |
| CS · Packing course signs for a local walking race | str | 5 | Getters | 1.30415 | 3.28865 | 0.3966× |
| CT · Drum shop replacement sticks by weight and delivery | int | 45 | Getters | 1.93508 | 1.77237 | 1.0918× |
| CU · Theatre programme trolley dispatch | int | 339 | Automatic | 0.60365 | 0.81094 | 0.7444× |

## 99 familiar domains on CPython 3.15.3

| Limit | Automatic | Columns | Getters | Sort | Width | Best | Best ÷ Width | Best ÷ Automatic | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 8.94236 | 8.83438 | 14.51550 | 105.99269 | 8.98979 | Columns | 0.9827× | 0.9879× | 15/99 |
| 16 | 9.25468 | 9.15457 | 21.83029 | 105.92761 | 9.38827 | Columns | 0.9751× | 0.9892× | 12/99 |
| 64 | 10.44154 | 10.32734 | 27.17560 | 106.16615 | 10.76148 | Columns | 0.9597× | 0.9891× | 8/99 |
| 65 | 10.48235 | 10.35723 | 12.65321 | 106.21725 | 19.97019 | Columns | 0.5186× | 0.9881× | 27/99 |
| 128 | 12.06540 | 11.93523 | 12.87344 | 106.30446 | 20.23090 | Columns | 0.5900× | 0.9892× | 56/99 |
| 256 | 15.22036 | 15.09321 | 13.33838 | 106.18088 | 20.56108 | Getters | 0.6487× | 0.8764× | 57/99 |
| 512 | 21.07367 | 20.98356 | 14.87664 | 106.50967 | 21.68185 | Getters | 0.6861× | 0.7059× | 63/99 |
| 1024 | 31.21160 | 31.08177 | 18.65700 | 106.75621 | 24.46146 | Getters | 0.7627× | 0.5978× | 65/99 |
| 1025 | 18.60913 | 29.83092 | 18.32845 | 106.55350 | 24.39827 | Getters | 0.7512× | 0.9849× | 64/99 |
| 2048 | 25.99169 | 35.30954 | 25.70887 | 107.11869 | 29.62679 | Getters | 0.8678× | 0.9891× | 65/99 |
| 3072 | 32.55338 | 40.32806 | 32.21226 | 107.67988 | 34.31260 | Getters | 0.9388× | 0.9895× | 64/99 |
| All | 38.23019 | 44.61725 | 37.85410 | 107.31754 | 38.51321 | Getters | 0.9829× | 0.9902× | 65/99 |
| Middle | 167.20757 | 194.91952 | 148.64826 | 853.32052 | 195.24314 | Getters | 0.7613× | 0.8890× | 489/792 |

### Each application across the eight intermediate limits

| Case | Primary | Distinct | Best | Best ms | Width ms | Ratio |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| A · Loading the projection cart at an independent cinema | int | 742 | Columns | 0.72886 | 0.63177 | 1.1537× |
| B · Packing tool chests at a repair cafe | int | 376 | Getters | 0.99400 | 0.87004 | 1.1425× |
| C · Ten easy geocaches for a regional trail guide | int | 9 | Columns | 1.03085 | 0.77615 | 1.3282× |
| D · Rooftop planter bays by shade and tap distance | int | 11 | Columns | 1.07277 | 0.80467 | 1.3332× |
| E · Weaving studio swatches for a slate blue sample board | int | 246 | Getters | 2.82956 | 2.87550 | 0.9840× |
| F · Food truck parking at the weekly market | int | 5 | Columns | 2.25065 | 1.98000 | 1.1367× |
| G · Cheese counter packing trays by pickup window | int | 18 | Getters | 1.15652 | 1.01162 | 1.1432× |
| H · Nature exhibition shortlist for landscape frames | str | 5 | Getters | 2.12419 | 4.37050 | 0.4860× |
| I · Shared kiln firing slots for a pottery cooperative | int | 5 | Columns | 0.74144 | 0.42737 | 1.7349× |
| J · Campsite tent hire requests for the packing board | int | 168 | Getters | 1.01415 | 0.94760 | 1.0702× |
| K · Brass band rehearsal case issue queue | str | 3 | Getters | 1.04200 | 2.49475 | 0.4177× |
| L · Hostel laundry bags for the next cart | str | 5 | Getters | 1.49506 | 3.59665 | 0.4157× |
| M · Bread tray deadlines for morning delivery rounds | int | 102 | Getters | 2.32150 | 2.38140 | 0.9748× |
| N · Weekly glasshouse rotation by bloom and display history | int | 29 | Getters | 1.51246 | 1.25446 | 1.2057× |
| O · Backstage puppet rail by rigging start and entrance | int | 2645 | Columns | 1.85600 | 1.93158 | 0.9609× |
| P · Rink sharpening queue by next rental and ice time | int | 24 | Getters | 1.18944 | 1.07342 | 1.1081× |
| Q · Spare clock arbor shims for adjusting end play | int | 18 | Getters | 1.90511 | 1.73725 | 1.0966× |
| R · Wallpaper cartons for the next loading dock transfer | str | 5 | Getters | 1.58998 | 3.58659 | 0.4433× |
| S · Community radio catch-up index by programme and air date | str | 14 | Getters | 0.95440 | 3.33421 | 0.2862× |
| T · Stage prop returns by storage aisle and bay | int | 8 | Columns | 1.09531 | 0.83852 | 1.3062× |
| U · Boardwalk timber cut list by profile and length | str | 4 | Getters | 1.28760 | 3.06992 | 0.4194× |
| V · Art shop shelf refills for one restock cart | int | 107 | Getters | 1.99448 | 1.85700 | 1.0740× |
| W · Aquarium tank labels by gallery and tank number | str | 12 | Getters | 0.62960 | 2.73569 | 0.2301× |
| X · Vintage computer museum photo loop by release year | int | 24 | Getters | 1.33904 | 0.94519 | 1.4167× |
| Y · Bicycle co-op tool repairs by bench and booking slack | str | 4 | Getters | 1.33875 | 3.28677 | 0.4073× |
| Z · Rescue centre dog blanket rotation | int | 21 | Columns | 0.58569 | 0.33967 | 1.7243× |
| AA · Trailer bay shortlist for a hot-air balloon basket | int | 24 | Getters | 1.03921 | 0.88025 | 1.1806× |
| AB · Comic fair table directory in walking order | int | 137 | Getters | 0.95117 | 0.96115 | 0.9896× |
| AC · Site survey shortlist for new public drinking fountains | int | 4 | Columns | 1.99240 | 1.76169 | 1.1310× |
| AD · Campground boat rental pickup queue | int | 682 | Columns | 1.16504 | 0.95704 | 1.2173× |
| AE · Chess puzzle warmups near rating 1600 | int | 656 | Columns | 2.07696 | 1.89202 | 1.0977× |
| AF · New zines for a library quick-read display | int | 156 | Getters | 0.60275 | 0.54740 | 1.1011× |
| AG · Bakery tasting trays by serving round and table route | int | 4 | Columns | 1.39415 | 1.17367 | 1.1879× |
| AH · Matching donated pots for a garden club display | int | 23 | Getters | 1.87802 | 1.69846 | 1.1057× |
| AI · Velodrome pursuit quartet by pace and lap consistency | int | 133 | Getters | 1.82577 | 1.91917 | 0.9513× |
| AJ · Woodwind repair queue by time left to start | int | 19 | Getters | 1.61304 | 1.42854 | 1.1292× |
| AK · Short detours on a self-guided public art walk | int | 14 | Getters | 2.25767 | 2.01890 | 1.1183× |
| AL · Front table selections at an independent bookstore | int | 15 | Columns | 2.45679 | 2.33100 | 1.0540× |
| AM · Wash rack priority for reusable shipping crates | str | 7 | Getters | 1.66840 | 3.90256 | 0.4275× |
| AN · Paint chips for a warm linen sample card | int | 504 | Getters | 3.62431 | 3.47506 | 1.0429× |
| AO · Community projector loan desk pickup queue | str | 56 | Getters | 1.17402 | 5.54600 | 0.2117× |
| AP · Flower show ribbon print queue by pickup time and roll color | int | 15 | Getters | 0.96719 | 0.87898 | 1.1004× |
| AQ · Counting trays for the board game return shelf | int | 9 | Columns | 1.25071 | 1.06058 | 1.1793× |
| AR · Atlas gazetteer by place name and map reference | str | 1861 | Automatic | 2.72838 | 5.47773 | 0.4981× |
| AS · Balloon artist pickup queue by window and shaping time | int | 819 | Columns | 0.85990 | 0.89498 | 0.9608× |
| AT · Reassigning borrowed power tools by handoff margin | int | 24 | Getters | 1.82762 | 1.67296 | 1.0925× |
| AU · Hiking map loops closest to six kilometres | int | 80 | Getters | 2.10675 | 2.30037 | 0.9158× |
| AV · Public piano tune-ups before booked performances | int | 28 | Columns | 1.56469 | 1.31679 | 1.1883× |
| AW · Sleeping bags for the compact gear display | int | 15 | Getters | 0.91400 | 0.68740 | 1.3297× |
| AX · Miniature railway packing sheet by case and padded footprint | int | 513 | Columns | 1.21110 | 1.00879 | 1.2006× |
| AY · Paper mill cutting list by dispatch shift and trim area | int | 18 | Columns | 1.17027 | 0.93842 | 1.2471× |
| AZ · Opening page of a commemorative stamp album | str | 1014 | Getters | 1.81798 | 3.53327 | 0.5145× |
| BA · Travelling circus scenery wagon loading order | str | 18 | Getters | 1.07263 | 4.44092 | 0.2415× |
| BB · Wind observation catalogue by compass sector and speed | int | 16 | Columns | 2.51396 | 2.27740 | 1.1039× |
| BC · Puzzle swap assembly by set and flat edges | str | 188 | Getters | 0.94546 | 4.53525 | 0.2085× |
| BD · Weekly inspections of street tree planting sites | int | 46 | Getters | 0.85717 | 0.97627 | 0.8780× |
| BE · Ice cream van stops by latest departure time | int | 339 | Getters | 1.96704 | 1.88815 | 1.0418× |
| BF · Used camera rotation for an eight-stand shop window | int | 26 | Getters | 0.91400 | 0.67808 | 1.3479× |
| BG · Oboe reed trial tray by response grade and pitch | str | 3 | Getters | 1.62044 | 3.21304 | 0.5043× |
| BH · Next six cans for the hardware shop paint shakers | int | 8 | Columns | 0.63592 | 0.40148 | 1.5839× |
| BI · Golf course obstacle maintenance shortlist | int | 3 | Columns | 1.07140 | 0.82858 | 1.2930× |
| BJ · Frisbee rotation for a twelve-slot loan stand | int | 8 | Columns | 0.59902 | 0.36769 | 1.6292× |
| BK · Spur gears by pitch diameter for a mechanical exhibit | int | 37 | Getters | 1.64679 | 1.65250 | 0.9965× |
| BL · Market stall tea tins for the next refill tray | int | 26 | Getters | 1.65800 | 1.45388 | 1.1404× |
| BM · Print studio stencil returns by drawer and sheet area | str | 48 | Getters | 1.26042 | 5.99483 | 0.2103× |
| BN · Island ferry cargo manifests in unloading order | str | 307 | Getters | 1.22733 | 3.69744 | 0.3319× |
| BO · Bookcloth remnants for a twelve-seat binding workshop | int | 461 | Getters | 2.21544 | 2.20321 | 1.0056× |
| BP · Audio stops along a city walking trail | int | 13 | Columns | 0.61771 | 0.35404 | 1.7447× |
| BQ · Museum conservation queue by condition and start deadline | int | 3 | Columns | 1.06679 | 0.85500 | 1.2477× |
| BR · Toy repair parts tray by pickup round and drawer | int | 4 | Automatic | 1.70077 | 1.36425 | 1.2467× |
| BS · Common rock field guide from outcrop to close-up | str | 15 | Getters | 0.97954 | 3.55271 | 0.2757× |
| BT · Practice bay allocation at a climbing club | int | 5 | Columns | 0.63654 | 0.42475 | 1.4986× |
| BU · Patchwork remnants by spare area and storage bin | int | 384 | Getters | 2.30129 | 2.11283 | 1.0892× |
| BV · Seafront postcards for the 1932 pier opening exhibit | int | 26 | Getters | 1.88211 | 1.72015 | 1.0942× |
| BW · Regatta oar bundles for the staging racks | int | 60 | Getters | 0.94306 | 0.98694 | 0.9555× |
| BX · Gallery framing requests for the next glazing shift | int | 21 | Getters | 1.02054 | 0.79504 | 1.2836× |
| BY · Market garden pick list by van departure and bed route | int | 4 | Columns | 1.59461 | 1.54454 | 1.0324× |
| BZ · Vintage sign exhibition wall plans by display area | str | 24 | Getters | 1.31635 | 5.52550 | 0.2382× |
| CA · Soap batches for the wrapping cart | int | 14 | Getters | 1.22798 | 0.97167 | 1.2638× |
| CB · Kite festival demonstration shortlist | int | 27 | Getters | 2.11167 | 2.07081 | 1.0197× |
| CC · Sports equipment loans awaiting return | str | 30 | Getters | 1.19192 | 5.55460 | 0.2146× |
| CD · Model workshop bench queue by latest start | int | 2239 | Columns | 2.45994 | 2.39477 | 1.0272× |
| CE · First sheet of herb labels in display order | int | 342 | Getters | 1.41256 | 1.17556 | 1.2016× |
| CF · Wettest stations in the overnight rainfall bulletin | int | 276 | Getters | 1.79873 | 1.85304 | 0.9707× |
| CG · Puppet show backdrop painting queue | int | 8 | Columns | 1.04502 | 0.83671 | 1.2490× |
| CH · Aisle seat requests at a theatre ticket desk | str | 5 | Getters | 0.85602 | 2.75173 | 0.3111× |
| CI · Kayak club paddle locker restocking trolley | str | 5 | Getters | 0.82002 | 3.08608 | 0.2657× |
| CJ · Packing donated stationery by pickup time and weight | str | 5 | Getters | 1.46385 | 3.39338 | 0.4314× |
| CK · Campsite cooking kits for the packing queue | str | 17 | Getters | 1.48667 | 4.93633 | 0.3012× |
| CL · Landscape sketch selection for a print proof sheet | int | 4 | Columns | 2.29225 | 2.04242 | 1.1223× |
| CM · Arts festival rehearsal room allocation queue | int | 210 | Columns | 1.06431 | 0.89112 | 1.1943× |
| CN · Amateur sky survey photo catalogue contact sheet | int | 24 | Columns | 0.62944 | 0.43385 | 1.4508× |
| CO · Community garden watering shortlist by bed moisture | int | 36 | Getters | 0.85185 | 0.75169 | 1.1333× |
| CP · Next six jobs for the shared 3D print queue | int | 5 | Columns | 1.13440 | 0.93627 | 1.2116× |
| CQ · Antique map exhibition by gallery and publication period | int | 5 | Columns | 1.14800 | 0.91187 | 1.2589× |
| CR · Chandlery rope offcuts by diameter and price per metre | int | 9 | Columns | 1.28548 | 1.00229 | 1.2825× |
| CS · Packing course signs for a local walking race | str | 5 | Getters | 1.39806 | 3.43200 | 0.4074× |
| CT · Drum shop replacement sticks by weight and delivery | int | 45 | Getters | 1.88629 | 1.72842 | 1.0913× |
| CU · Theatre programme trolley dispatch | int | 339 | Automatic | 0.64681 | 0.82262 | 0.7863× |

The per-application tables allow a different fixed method per application. This is a stricter comparison than the main total. Neither table estimates a universal best limit. The two Python versions ran on one host.
