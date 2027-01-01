# The cost of rounding in a first calculation

[Decision rule](PLAN.md) · [Method](README.md) · [Observations](measurements) · [Rebuild](audit.py)

Method [CR](methods/CR/README.md) had the lowest total on the first 72 initial jobs. It met the transfer target. With 200,000 positions, the 24 application loops took 4,219.809× and 4,055.265× as long overall. The method won 24 and 24 of those 24 comparisons. At eight positions it won 15 and 13. Against the tailored implementations at 200,000 positions it won 7 and 6.

All observations use an already running Python process and already prepared arguments. Each clock covers one method call and its return. Input checks, query parsing, interpreter startup and checking the returned integer are separate. Times are means of job medians over nine blocks. Ratios divide the sum of control medians by the sum for the selected method. A value above one favors that method. The two passes used Python 3.13 and 3.15 on one Apple Silicon Mac.

## Performance by length

| Pass | Inputs | Positions | Control | Control µs | Selected µs | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | applications | 8 | Loop | 1.993 | 1.655 | 1.205× | 16 | 1 | 7 | 0.410× | 2.889× |
| 1 | applications | 200,000 | Loop | 26,361.095 | 4.330 | 6,088.130× | 24 | 0 | 0 | 1,988.309× | 19,654.081× |
| 1 | transfer | 8 | Loop | 2.212 | 1.932 | 1.145× | 15 | 0 | 9 | 0.432× | 4.375× |
| 1 | transfer | 8 | Tailored | 1.288 | 1.932 | 0.667× | 3 | 0 | 21 | 0.360× | 1.613× |
| 1 | transfer | 200,000 | Loop | 25,925.981 | 6.144 | 4,219.809× | 24 | 0 | 0 | 1,628.781× | 18,187.828× |
| 1 | transfer | 200,000 | Tailored | 4.906 | 6.144 | 0.799× | 7 | 0 | 17 | 0.170× | 1.393× |
| 1 | transfer | 10¹⁵ | Tailored | 6.604 | 7.620 | 0.867× | 10 | 1 | 13 | 0.193× | 1.411× |
| 2 | applications | 8 | Loop | 1.847 | 1.575 | 1.173× | 18 | 0 | 6 | 0.456× | 2.723× |
| 2 | applications | 200,000 | Loop | 25,790.882 | 4.439 | 5,809.466× | 24 | 0 | 0 | 1,880.272× | 18,415.700× |
| 2 | transfer | 8 | Loop | 1.929 | 1.913 | 1.008× | 13 | 0 | 11 | 0.407× | 3.523× |
| 2 | transfer | 8 | Tailored | 1.186 | 1.913 | 0.620× | 3 | 0 | 21 | 0.311× | 1.375× |
| 2 | transfer | 200,000 | Loop | 25,626.906 | 6.319 | 4,055.265× | 24 | 0 | 0 | 1,554.927× | 13,541.793× |
| 2 | transfer | 200,000 | Tailored | 5.000 | 6.319 | 0.791× | 6 | 0 | 18 | 0.181× | 1.884× |
| 2 | transfer | 10¹⁵ | Tailored | 7.356 | 8.736 | 0.842× | 7 | 0 | 17 | 0.124× | 1.286× |

## The 24 general methods

Mean microseconds per job across all three lengths. The first time column alone determined the choice. The methods are listed in order of that column. Each method receives the same ten coefficients, even when only a few terms matter.

| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 |
| --- | ---: | ---: | ---: | ---: |
| [CR](methods/CR/candidate.py) | 3.707 | 3.782 | 5.232 | 5.656 |
| [AS](methods/AS/candidate.py) | 3.763 | 3.912 | 5.235 | 5.704 |
| [BY](methods/BY/candidate.py) | 4.193 | 4.192 | 5.766 | 6.009 |
| [BP](methods/BP/candidate.py) | 4.195 | 4.689 | 5.920 | 6.631 |
| [BH](methods/BH/candidate.py) | 4.250 | 4.230 | 5.881 | 6.214 |
| [R](methods/R/candidate.py) | 4.351 | 4.334 | 5.942 | 6.281 |
| [BQ](methods/BQ/candidate.py) | 4.372 | 4.614 | 6.061 | 6.619 |
| [AA](methods/AA/candidate.py) | 4.387 | 4.790 | 5.922 | 6.842 |
| [G](methods/G/candidate.py) | 4.409 | 4.440 | 5.843 | 6.163 |
| [AN](methods/AN/candidate.py) | 4.456 | 4.398 | 5.880 | 6.145 |
| [AY](methods/AY/candidate.py) | 4.477 | 4.619 | 6.101 | 6.571 |
| [BJ](methods/BJ/candidate.py) | 4.493 | 4.750 | 6.340 | 6.880 |
| [AE](methods/AE/candidate.py) | 4.521 | 4.621 | 6.182 | 6.578 |
| [BW](methods/BW/candidate.py) | 4.535 | 4.894 | 6.185 | 6.746 |
| [BT](methods/BT/candidate.py) | 4.584 | 4.858 | 6.333 | 7.124 |
| [CJ](methods/CJ/candidate.py) | 4.675 | 4.634 | 6.462 | 6.540 |
| [BO](methods/BO/candidate.py) | 4.678 | 4.803 | 6.703 | 7.261 |
| [BD](methods/BD/candidate.py) | 4.946 | 5.276 | 7.060 | 7.699 |
| [V](methods/V/candidate.py) | 4.994 | 5.399 | 6.983 | 7.479 |
| [CI](methods/CI/candidate.py) | 5.031 | 4.974 | 6.932 | 7.084 |
| [BU](methods/BU/candidate.py) | 5.040 | 5.260 | 7.123 | 7.643 |
| [CO](methods/CO/candidate.py) | 5.096 | 5.530 | 6.712 | 7.444 |
| [AM](methods/AM/candidate.py) | 5.316 | 5.172 | 7.655 | 7.745 |
| [D](methods/D/candidate.py) | 5.759 | 6.209 | 7.796 | 8.641 |

## Individual transfer ratios on pass 1

The first two columns compare with each application's loop. The final three compare with the corresponding tailored solver. No loop was run at 10¹⁵.

| Application | Loop 8 | Loop 200,000 | Tailored 8 | Tailored 200,000 | Tailored 10¹⁵ |
| --- | ---: | ---: | ---: | ---: | ---: |
| [D](transfer/D/workload.py) · [solver](specialists/D/specialist.py) | 1.962× | 3,539.792× | 0.693× | 1.189× | 1.030× |
| [G](transfer/G/workload.py) · [solver](specialists/G/specialist.py) | 1.143× | 5,480.866× | 0.619× | 0.473× | 0.735× |
| [R](transfer/R/workload.py) · [solver](specialists/R/specialist.py) | 4.375× | 18,187.828× | 0.750× | 0.844× | 0.861× |
| [V](transfer/V/workload.py) · [solver](specialists/V/specialist.py) | 0.820× | 3,611.612× | 0.360× | 0.755× | 0.765× |
| [AA](transfer/AA/workload.py) · [solver](specialists/AA/specialist.py) | 0.710× | 3,036.065× | 0.594× | 0.193× | 0.193× |
| [AE](transfer/AE/workload.py) · [solver](specialists/AE/specialist.py) | 0.791× | 5,161.904× | 0.895× | 0.856× | 0.957× |
| [AM](transfer/AM/workload.py) · [solver](specialists/AM/specialist.py) | 1.110× | 3,942.176× | 0.844× | 1.031× | 1.110× |
| [AN](transfer/AN/workload.py) · [solver](specialists/AN/specialist.py) | 2.239× | 6,519.397× | 0.666× | 1.045× | 1.085× |
| [AS](transfer/AS/workload.py) · [solver](specialists/AS/specialist.py) | 0.632× | 3,241.325× | 0.406× | 0.719× | 0.774× |
| [AY](transfer/AY/workload.py) · [solver](specialists/AY/specialist.py) | 2.610× | 7,326.459× | 0.783× | 0.769× | 0.969× |
| [BD](transfer/BD/workload.py) · [solver](specialists/BD/specialist.py) | 0.729× | 6,216.400× | 0.475× | 0.422× | 0.432× |
| [BH](transfer/BH/workload.py) · [solver](specialists/BH/specialist.py) | 3.161× | 11,578.283× | 1.212× | 1.181× | 1.268× |
| [BJ](transfer/BJ/workload.py) · [solver](specialists/BJ/specialist.py) | 1.396× | 4,405.081× | 0.855× | 0.909× | 1.012× |
| [BO](transfer/BO/workload.py) · [solver](specialists/BO/specialist.py) | 1.636× | 2,046.212× | 0.636× | 1.124× | 1.266× |
| [BP](transfer/BP/workload.py) · [solver](specialists/BP/specialist.py) | 0.432× | 1,628.781× | 0.432× | 0.887× | 0.760× |
| [BQ](transfer/BQ/workload.py) · [solver](specialists/BQ/specialist.py) | 0.567× | 2,458.310× | 0.606× | 0.473× | 0.512× |
| [BT](transfer/BT/workload.py) · [solver](specialists/BT/specialist.py) | 1.500× | 8,994.696× | 0.770× | 1.393× | 1.411× |
| [BU](transfer/BU/workload.py) · [solver](specialists/BU/specialist.py) | 1.773× | 12,177.105× | 1.613× | 0.509× | 0.484× |
| [BW](transfer/BW/workload.py) · [solver](specialists/BW/specialist.py) | 1.770× | 3,708.552× | 0.962× | 0.975× | 1.140× |
| [BY](transfer/BY/workload.py) · [solver](specialists/BY/specialist.py) | 2.408× | 4,149.863× | 0.727× | 1.099× | 1.238× |
| [CI](transfer/CI/workload.py) · [solver](specialists/CI/specialist.py) | 0.500× | 2,492.647× | 0.465× | 0.817× | 0.789× |
| [CJ](transfer/CJ/workload.py) · [solver](specialists/CJ/specialist.py) | 2.000× | 3,567.295× | 0.556× | 0.981× | 1.000× |
| [CO](transfer/CO/workload.py) · [solver](specialists/CO/specialist.py) | 0.979× | 2,440.051× | 1.085× | 0.170× | 0.222× |
| [CR](transfer/CR/workload.py) · [solver](specialists/CR/specialist.py) | 2.116× | 8,446.740× | 0.770× | 0.898× | 1.033× |

## Individual transfer ratios on pass 2

The first two columns compare with each application's loop. The final three compare with the corresponding tailored solver. No loop was run at 10¹⁵.

| Application | Loop 8 | Loop 200,000 | Tailored 8 | Tailored 200,000 | Tailored 10¹⁵ |
| --- | ---: | ---: | ---: | ---: | ---: |
| [D](transfer/D/workload.py) · [solver](specialists/D/specialist.py) | 1.452× | 3,230.092× | 0.581× | 1.185× | 1.179× |
| [G](transfer/G/workload.py) · [solver](specialists/G/specialist.py) | 0.999× | 6,022.810× | 0.745× | 0.438× | 0.786× |
| [R](transfer/R/workload.py) · [solver](specialists/R/specialist.py) | 3.523× | 13,541.793× | 0.696× | 0.718× | 0.851× |
| [V](transfer/V/workload.py) · [solver](specialists/V/specialist.py) | 0.640× | 4,080.692× | 0.320× | 0.835× | 0.809× |
| [AA](transfer/AA/workload.py) · [solver](specialists/AA/specialist.py) | 0.600× | 3,184.547× | 0.500× | 0.189× | 0.199× |
| [AE](transfer/AE/workload.py) · [solver](specialists/AE/specialist.py) | 0.706× | 5,084.023× | 0.824× | 0.845× | 0.983× |
| [AM](transfer/AM/workload.py) · [solver](specialists/AM/specialist.py) | 0.919× | 4,179.487× | 0.806× | 1.048× | 1.173× |
| [AN](transfer/AN/workload.py) · [solver](specialists/AN/specialist.py) | 2.001× | 4,974.007× | 0.546× | 1.008× | 1.098× |
| [AS](transfer/AS/workload.py) · [solver](specialists/AS/specialist.py) | 0.424× | 3,055.369× | 0.311× | 0.616× | 0.701× |
| [AY](transfer/AY/workload.py) · [solver](specialists/AY/specialist.py) | 2.360× | 7,492.215× | 0.759× | 0.871× | 0.967× |
| [BD](transfer/BD/workload.py) · [solver](specialists/BD/specialist.py) | 0.684× | 4,933.303× | 0.456× | 0.394× | 0.445× |
| [BH](transfer/BH/workload.py) · [solver](specialists/BH/specialist.py) | 2.998× | 10,100.466× | 1.249× | 1.119× | 1.174× |
| [BJ](transfer/BJ/workload.py) · [solver](specialists/BJ/specialist.py) | 1.128× | 4,105.048× | 0.745× | 0.876× | 0.915× |
| [BO](transfer/BO/workload.py) · [solver](specialists/BO/specialist.py) | 1.375× | 2,075.408× | 0.813× | 1.199× | 1.232× |
| [BP](transfer/BP/workload.py) · [solver](specialists/BP/specialist.py) | 0.407× | 1,554.927× | 0.341× | 0.771× | 0.740× |
| [BQ](transfer/BQ/workload.py) · [solver](specialists/BQ/specialist.py) | 0.560× | 2,696.190× | 0.530× | 0.504× | 0.534× |
| [BT](transfer/BT/workload.py) · [solver](specialists/BT/specialist.py) | 1.781× | 7,244.841× | 0.826× | 1.884× | 1.286× |
| [BU](transfer/BU/workload.py) · [solver](specialists/BU/specialist.py) | 1.594× | 12,654.804× | 1.375× | 0.706× | 0.485× |
| [BW](transfer/BW/workload.py) · [solver](specialists/BW/specialist.py) | 1.809× | 4,144.173× | 1.096× | 0.946× | 0.955× |
| [BY](transfer/BY/workload.py) · [solver](specialists/BY/specialist.py) | 2.088× | 4,417.149× | 0.696× | 0.991× | 1.059× |
| [CI](transfer/CI/workload.py) · [solver](specialists/CI/specialist.py) | 0.520× | 2,882.246× | 0.507× | 0.722× | 0.754× |
| [CJ](transfer/CJ/workload.py) · [solver](specialists/CJ/specialist.py) | 1.944× | 2,947.246× | 0.667× | 0.849× | 0.896× |
| [CO](transfer/CO/workload.py) · [solver](specialists/CO/specialist.py) | 0.604× | 2,022.047× | 0.755× | 0.181× | 0.124× |
| [CR](transfer/CR/workload.py) · [solver](specialists/CR/specialist.py) | 2.172× | 7,823.878× | 0.825× | 0.900× | 0.956× |

The timers captured 65,232 calls with exact integer checks, including 62,208 general solutions, 1,728 loop calls and 1,296 tailored solutions. The recorded files contain nanoseconds for each call, a reproducible schedule, input identifiers and fingerprints of the arguments and expected answer.
