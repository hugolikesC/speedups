# What changed when the small-query limit moved

[Plan](CUTOFF.md) · [Collector](cutoff.py) · [Verification](cut_audit.py) · [First pass](measurements/cut-1.jsonl) · [Second pass](measurements/cut-2.jsonl)

The old rule took 7.676× and 8.026× the time of the revised rule on the twelve 64-by-64 jobs. The worst result against the fixed scalar method at that size occurred on [V](boundary/V/README.md) in pass 2. The fixed method took 32,375 ns. The new method took 35,625 ns, a 10.039% increase. The 10% limit was missed.

Across all 432 jobs the fixed scalar method took 1.042× and 1.049× as long. For the 96 small jobs it took 3.227× and 3.249× as long. The full recommendation rule failed. The boundary is very close. Clock variation could change the maximum. The original threshold stands for this test.

C considers small methods only for tables of at most eight rows each and a product at most 256. A uses the previous cutoff, B uses the grouped method, F always uses the same scalar solver and D runs the literal Python comprehension for products up to 4,096. Each job has nine interleaved calls per eligible method on CPython 3.13 and again on 3.15. Both job and call order reverse. The 36,144 timed calls on one Apple Silicon Mac all returned exact integers. Timings exclude imports, parsing and public argument checks. They include the size decision.

Each ratio divides the rival’s sum of job medians by C’s sum on matching jobs. A ratio over one favors C. Groups overlap. The low and high columns describe individual jobs.

| Pass | Group | Rival | Jobs | C ms | Rival ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | All | A | 432 | 34.0247 | 44.1066 | 1.2963× | 241 | 2 | 189 | 0.2379× | 12.7333× |
| 1 | All | F | 432 | 34.0247 | 35.4432 | 1.0417× | 221 | 2 | 209 | 0.7007× | 16.1328× |
| 1 | All | B | 432 | 34.0247 | 49.5182 | 1.4554× | 429 | 0 | 3 | 0.9081× | 10.2213× |
| 1 | All | D | 280 | 8.3840 | 14.7061 | 1.7541× | 88 | 0 | 192 | 0.0763× | 7.3946× |
| 1 | 64 by 64 | A | 12 | 0.5628 | 4.3206 | 7.6765× | 12 | 0 | 0 | 2.9827× | 11.5532× |
| 1 | 64 by 64 | F | 12 | 0.5628 | 0.5520 | 0.9808× | 3 | 0 | 9 | 0.9123× | 1.0772× |
| 1 | 64 by 64 | B | 12 | 0.5628 | 0.8542 | 1.5177× | 12 | 0 | 0 | 1.3403× | 1.7725× |
| 1 | 64 by 64 | D | 12 | 0.5628 | 2.6015 | 4.6221× | 12 | 0 | 0 | 2.2207× | 7.3946× |
| 1 | Two tables | A | 264 | 13.7952 | 22.7631 | 1.6501× | 157 | 1 | 106 | 0.2379× | 12.7333× |
| 1 | Two tables | F | 264 | 13.7952 | 14.5300 | 1.0533× | 134 | 1 | 129 | 0.8254× | 15.1667× |
| 1 | Two tables | B | 264 | 13.7952 | 21.9972 | 1.5946× | 264 | 0 | 0 | 1.0229× | 10.2213× |
| 1 | Two tables | D | 216 | 6.8708 | 13.2687 | 1.9312× | 73 | 0 | 143 | 0.0763× | 7.3946× |
| 1 | Uneven pairs | A | 96 | 4.2718 | 4.9380 | 1.1560× | 47 | 0 | 49 | 0.2379× | 2.9800× |
| 1 | Uneven pairs | F | 96 | 4.2718 | 4.1815 | 0.9789× | 34 | 1 | 61 | 0.8254× | 1.1016× |
| 1 | Uneven pairs | B | 96 | 4.2718 | 6.5120 | 1.5244× | 96 | 0 | 0 | 1.0229× | 2.3136× |
| 1 | Uneven pairs | D | 96 | 4.2718 | 6.9552 | 1.6282× | 38 | 0 | 58 | 0.0763× | 4.9049× |
| 1 | Three or more | A | 168 | 20.2295 | 21.3434 | 1.0551× | 84 | 1 | 83 | 0.4486× | 9.2743× |
| 1 | Three or more | F | 168 | 20.2295 | 20.9133 | 1.0338× | 87 | 1 | 80 | 0.7007× | 16.1328× |
| 1 | Three or more | B | 168 | 20.2295 | 27.5211 | 1.3604× | 165 | 0 | 3 | 0.9081× | 9.4906× |
| 1 | Three or more | D | 64 | 1.5132 | 1.4373 | 0.9499× | 15 | 0 | 49 | 0.1592× | 4.8195× |
| 1 | Small | A | 96 | 0.7616 | 0.7987 | 1.0487× | 71 | 1 | 24 | 0.8322× | 1.3356× |
| 1 | Small | F | 96 | 0.7616 | 2.4578 | 3.2272× | 96 | 0 | 0 | 1.0880× | 16.1328× |
| 1 | Small | B | 96 | 0.7616 | 3.2205 | 4.2286× | 96 | 0 | 0 | 1.6840× | 10.2213× |
| 1 | Small | D | 96 | 0.7616 | 0.3025 | 0.3972× | 2 | 0 | 94 | 0.1558× | 1.1102× |
| 2 | All | A | 432 | 34.1246 | 44.2615 | 1.2971× | 225 | 1 | 206 | 0.2148× | 12.2374× |
| 2 | All | F | 432 | 34.1246 | 35.7878 | 1.0487× | 226 | 2 | 204 | 0.7497× | 15.2851× |
| 2 | All | B | 432 | 34.1246 | 48.6959 | 1.4270× | 430 | 0 | 2 | 0.9137× | 10.3158× |
| 2 | All | D | 280 | 8.5156 | 12.1179 | 1.4230× | 78 | 0 | 202 | 0.0528× | 6.2774× |
| 2 | 64 by 64 | A | 12 | 0.5557 | 4.4599 | 8.0257× | 12 | 0 | 0 | 2.6798× | 12.0456× |
| 2 | 64 by 64 | F | 12 | 0.5557 | 0.5538 | 0.9966× | 5 | 0 | 7 | 0.9088× | 1.0645× |
| 2 | 64 by 64 | B | 12 | 0.5557 | 0.8272 | 1.4886× | 12 | 0 | 0 | 1.2635× | 1.7675× |
| 2 | 64 by 64 | D | 12 | 0.5557 | 2.2058 | 3.9693× | 12 | 0 | 0 | 1.4671× | 6.0390× |
| 2 | Two tables | A | 264 | 13.8779 | 23.0816 | 1.6632× | 151 | 1 | 112 | 0.2148× | 12.2374× |
| 2 | Two tables | F | 264 | 13.8779 | 14.6638 | 1.0566× | 142 | 2 | 120 | 0.7497× | 13.5000× |
| 2 | Two tables | B | 264 | 13.8779 | 21.5279 | 1.5512× | 264 | 0 | 0 | 1.0582× | 9.6930× |
| 2 | Two tables | D | 216 | 7.0293 | 11.0215 | 1.5679× | 67 | 0 | 149 | 0.0528× | 6.2774× |
| 2 | Uneven pairs | A | 96 | 4.4148 | 5.0920 | 1.1534× | 43 | 1 | 52 | 0.2148× | 3.1498× |
| 2 | Uneven pairs | F | 96 | 4.4148 | 4.3616 | 0.9879× | 44 | 1 | 51 | 0.7715× | 1.4441× |
| 2 | Uneven pairs | B | 96 | 4.4148 | 6.5113 | 1.4749× | 96 | 0 | 0 | 1.0582× | 2.2890× |
| 2 | Uneven pairs | D | 96 | 4.4148 | 5.7550 | 1.3036× | 34 | 0 | 62 | 0.0528× | 4.0890× |
| 2 | Three or more | A | 168 | 20.2467 | 21.1799 | 1.0461× | 74 | 0 | 94 | 0.5040× | 8.5527× |
| 2 | Three or more | F | 168 | 20.2467 | 21.1240 | 1.0433× | 84 | 0 | 84 | 0.8284× | 15.2851× |
| 2 | Three or more | B | 168 | 20.2467 | 27.1680 | 1.3419× | 166 | 0 | 2 | 0.9137× | 10.3158× |
| 2 | Three or more | D | 64 | 1.4863 | 1.0964 | 0.7376× | 11 | 0 | 53 | 0.1334× | 3.5903× |
| 2 | Small | A | 96 | 0.7576 | 0.7849 | 1.0360× | 67 | 0 | 29 | 0.8305× | 1.4440× |
| 2 | Small | F | 96 | 0.7576 | 2.4615 | 3.2491× | 96 | 0 | 0 | 1.0923× | 15.2851× |
| 2 | Small | B | 96 | 0.7576 | 3.2769 | 4.3255× | 96 | 0 | 0 | 1.6622× | 10.3158× |
| 2 | Small | D | 96 | 0.7576 | 0.2455 | 0.3240× | 0 | 0 | 96 | 0.1334× | 0.9469× |

## Pass 1 medians in nanoseconds

| Formula | Shape | C | A | F | B | D |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [D](boundary/D/README.md) | 1 × 1 | 1791 | 2209 | 19917 | 12209 | 791 |
| [D](boundary/D/README.md) | 2 × 2 | 6667 | 7291 | 24709 | 42500 | 1666 |
| [D](boundary/D/README.md) | 4 × 4 | 9125 | 9417 | 23750 | 36708 | 2583 |
| [D](boundary/D/README.md) | 5 × 5 | 10833 | 11584 | 24958 | 38167 | 3792 |
| [D](boundary/D/README.md) | 8 × 8 | 12209 | 13708 | 27959 | 42000 | 5250 |
| [D](boundary/D/README.md) | 12 × 12 | 28541 | 24083 | 31750 | 47500 | 10542 |
| [D](boundary/D/README.md) | 16 × 16 | 33250 | 28333 | 30959 | 49625 | 13666 |
| [D](boundary/D/README.md) | 32 × 32 | 38167 | 60083 | 39375 | 57708 | 37208 |
| [D](boundary/D/README.md) | 63 × 63 | 54667 | 146208 | 53500 | 81375 | 107625 |
| [D](boundary/D/README.md) | 64 × 64 | 52875 | 157708 | 56958 | 79792 | 117417 |
| [D](boundary/D/README.md) | 65 × 65 | 55417 | 63292 | 54791 | 76792 | — |
| [D](boundary/D/README.md) | 96 × 96 | 71667 | 84417 | 71500 | 96833 | — |
| [D](boundary/D/README.md) | 128 × 128 | 88125 | 108250 | 83208 | 119500 | — |
| [D](boundary/D/README.md) | 1024 × 1024 | 474459 | 474166 | 472667 | 592291 | — |
| [D](boundary/D/README.md) | 1 × 64 | 32750 | 7792 | 34375 | 43208 | 2500 |
| [D](boundary/D/README.md) | 64 × 1 | 29916 | 12125 | 26667 | 43625 | 6333 |
| [D](boundary/D/README.md) | 3 × 80 | 39541 | 14709 | 40584 | 55167 | 7334 |
| [D](boundary/D/README.md) | 80 × 3 | 32916 | 25125 | 30375 | 65042 | 12375 |
| [D](boundary/D/README.md) | 8 × 128 | 54917 | 36834 | 53875 | 70708 | 24708 |
| [D](boundary/D/README.md) | 128 × 8 | 52875 | 56083 | 50834 | 78542 | 35750 |
| [D](boundary/D/README.md) | 16 × 256 | 77375 | 81958 | 77458 | 96833 | 75708 |
| [D](boundary/D/README.md) | 256 × 16 | 81500 | 83208 | 76083 | 117541 | 106583 |
| [G](boundary/G/README.md) | 1 × 1 | 834 | 1000 | 9917 | 7167 | 375 |
| [G](boundary/G/README.md) | 2 × 2 | 5667 | 6083 | 24208 | 34917 | 1084 |
| [G](boundary/G/README.md) | 4 × 4 | 7542 | 8208 | 26208 | 39541 | 2000 |
| [G](boundary/G/README.md) | 5 × 5 | 9708 | 9208 | 26292 | 39250 | 2750 |
| [G](boundary/G/README.md) | 8 × 8 | 14416 | 15042 | 28875 | 44750 | 5208 |
| [G](boundary/G/README.md) | 12 × 12 | 25792 | 25791 | 28875 | 46000 | 11000 |
| [G](boundary/G/README.md) | 16 × 16 | 31750 | 42500 | 30125 | 50417 | 20292 |
| [G](boundary/G/README.md) | 32 × 32 | 37958 | 147916 | 38084 | 61250 | 80250 |
| [G](boundary/G/README.md) | 63 × 63 | 51959 | 554208 | 50875 | 81375 | 305875 |
| [G](boundary/G/README.md) | 64 × 64 | 50000 | 533958 | 47792 | 79208 | 296958 |
| [G](boundary/G/README.md) | 65 × 65 | 55542 | 53959 | 51125 | 92583 | — |
| [G](boundary/G/README.md) | 96 × 96 | 60792 | 65125 | 61833 | 99000 | — |
| [G](boundary/G/README.md) | 128 × 128 | 73292 | 80792 | 72542 | 115708 | — |
| [G](boundary/G/README.md) | 1024 × 1024 | 387208 | 386959 | 389042 | 628375 | — |
| [G](boundary/G/README.md) | 1 × 64 | 25916 | 7208 | 22250 | 36291 | 4083 |
| [G](boundary/G/README.md) | 64 × 1 | 30833 | 13417 | 31208 | 51875 | 7166 |
| [G](boundary/G/README.md) | 3 × 80 | 39375 | 38500 | 36666 | 52625 | 17500 |
| [G](boundary/G/README.md) | 80 × 3 | 37041 | 41375 | 39125 | 67958 | 20625 |
| [G](boundary/G/README.md) | 8 × 128 | 47250 | 122500 | 48500 | 67250 | 66917 |
| [G](boundary/G/README.md) | 128 × 8 | 54542 | 148416 | 50459 | 91792 | 81000 |
| [G](boundary/G/README.md) | 16 × 256 | 72416 | 68584 | 70208 | 96334 | 291000 |
| [G](boundary/G/README.md) | 256 × 16 | 84042 | 79375 | 78791 | 144334 | 310541 |
| [R](boundary/R/README.md) | 1 × 1 | 1750 | 1959 | 16542 | 12000 | 584 |
| [R](boundary/R/README.md) | 2 × 2 | 5667 | 5500 | 22834 | 31708 | 1042 |
| [R](boundary/R/README.md) | 4 × 4 | 8583 | 8250 | 25334 | 37750 | 2250 |
| [R](boundary/R/README.md) | 5 × 5 | 8375 | 9041 | 25292 | 38250 | 2833 |
| [R](boundary/R/README.md) | 8 × 8 | 14458 | 15208 | 26959 | 40250 | 5583 |
| [R](boundary/R/README.md) | 12 × 12 | 26000 | 26709 | 25625 | 45208 | 11541 |
| [R](boundary/R/README.md) | 16 × 16 | 27458 | 40459 | 28917 | 44625 | 18833 |
| [R](boundary/R/README.md) | 32 × 32 | 36125 | 143834 | 37834 | 59375 | 70458 |
| [R](boundary/R/README.md) | 63 × 63 | 49375 | 422417 | 51375 | 72291 | 240291 |
| [R](boundary/R/README.md) | 64 × 64 | 48708 | 409375 | 46667 | 69708 | 235416 |
| [R](boundary/R/README.md) | 65 × 65 | 44625 | 44833 | 48333 | 69459 | — |
| [R](boundary/R/README.md) | 96 × 96 | 61583 | 60583 | 62291 | 90291 | — |
| [R](boundary/R/README.md) | 128 × 128 | 74583 | 74750 | 70917 | 104958 | — |
| [R](boundary/R/README.md) | 1024 × 1024 | 445208 | 440542 | 440625 | 639209 | — |
| [R](boundary/R/README.md) | 1 × 64 | 27916 | 7917 | 23042 | 41000 | 5500 |
| [R](boundary/R/README.md) | 64 × 1 | 26875 | 13167 | 25083 | 42542 | 6833 |
| [R](boundary/R/README.md) | 3 × 80 | 36125 | 41375 | 36791 | 51708 | 18167 |
| [R](boundary/R/README.md) | 80 × 3 | 41791 | 48667 | 40792 | 64333 | 23125 |
| [R](boundary/R/README.md) | 8 × 128 | 52125 | 142250 | 47708 | 67875 | 71292 |
| [R](boundary/R/README.md) | 128 × 8 | 60250 | 114042 | 59084 | 89500 | 61000 |
| [R](boundary/R/README.md) | 16 × 256 | 73791 | 73125 | 67417 | 105209 | 293083 |
| [R](boundary/R/README.md) | 256 × 16 | 88417 | 85750 | 87042 | 132167 | 236416 |
| [V](boundary/V/README.md) | 1 × 1 | 1458 | 1583 | 12209 | 10500 | 459 |
| [V](boundary/V/README.md) | 2 × 2 | 5083 | 4625 | 19209 | 29417 | 792 |
| [V](boundary/V/README.md) | 4 × 4 | 6875 | 6584 | 20833 | 34333 | 1792 |
| [V](boundary/V/README.md) | 5 × 5 | 7542 | 9250 | 21250 | 35083 | 2291 |
| [V](boundary/V/README.md) | 8 × 8 | 13042 | 12125 | 22417 | 36709 | 4584 |
| [V](boundary/V/README.md) | 12 × 12 | 21042 | 20334 | 23625 | 39458 | 8583 |
| [V](boundary/V/README.md) | 16 × 16 | 23458 | 32041 | 21917 | 39291 | 14666 |
| [V](boundary/V/README.md) | 32 × 32 | 26166 | 103500 | 25500 | 45750 | 54958 |
| [V](boundary/V/README.md) | 63 × 63 | 32667 | 415959 | 34875 | 61125 | 222584 |
| [V](boundary/V/README.md) | 64 × 64 | 35708 | 412542 | 34667 | 63292 | 224750 |
| [V](boundary/V/README.md) | 65 × 65 | 37083 | 39000 | 36375 | 66167 | — |
| [V](boundary/V/README.md) | 96 × 96 | 46375 | 51292 | 45041 | 82416 | — |
| [V](boundary/V/README.md) | 128 × 128 | 47667 | 57833 | 50541 | 91625 | — |
| [V](boundary/V/README.md) | 1024 × 1024 | 285458 | 280458 | 287959 | 537250 | — |
| [V](boundary/V/README.md) | 1 × 64 | 17667 | 10042 | 18500 | 29541 | 4584 |
| [V](boundary/V/README.md) | 64 × 1 | 21625 | 12209 | 19958 | 37458 | 6000 |
| [V](boundary/V/README.md) | 3 × 80 | 27958 | 29875 | 28750 | 44958 | 13333 |
| [V](boundary/V/README.md) | 80 × 3 | 29250 | 24125 | 28209 | 57542 | 12167 |
| [V](boundary/V/README.md) | 8 × 128 | 35625 | 102958 | 32500 | 54416 | 53625 |
| [V](boundary/V/README.md) | 128 × 8 | 35375 | 105416 | 34292 | 73000 | 56250 |
| [V](boundary/V/README.md) | 16 × 256 | 49667 | 48291 | 47250 | 73083 | 204792 |
| [V](boundary/V/README.md) | 256 × 16 | 52084 | 55042 | 49833 | 120500 | 224375 |
| [AA](boundary/AA/README.md) | 1 × 1 | 1875 | 2250 | 16417 | 13625 | 708 |
| [AA](boundary/AA/README.md) | 2 × 2 | 5625 | 6458 | 20542 | 30875 | 1000 |
| [AA](boundary/AA/README.md) | 4 × 4 | 6667 | 8250 | 21500 | 36000 | 2083 |
| [AA](boundary/AA/README.md) | 5 × 5 | 9083 | 8375 | 22167 | 36375 | 2500 |
| [AA](boundary/AA/README.md) | 8 × 8 | 14375 | 13959 | 23417 | 38833 | 6083 |
| [AA](boundary/AA/README.md) | 12 × 12 | 22250 | 18416 | 23292 | 40792 | 8041 |
| [AA](boundary/AA/README.md) | 16 × 16 | 23583 | 29500 | 25750 | 43875 | 14958 |
| [AA](boundary/AA/README.md) | 32 × 32 | 31542 | 53917 | 27833 | 52750 | 36458 |
| [AA](boundary/AA/README.md) | 63 × 63 | 39375 | 132750 | 39042 | 65750 | 106417 |
| [AA](boundary/AA/README.md) | 64 × 64 | 40000 | 140083 | 38583 | 70292 | 112958 |
| [AA](boundary/AA/README.md) | 65 × 65 | 40833 | 38250 | 38208 | 69459 | — |
| [AA](boundary/AA/README.md) | 96 × 96 | 51958 | 48208 | 48250 | 86458 | — |
| [AA](boundary/AA/README.md) | 128 × 128 | 59625 | 57375 | 59750 | 102459 | — |
| [AA](boundary/AA/README.md) | 1024 × 1024 | 318917 | 315458 | 319250 | 526625 | — |
| [AA](boundary/AA/README.md) | 1 × 64 | 21333 | 5791 | 20500 | 34333 | 2083 |
| [AA](boundary/AA/README.md) | 64 × 1 | 24709 | 8625 | 23417 | 41250 | 3541 |
| [AA](boundary/AA/README.md) | 3 × 80 | 34333 | 14584 | 31208 | 47875 | 6875 |
| [AA](boundary/AA/README.md) | 80 × 3 | 31292 | 16000 | 28792 | 58583 | 8083 |
| [AA](boundary/AA/README.md) | 8 × 128 | 38833 | 33042 | 38833 | 58083 | 23500 |
| [AA](boundary/AA/README.md) | 128 × 8 | 36208 | 38541 | 36167 | 75292 | 27625 |
| [AA](boundary/AA/README.md) | 16 × 256 | 59416 | 63042 | 56958 | 88250 | 83041 |
| [AA](boundary/AA/README.md) | 256 × 16 | 56792 | 57958 | 59833 | 114208 | 97541 |
| [AE](boundary/AE/README.md) | 1 × 1 | 791 | 875 | 7625 | 6792 | 375 |
| [AE](boundary/AE/README.md) | 2 × 2 | 5500 | 5250 | 19583 | 27458 | 917 |
| [AE](boundary/AE/README.md) | 4 × 4 | 7083 | 6792 | 21959 | 32416 | 1917 |
| [AE](boundary/AE/README.md) | 5 × 5 | 7041 | 8500 | 21500 | 31667 | 2667 |
| [AE](boundary/AE/README.md) | 8 × 8 | 12250 | 12125 | 24958 | 36459 | 6083 |
| [AE](boundary/AE/README.md) | 12 × 12 | 24917 | 22458 | 21958 | 37250 | 11958 |
| [AE](boundary/AE/README.md) | 16 × 16 | 24792 | 33375 | 22375 | 40250 | 20250 |
| [AE](boundary/AE/README.md) | 32 × 32 | 30625 | 109792 | 27375 | 47792 | 77583 |
| [AE](boundary/AE/README.md) | 63 × 63 | 44458 | 426041 | 41250 | 68875 | 308041 |
| [AE](boundary/AE/README.md) | 64 × 64 | 41083 | 408083 | 38667 | 63667 | 303792 |
| [AE](boundary/AE/README.md) | 65 × 65 | 40667 | 41625 | 39166 | 66292 | — |
| [AE](boundary/AE/README.md) | 96 × 96 | 53084 | 56875 | 52625 | 85292 | — |
| [AE](boundary/AE/README.md) | 128 × 128 | 62916 | 68500 | 60875 | 100292 | — |
| [AE](boundary/AE/README.md) | 1024 × 1024 | 385459 | 382333 | 385667 | 627625 | — |
| [AE](boundary/AE/README.md) | 1 × 64 | 20292 | 7583 | 19500 | 33667 | 5458 |
| [AE](boundary/AE/README.md) | 64 × 1 | 23000 | 10583 | 22333 | 42667 | 7958 |
| [AE](boundary/AE/README.md) | 3 × 80 | 34667 | 31292 | 32250 | 45459 | 17083 |
| [AE](boundary/AE/README.md) | 80 × 3 | 33458 | 33958 | 31083 | 58541 | 21083 |
| [AE](boundary/AE/README.md) | 8 × 128 | 44750 | 105625 | 44417 | 56250 | 73750 |
| [AE](boundary/AE/README.md) | 128 × 8 | 44000 | 112458 | 42125 | 78750 | 79708 |
| [AE](boundary/AE/README.md) | 16 × 256 | 67250 | 70667 | 65041 | 85958 | 307125 |
| [AE](boundary/AE/README.md) | 256 × 16 | 64875 | 61625 | 63167 | 127625 | 318208 |
| [AM](boundary/AM/README.md) | 1 × 1 | 1709 | 1958 | 19917 | 11042 | 667 |
| [AM](boundary/AM/README.md) | 2 × 2 | 5708 | 4750 | 24750 | 34833 | 917 |
| [AM](boundary/AM/README.md) | 4 × 4 | 6125 | 7750 | 28584 | 39583 | 1708 |
| [AM](boundary/AM/README.md) | 5 × 5 | 9250 | 9083 | 30958 | 41958 | 2500 |
| [AM](boundary/AM/README.md) | 8 × 8 | 12792 | 13208 | 30792 | 42000 | 4375 |
| [AM](boundary/AM/README.md) | 12 × 12 | 33250 | 23709 | 33042 | 49709 | 9208 |
| [AM](boundary/AM/README.md) | 16 × 16 | 31833 | 35875 | 34209 | 48584 | 15750 |
| [AM](boundary/AM/README.md) | 32 × 32 | 37250 | 115583 | 40208 | 55666 | 58291 |
| [AM](boundary/AM/README.md) | 63 × 63 | 55125 | 431583 | 55083 | 74083 | 219250 |
| [AM](boundary/AM/README.md) | 64 × 64 | 56959 | 437917 | 56875 | 76708 | 224083 |
| [AM](boundary/AM/README.md) | 65 × 65 | 57334 | 55208 | 57375 | 79125 | — |
| [AM](boundary/AM/README.md) | 96 × 96 | 71625 | 69084 | 68666 | 92916 | — |
| [AM](boundary/AM/README.md) | 128 × 128 | 80958 | 83292 | 81792 | 105500 | — |
| [AM](boundary/AM/README.md) | 1024 × 1024 | 491208 | 488000 | 477208 | 611916 | — |
| [AM](boundary/AM/README.md) | 1 × 64 | 28208 | 11500 | 28542 | 40083 | 4917 |
| [AM](boundary/AM/README.md) | 64 × 1 | 24417 | 8541 | 24708 | 38250 | 7333 |
| [AM](boundary/AM/README.md) | 3 × 80 | 45375 | 39375 | 44167 | 54125 | 16583 |
| [AM](boundary/AM/README.md) | 80 × 3 | 44209 | 35125 | 42250 | 73583 | 14916 |
| [AM](boundary/AM/README.md) | 8 × 128 | 56708 | 148958 | 52208 | 67916 | 68333 |
| [AM](boundary/AM/README.md) | 128 × 8 | 51667 | 91166 | 53792 | 81708 | 47458 |
| [AM](boundary/AM/README.md) | 16 × 256 | 78916 | 80709 | 80709 | 91666 | 229333 |
| [AM](boundary/AM/README.md) | 256 × 16 | 88375 | 89208 | 89083 | 141917 | 239875 |
| [AN](boundary/AN/README.md) | 1 × 1 | 1875 | 1875 | 16667 | 12750 | 667 |
| [AN](boundary/AN/README.md) | 2 × 2 | 6167 | 5291 | 24458 | 31917 | 1167 |
| [AN](boundary/AN/README.md) | 4 × 4 | 7500 | 8125 | 25084 | 35333 | 1958 |
| [AN](boundary/AN/README.md) | 5 × 5 | 9209 | 10500 | 28333 | 40750 | 2750 |
| [AN](boundary/AN/README.md) | 8 × 8 | 12542 | 13458 | 29167 | 42250 | 4791 |
| [AN](boundary/AN/README.md) | 12 × 12 | 29042 | 18000 | 27333 | 42125 | 7667 |
| [AN](boundary/AN/README.md) | 16 × 16 | 29500 | 27208 | 27375 | 42584 | 13083 |
| [AN](boundary/AN/README.md) | 32 × 32 | 37334 | 80041 | 36125 | 54791 | 45833 |
| [AN](boundary/AN/README.md) | 63 × 63 | 45959 | 337792 | 49208 | 69000 | 195667 |
| [AN](boundary/AN/README.md) | 64 × 64 | 49083 | 343209 | 48875 | 68917 | 202208 |
| [AN](boundary/AN/README.md) | 65 × 65 | 49791 | 46000 | 48583 | 72708 | — |
| [AN](boundary/AN/README.md) | 96 × 96 | 61375 | 56917 | 62208 | 88875 | — |
| [AN](boundary/AN/README.md) | 128 × 128 | 75500 | 72959 | 72917 | 107375 | — |
| [AN](boundary/AN/README.md) | 1024 × 1024 | 433000 | 431833 | 430709 | 628916 | — |
| [AN](boundary/AN/README.md) | 1 × 64 | 25834 | 8375 | 28458 | 40041 | 3000 |
| [AN](boundary/AN/README.md) | 64 × 1 | 23292 | 13042 | 24250 | 41333 | 6875 |
| [AN](boundary/AN/README.md) | 3 × 80 | 39500 | 30625 | 35416 | 49625 | 13750 |
| [AN](boundary/AN/README.md) | 80 × 3 | 37500 | 24208 | 40167 | 61166 | 12125 |
| [AN](boundary/AN/README.md) | 8 × 128 | 47125 | 71333 | 48542 | 62875 | 42000 |
| [AN](boundary/AN/README.md) | 128 × 8 | 53458 | 88334 | 51833 | 77792 | 50500 |
| [AN](boundary/AN/README.md) | 16 × 256 | 71375 | 71750 | 72417 | 97125 | 231542 |
| [AN](boundary/AN/README.md) | 256 × 16 | 73875 | 78208 | 73833 | 118667 | 243000 |
| [AS](boundary/AS/README.md) | 1 × 1 | 1834 | 1875 | 16333 | 10625 | 625 |
| [AS](boundary/AS/README.md) | 2 × 2 | 5042 | 5084 | 18375 | 27500 | 1083 |
| [AS](boundary/AS/README.md) | 4 × 4 | 6834 | 7292 | 18750 | 30000 | 2250 |
| [AS](boundary/AS/README.md) | 5 × 5 | 6417 | 6541 | 18875 | 29208 | 2500 |
| [AS](boundary/AS/README.md) | 8 × 8 | 9375 | 9667 | 24208 | 32875 | 5083 |
| [AS](boundary/AS/README.md) | 12 × 12 | 26375 | 17042 | 25375 | 37000 | 11125 |
| [AS](boundary/AS/README.md) | 16 × 16 | 26959 | 20542 | 24000 | 37083 | 14625 |
| [AS](boundary/AS/README.md) | 32 × 32 | 32083 | 49708 | 30500 | 45333 | 40917 |
| [AS](boundary/AS/README.md) | 63 × 63 | 47083 | 136459 | 52000 | 70292 | 120583 |
| [AS](boundary/AS/README.md) | 64 × 64 | 43625 | 130750 | 44792 | 62959 | 112583 |
| [AS](boundary/AS/README.md) | 65 × 65 | 45292 | 41541 | 42667 | 63084 | — |
| [AS](boundary/AS/README.md) | 96 × 96 | 56167 | 51667 | 54542 | 78125 | — |
| [AS](boundary/AS/README.md) | 128 × 128 | 68625 | 65167 | 68084 | 92542 | — |
| [AS](boundary/AS/README.md) | 1024 × 1024 | 441541 | 423375 | 427875 | 591500 | — |
| [AS](boundary/AS/README.md) | 1 × 64 | 23792 | 6542 | 22791 | 32417 | 2375 |
| [AS](boundary/AS/README.md) | 64 × 1 | 23250 | 7333 | 24250 | 38375 | 3958 |
| [AS](boundary/AS/README.md) | 3 × 80 | 24709 | 12333 | 22875 | 43500 | 6583 |
| [AS](boundary/AS/README.md) | 80 × 3 | 31292 | 14583 | 31875 | 52084 | 8292 |
| [AS](boundary/AS/README.md) | 8 × 128 | 48625 | 31375 | 48208 | 52458 | 23708 |
| [AS](boundary/AS/README.md) | 128 × 8 | 43541 | 38125 | 40583 | 68000 | 29917 |
| [AS](boundary/AS/README.md) | 16 × 256 | 74750 | 77250 | 73833 | 76459 | 80959 |
| [AS](boundary/AS/README.md) | 256 × 16 | 60625 | 63750 | 60208 | 101667 | 95500 |
| [AY](boundary/AY/README.md) | 1 × 1 | 875 | 917 | 9625 | 6917 | 459 |
| [AY](boundary/AY/README.md) | 2 × 2 | 4834 | 5417 | 19375 | 33334 | 916 |
| [AY](boundary/AY/README.md) | 4 × 4 | 6333 | 6875 | 23750 | 37333 | 1625 |
| [AY](boundary/AY/README.md) | 5 × 5 | 8333 | 8084 | 24875 | 39208 | 2250 |
| [AY](boundary/AY/README.md) | 8 × 8 | 12541 | 12834 | 27666 | 44458 | 4500 |
| [AY](boundary/AY/README.md) | 12 × 12 | 25833 | 18959 | 23458 | 41500 | 8375 |
| [AY](boundary/AY/README.md) | 16 × 16 | 27500 | 29583 | 25958 | 45916 | 14375 |
| [AY](boundary/AY/README.md) | 32 × 32 | 32042 | 103709 | 32458 | 53541 | 59500 |
| [AY](boundary/AY/README.md) | 63 × 63 | 46625 | 417375 | 44250 | 75250 | 245416 |
| [AY](boundary/AY/README.md) | 64 × 64 | 45167 | 411333 | 46084 | 74500 | 238375 |
| [AY](boundary/AY/README.md) | 65 × 65 | 44833 | 45334 | 43750 | 72208 | — |
| [AY](boundary/AY/README.md) | 96 × 96 | 61500 | 60625 | 58500 | 97041 | — |
| [AY](boundary/AY/README.md) | 128 × 128 | 68292 | 74333 | 69500 | 113500 | — |
| [AY](boundary/AY/README.md) | 1024 × 1024 | 385542 | 391375 | 391458 | 627250 | — |
| [AY](boundary/AY/README.md) | 1 × 64 | 24792 | 10083 | 23458 | 33875 | 4083 |
| [AY](boundary/AY/README.md) | 64 × 1 | 24042 | 8625 | 25208 | 39250 | 4334 |
| [AY](boundary/AY/README.md) | 3 × 80 | 38084 | 34584 | 35000 | 53042 | 16250 |
| [AY](boundary/AY/README.md) | 80 × 3 | 36166 | 32625 | 36417 | 65250 | 15208 |
| [AY](boundary/AY/README.md) | 8 × 128 | 45875 | 115542 | 49584 | 64833 | 63750 |
| [AY](boundary/AY/README.md) | 128 × 8 | 43500 | 90333 | 42584 | 79667 | 51792 |
| [AY](boundary/AY/README.md) | 16 × 256 | 68292 | 72583 | 71291 | 91375 | 230917 |
| [AY](boundary/AY/README.md) | 256 × 16 | 61042 | 64000 | 61375 | 127542 | 217834 |
| [BD](boundary/BD/README.md) | 1 × 1 | 750 | 917 | 11375 | 7666 | 375 |
| [BD](boundary/BD/README.md) | 2 × 2 | 5917 | 6750 | 25584 | 32500 | 1167 |
| [BD](boundary/BD/README.md) | 4 × 4 | 6458 | 8625 | 24292 | 31792 | 1792 |
| [BD](boundary/BD/README.md) | 5 × 5 | 8250 | 8292 | 23917 | 32125 | 2208 |
| [BD](boundary/BD/README.md) | 8 × 8 | 11875 | 12792 | 25708 | 34750 | 4416 |
| [BD](boundary/BD/README.md) | 12 × 12 | 23375 | 21291 | 26166 | 35750 | 8709 |
| [BD](boundary/BD/README.md) | 16 × 16 | 26125 | 36042 | 28208 | 37458 | 15667 |
| [BD](boundary/BD/README.md) | 32 × 32 | 33459 | 123125 | 33333 | 45333 | 61666 |
| [BD](boundary/BD/README.md) | 63 × 63 | 45625 | 474667 | 43083 | 59417 | 244708 |
| [BD](boundary/BD/README.md) | 64 × 64 | 54000 | 532709 | 50459 | 72375 | 272334 |
| [BD](boundary/BD/README.md) | 65 × 65 | 48375 | 44916 | 45833 | 60958 | — |
| [BD](boundary/BD/README.md) | 96 × 96 | 59334 | 57292 | 58958 | 74958 | — |
| [BD](boundary/BD/README.md) | 128 × 128 | 66250 | 68875 | 65250 | 84625 | — |
| [BD](boundary/BD/README.md) | 1024 × 1024 | 354541 | 358041 | 356292 | 426583 | — |
| [BD](boundary/BD/README.md) | 1 × 64 | 22875 | 6958 | 21292 | 31750 | 2375 |
| [BD](boundary/BD/README.md) | 64 × 1 | 22333 | 10250 | 22917 | 34375 | 7708 |
| [BD](boundary/BD/README.md) | 3 × 80 | 34000 | 34083 | 34458 | 44417 | 14542 |
| [BD](boundary/BD/README.md) | 80 × 3 | 36250 | 43625 | 37250 | 53000 | 18750 |
| [BD](boundary/BD/README.md) | 8 × 128 | 41000 | 99500 | 42042 | 52875 | 52292 |
| [BD](boundary/BD/README.md) | 128 × 8 | 51458 | 131209 | 47917 | 66083 | 67292 |
| [BD](boundary/BD/README.md) | 16 × 256 | 59958 | 61209 | 57958 | 73417 | 217875 |
| [BD](boundary/BD/README.md) | 256 × 16 | 76875 | 78625 | 77916 | 102375 | 265209 |
| [BH](boundary/BH/README.md) | 1 × 1 | 2042 | 2000 | 14917 | 11000 | 625 |
| [BH](boundary/BH/README.md) | 2 × 2 | 5083 | 6208 | 17458 | 30167 | 1166 |
| [BH](boundary/BH/README.md) | 4 × 4 | 8375 | 8458 | 23916 | 37208 | 2250 |
| [BH](boundary/BH/README.md) | 5 × 5 | 8375 | 9250 | 24541 | 37417 | 3083 |
| [BH](boundary/BH/README.md) | 8 × 8 | 14833 | 15375 | 25042 | 39792 | 6542 |
| [BH](boundary/BH/README.md) | 12 × 12 | 24542 | 25125 | 24875 | 40125 | 12083 |
| [BH](boundary/BH/README.md) | 16 × 16 | 28583 | 39167 | 26208 | 45000 | 20583 |
| [BH](boundary/BH/README.md) | 32 × 32 | 31125 | 112583 | 33083 | 53250 | 70875 |
| [BH](boundary/BH/README.md) | 63 × 63 | 44500 | 379750 | 46958 | 74083 | 247542 |
| [BH](boundary/BH/README.md) | 64 × 64 | 45625 | 402916 | 41625 | 72792 | 260584 |
| [BH](boundary/BH/README.md) | 65 × 65 | 46083 | 39709 | 45458 | 74792 | — |
| [BH](boundary/BH/README.md) | 96 × 96 | 59750 | 51042 | 59125 | 96541 | — |
| [BH](boundary/BH/README.md) | 128 × 128 | 71792 | 61959 | 69917 | 114417 | — |
| [BH](boundary/BH/README.md) | 1024 × 1024 | 403125 | 405625 | 406000 | 643958 | — |
| [BH](boundary/BH/README.md) | 1 × 64 | 23708 | 8834 | 21125 | 38125 | 7917 |
| [BH](boundary/BH/README.md) | 64 × 1 | 24791 | 11042 | 24542 | 45209 | 6209 |
| [BH](boundary/BH/README.md) | 3 × 80 | 40291 | 40625 | 36333 | 53917 | 20875 |
| [BH](boundary/BH/README.md) | 80 × 3 | 37083 | 38958 | 38250 | 65084 | 22000 |
| [BH](boundary/BH/README.md) | 8 × 128 | 48458 | 135625 | 46125 | 65666 | 80875 |
| [BH](boundary/BH/README.md) | 128 × 8 | 48500 | 102375 | 46625 | 85708 | 65833 |
| [BH](boundary/BH/README.md) | 16 × 256 | 71209 | 73666 | 70667 | 94958 | 280125 |
| [BH](boundary/BH/README.md) | 256 × 16 | 65833 | 68459 | 66792 | 136625 | 295041 |
| [BJ](boundary/BJ/README.md) | 1 × 1 × 1 | 1875 | 2041 | 25208 | 13792 | 708 |
| [BJ](boundary/BJ/README.md) | 2 × 2 × 2 | 5875 | 5958 | 30500 | 41667 | 1250 |
| [BJ](boundary/BJ/README.md) | 4 × 4 × 4 | 9209 | 9291 | 33250 | 46000 | 3875 |
| [BJ](boundary/BJ/README.md) | 5 × 5 × 5 | 11584 | 13083 | 33834 | 46500 | 4250 |
| [BJ](boundary/BJ/README.md) | 8 × 8 × 8 | 65292 | 29292 | 45750 | 63542 | 12417 |
| [BJ](boundary/BJ/README.md) | 12 × 12 × 12 | 37250 | 46417 | 33583 | 50625 | 24792 |
| [BJ](boundary/BJ/README.md) | 16 × 16 × 16 | 47375 | 103083 | 51416 | 58750 | 55459 |
| [BJ](boundary/BJ/README.md) | 32 × 32 × 32 | 53167 | 51292 | 54291 | 65125 | — |
| [BJ](boundary/BJ/README.md) | 63 × 63 × 63 | 72208 | 67042 | 72250 | 79459 | — |
| [BJ](boundary/BJ/README.md) | 64 × 64 × 64 | 75250 | 70000 | 71500 | 81875 | — |
| [BJ](boundary/BJ/README.md) | 65 × 65 × 65 | 74916 | 72916 | 76500 | 84459 | — |
| [BJ](boundary/BJ/README.md) | 96 × 96 × 96 | 111000 | 107000 | 127500 | 119667 | — |
| [BJ](boundary/BJ/README.md) | 128 × 128 × 128 | 134375 | 133042 | 126625 | 153375 | — |
| [BJ](boundary/BJ/README.md) | 1024 × 1024 × 1024 | 695459 | 682333 | 681292 | 631542 | — |
| [BO](boundary/BO/README.md) | 1 × 1 × 1 × 1 | 2292 | 2250 | 26292 | 20792 | 1000 |
| [BO](boundary/BO/README.md) | 2 × 2 × 2 × 2 | 11500 | 12000 | 36500 | 49875 | 2667 |
| [BO](boundary/BO/README.md) | 4 × 4 × 4 × 4 | 14750 | 16042 | 42167 | 59250 | 16375 |
| [BO](boundary/BO/README.md) | 5 × 5 × 5 × 5 | 36625 | 18084 | 35541 | 48417 | 29500 |
| [BO](boundary/BO/README.md) | 8 × 8 × 8 × 8 | 40333 | 164792 | 40917 | 52750 | 95667 |
| [BO](boundary/BO/README.md) | 12 × 12 × 12 × 12 | 43584 | 38208 | 43542 | 56334 | — |
| [BO](boundary/BO/README.md) | 16 × 16 × 16 × 16 | 42458 | 42458 | 44334 | 60750 | — |
| [BO](boundary/BO/README.md) | 32 × 32 × 32 × 32 | 56541 | 54750 | 56542 | 73958 | — |
| [BO](boundary/BO/README.md) | 63 × 63 × 63 × 63 | 74584 | 83292 | 77917 | 101542 | — |
| [BO](boundary/BO/README.md) | 64 × 64 × 64 × 64 | 81000 | 85167 | 80459 | 105667 | — |
| [BO](boundary/BO/README.md) | 65 × 65 × 65 × 65 | 78584 | 86208 | 79458 | 106583 | — |
| [BO](boundary/BO/README.md) | 96 × 96 × 96 × 96 | 107334 | 116083 | 108792 | 140333 | — |
| [BO](boundary/BO/README.md) | 128 × 128 × 128 × 128 | 121834 | 143417 | 119916 | 162584 | — |
| [BO](boundary/BO/README.md) | 1024 × 1024 × 1024 × 1024 | 787458 | 796750 | 786709 | 1067542 | — |
| [BP](boundary/BP/README.md) | 1 × 1 × 1 × 1 × 1 | 2542 | 2959 | 29375 | 24125 | 1042 |
| [BP](boundary/BP/README.md) | 2 × 2 × 2 × 2 × 2 | 11083 | 13458 | 33708 | 48666 | 3459 |
| [BP](boundary/BP/README.md) | 4 × 4 × 4 × 4 × 4 | 42958 | 29000 | 40583 | 58250 | 12667 |
| [BP](boundary/BP/README.md) | 5 × 5 × 5 × 5 × 5 | 44375 | 39750 | 40042 | 59792 | 20875 |
| [BP](boundary/BP/README.md) | 8 × 8 × 8 × 8 × 8 | 48291 | 41125 | 47583 | 64375 | — |
| [BP](boundary/BP/README.md) | 12 × 12 × 12 × 12 × 12 | 51708 | 44666 | 46084 | 67667 | — |
| [BP](boundary/BP/README.md) | 16 × 16 × 16 × 16 × 16 | 57542 | 48583 | 53792 | 72417 | — |
| [BP](boundary/BP/README.md) | 32 × 32 × 32 × 32 × 32 | 73667 | 67625 | 72500 | 93375 | — |
| [BP](boundary/BP/README.md) | 63 × 63 × 63 × 63 × 63 | 104875 | 97500 | 103458 | 130167 | — |
| [BP](boundary/BP/README.md) | 64 × 64 × 64 × 64 × 64 | 102458 | 95500 | 101708 | 127667 | — |
| [BP](boundary/BP/README.md) | 65 × 65 × 65 × 65 × 65 | 101958 | 94625 | 101875 | 132834 | — |
| [BP](boundary/BP/README.md) | 96 × 96 × 96 × 96 × 96 | 139167 | 134000 | 142375 | 174250 | — |
| [BP](boundary/BP/README.md) | 128 × 128 × 128 × 128 × 128 | 177416 | 172958 | 173833 | 221291 | — |
| [BP](boundary/BP/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 1145625 | 1130375 | 1133083 | 1445000 | — |
| [BQ](boundary/BQ/README.md) | 1 × 1 × 1 | 2458 | 2500 | 25167 | 18125 | 875 |
| [BQ](boundary/BQ/README.md) | 2 × 2 × 2 | 10791 | 10250 | 29041 | 47875 | 2375 |
| [BQ](boundary/BQ/README.md) | 4 × 4 × 4 | 14500 | 15500 | 34125 | 49292 | 6625 |
| [BQ](boundary/BQ/README.md) | 5 × 5 × 5 | 15375 | 18375 | 35541 | 50291 | 10458 |
| [BQ](boundary/BQ/README.md) | 8 × 8 × 8 | 36208 | 62708 | 38708 | 54625 | 28625 |
| [BQ](boundary/BQ/README.md) | 12 × 12 × 12 | 43166 | 126583 | 41750 | 59500 | 62708 |
| [BQ](boundary/BQ/README.md) | 16 × 16 × 16 | 46167 | 202375 | 43167 | 65834 | 105333 |
| [BQ](boundary/BQ/README.md) | 32 × 32 × 32 | 55792 | 50667 | 55333 | 77708 | — |
| [BQ](boundary/BQ/README.md) | 63 × 63 × 63 | 79791 | 75459 | 78416 | 108416 | — |
| [BQ](boundary/BQ/README.md) | 64 × 64 × 64 | 81833 | 75500 | 79625 | 106167 | — |
| [BQ](boundary/BQ/README.md) | 65 × 65 × 65 | 80917 | 75750 | 75375 | 108875 | — |
| [BQ](boundary/BQ/README.md) | 96 × 96 × 96 | 106458 | 104500 | 103542 | 142875 | — |
| [BQ](boundary/BQ/README.md) | 128 × 128 × 128 | 122166 | 124042 | 120958 | 161542 | — |
| [BQ](boundary/BQ/README.md) | 1024 × 1024 × 1024 | 759541 | 746333 | 739584 | 942834 | — |
| [BT](boundary/BT/README.md) | 1 × 1 × 1 × 1 | 2583 | 3000 | 36375 | 22916 | 1041 |
| [BT](boundary/BT/README.md) | 2 × 2 × 2 × 2 | 15333 | 13709 | 40708 | 55291 | 3709 |
| [BT](boundary/BT/README.md) | 4 × 4 × 4 × 4 | 28584 | 30209 | 47292 | 57458 | 23125 |
| [BT](boundary/BT/README.md) | 5 × 5 × 5 × 5 | 50958 | 52292 | 52792 | 65291 | 32250 |
| [BT](boundary/BT/README.md) | 8 × 8 × 8 × 8 | 56209 | 172625 | 55500 | 70208 | 80041 |
| [BT](boundary/BT/README.md) | 12 × 12 × 12 × 12 | 51667 | 56708 | 53292 | 70916 | — |
| [BT](boundary/BT/README.md) | 16 × 16 × 16 × 16 | 64041 | 63417 | 63959 | 78292 | — |
| [BT](boundary/BT/README.md) | 32 × 32 × 32 × 32 | 77541 | 80750 | 78250 | 89583 | — |
| [BT](boundary/BT/README.md) | 63 × 63 × 63 × 63 | 111083 | 126084 | 109708 | 122000 | — |
| [BT](boundary/BT/README.md) | 64 × 64 × 64 × 64 | 113417 | 125125 | 108584 | 119000 | — |
| [BT](boundary/BT/README.md) | 65 × 65 × 65 × 65 | 114042 | 132042 | 112584 | 123750 | — |
| [BT](boundary/BT/README.md) | 96 × 96 × 96 × 96 | 146208 | 165875 | 141208 | 151625 | — |
| [BT](boundary/BT/README.md) | 128 × 128 × 128 × 128 | 181584 | 221500 | 180875 | 184250 | — |
| [BT](boundary/BT/README.md) | 1024 × 1024 × 1024 × 1024 | 1085083 | 1087000 | 1082166 | 1031042 | — |
| [BU](boundary/BU/README.md) | 1 × 1 × 1 × 1 × 1 | 1250 | 1458 | 20166 | 7750 | 708 |
| [BU](boundary/BU/README.md) | 2 × 2 × 2 × 2 × 2 | 11250 | 10625 | 48416 | 59208 | 1791 |
| [BU](boundary/BU/README.md) | 4 × 4 × 4 × 4 × 4 | 51625 | 32875 | 47458 | 67458 | 12375 |
| [BU](boundary/BU/README.md) | 5 × 5 × 5 × 5 × 5 | 53125 | 67708 | 57459 | 75542 | 30000 |
| [BU](boundary/BU/README.md) | 8 × 8 × 8 × 8 × 8 | 55792 | 48250 | 55041 | 74166 | — |
| [BU](boundary/BU/README.md) | 12 × 12 × 12 × 12 × 12 | 64125 | 56833 | 62250 | 84833 | — |
| [BU](boundary/BU/README.md) | 16 × 16 × 16 × 16 × 16 | 69417 | 60166 | 67375 | 84542 | — |
| [BU](boundary/BU/README.md) | 32 × 32 × 32 × 32 × 32 | 87875 | 80000 | 87875 | 106041 | — |
| [BU](boundary/BU/README.md) | 63 × 63 × 63 × 63 × 63 | 125041 | 119875 | 124250 | 141250 | — |
| [BU](boundary/BU/README.md) | 64 × 64 × 64 × 64 × 64 | 123667 | 116542 | 124167 | 141000 | — |
| [BU](boundary/BU/README.md) | 65 × 65 × 65 × 65 × 65 | 130250 | 119750 | 123958 | 146917 | — |
| [BU](boundary/BU/README.md) | 96 × 96 × 96 × 96 × 96 | 166833 | 160583 | 167333 | 182000 | — |
| [BU](boundary/BU/README.md) | 128 × 128 × 128 × 128 × 128 | 200000 | 196583 | 204500 | 221375 | — |
| [BU](boundary/BU/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 1227833 | 1234500 | 1229792 | 1296125 | — |
| [BW](boundary/BW/README.md) | 1 × 1 × 1 | 1750 | 2083 | 22708 | 15167 | 708 |
| [BW](boundary/BW/README.md) | 2 × 2 × 2 | 6417 | 7542 | 28834 | 39625 | 1500 |
| [BW](boundary/BW/README.md) | 4 × 4 × 4 | 8333 | 9291 | 29750 | 41000 | 5917 |
| [BW](boundary/BW/README.md) | 5 × 5 × 5 | 10750 | 11000 | 29792 | 41958 | 10917 |
| [BW](boundary/BW/README.md) | 8 × 8 × 8 | 34250 | 40500 | 32125 | 46792 | 17083 |
| [BW](boundary/BW/README.md) | 12 × 12 × 12 | 36208 | 104959 | 35125 | 48458 | 53250 |
| [BW](boundary/BW/README.md) | 16 × 16 × 16 | 38750 | 229459 | 32125 | 52042 | 115167 |
| [BW](boundary/BW/README.md) | 32 × 32 × 32 | 44083 | 40500 | 42834 | 60417 | — |
| [BW](boundary/BW/README.md) | 63 × 63 × 63 | 54708 | 58834 | 58542 | 79500 | — |
| [BW](boundary/BW/README.md) | 64 × 64 × 64 | 60500 | 58458 | 61458 | 81125 | — |
| [BW](boundary/BW/README.md) | 65 × 65 × 65 | 58417 | 57625 | 58875 | 78917 | — |
| [BW](boundary/BW/README.md) | 96 × 96 × 96 | 76084 | 74875 | 72292 | 100250 | — |
| [BW](boundary/BW/README.md) | 128 × 128 × 128 | 87708 | 90458 | 89334 | 119458 | — |
| [BW](boundary/BW/README.md) | 1024 × 1024 × 1024 | 491209 | 491291 | 488958 | 646583 | — |
| [BY](boundary/BY/README.md) | 1 × 1 × 1 × 1 | 2500 | 2292 | 28625 | 20708 | 958 |
| [BY](boundary/BY/README.md) | 2 × 2 × 2 × 2 | 7625 | 9083 | 40666 | 53833 | 1625 |
| [BY](boundary/BY/README.md) | 4 × 4 × 4 × 4 | 16709 | 16583 | 43000 | 60625 | 5875 |
| [BY](boundary/BY/README.md) | 5 × 5 × 5 × 5 | 46583 | 30667 | 40708 | 66083 | 12792 |
| [BY](boundary/BY/README.md) | 8 × 8 × 8 × 8 | 47209 | 104416 | 45542 | 64833 | 58292 |
| [BY](boundary/BY/README.md) | 12 × 12 × 12 × 12 | 50791 | 43250 | 49458 | 75917 | — |
| [BY](boundary/BY/README.md) | 16 × 16 × 16 × 16 | 54042 | 46000 | 52958 | 74208 | — |
| [BY](boundary/BY/README.md) | 32 × 32 × 32 × 32 | 67750 | 62417 | 62584 | 92625 | — |
| [BY](boundary/BY/README.md) | 63 × 63 × 63 × 63 | 93750 | 92292 | 94042 | 122542 | — |
| [BY](boundary/BY/README.md) | 64 × 64 × 64 × 64 | 99834 | 96834 | 99042 | 133541 | — |
| [BY](boundary/BY/README.md) | 65 × 65 × 65 × 65 | 104375 | 101667 | 105417 | 138167 | — |
| [BY](boundary/BY/README.md) | 96 × 96 × 96 × 96 | 126208 | 131292 | 125083 | 164833 | — |
| [BY](boundary/BY/README.md) | 128 × 128 × 128 × 128 | 154750 | 166750 | 156584 | 208333 | — |
| [BY](boundary/BY/README.md) | 1024 × 1024 × 1024 × 1024 | 958250 | 958166 | 972750 | 1199958 | — |
| [CI](boundary/CI/README.md) | 1 × 1 × 1 × 1 × 1 | 2750 | 3083 | 36084 | 23917 | 1083 |
| [CI](boundary/CI/README.md) | 2 × 2 × 2 × 2 × 2 | 7791 | 7750 | 38333 | 57542 | 6125 |
| [CI](boundary/CI/README.md) | 4 × 4 × 4 × 4 × 4 | 56792 | 36875 | 57458 | 82292 | 17750 |
| [CI](boundary/CI/README.md) | 5 × 5 × 5 × 5 × 5 | 56250 | 60625 | 52834 | 77500 | 34583 |
| [CI](boundary/CI/README.md) | 8 × 8 × 8 × 8 × 8 | 57125 | 47584 | 55583 | 79417 | — |
| [CI](boundary/CI/README.md) | 12 × 12 × 12 × 12 × 12 | 67500 | 54375 | 66791 | 92292 | — |
| [CI](boundary/CI/README.md) | 16 × 16 × 16 × 16 × 16 | 73250 | 59584 | 71125 | 102041 | — |
| [CI](boundary/CI/README.md) | 32 × 32 × 32 × 32 × 32 | 92167 | 75875 | 93250 | 125750 | — |
| [CI](boundary/CI/README.md) | 63 × 63 × 63 × 63 × 63 | 130250 | 113917 | 131500 | 168833 | — |
| [CI](boundary/CI/README.md) | 64 × 64 × 64 × 64 × 64 | 134792 | 116667 | 137000 | 177209 | — |
| [CI](boundary/CI/README.md) | 65 × 65 × 65 × 65 × 65 | 131375 | 116000 | 134709 | 172584 | — |
| [CI](boundary/CI/README.md) | 96 × 96 × 96 × 96 × 96 | 181916 | 156917 | 182417 | 233000 | — |
| [CI](boundary/CI/README.md) | 128 × 128 × 128 × 128 × 128 | 215042 | 194875 | 217917 | 276750 | — |
| [CI](boundary/CI/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 1408625 | 1453167 | 1415125 | 1876625 | — |
| [CJ](boundary/CJ/README.md) | 1 × 1 × 1 | 1000 | 1125 | 11334 | 7042 | 500 |
| [CJ](boundary/CJ/README.md) | 2 × 2 × 2 | 5958 | 7125 | 18334 | 30125 | 1500 |
| [CJ](boundary/CJ/README.md) | 4 × 4 × 4 | 12959 | 11333 | 19375 | 32750 | 5209 |
| [CJ](boundary/CJ/README.md) | 5 × 5 × 5 | 15584 | 16042 | 20250 | 33583 | 8625 |
| [CJ](boundary/CJ/README.md) | 8 × 8 × 8 | 19500 | 30333 | 19125 | 34792 | 27875 |
| [CJ](boundary/CJ/README.md) | 12 × 12 × 12 | 22375 | 71417 | 22000 | 40792 | 39000 |
| [CJ](boundary/CJ/README.md) | 16 × 16 × 16 | 24000 | 222584 | 23750 | 44209 | 115667 |
| [CJ](boundary/CJ/README.md) | 32 × 32 × 32 | 28250 | 30875 | 24292 | 51584 | — |
| [CJ](boundary/CJ/README.md) | 63 × 63 × 63 | 38333 | 45834 | 38708 | 72417 | — |
| [CJ](boundary/CJ/README.md) | 64 × 64 × 64 | 38416 | 45125 | 37666 | 71708 | — |
| [CJ](boundary/CJ/README.md) | 65 × 65 × 65 | 39000 | 47292 | 38792 | 75709 | — |
| [CJ](boundary/CJ/README.md) | 96 × 96 × 96 | 49292 | 59167 | 45167 | 97625 | — |
| [CJ](boundary/CJ/README.md) | 128 × 128 × 128 | 56708 | 74792 | 57333 | 113583 | — |
| [CJ](boundary/CJ/README.md) | 1024 × 1024 × 1024 | 329500 | 333458 | 327167 | 625125 | — |
| [CO](boundary/CO/README.md) | 1 × 1 × 1 × 1 | 2291 | 2333 | 21792 | 19750 | 833 |
| [CO](boundary/CO/README.md) | 2 × 2 × 2 × 2 | 12208 | 12583 | 34167 | 46458 | 2917 |
| [CO](boundary/CO/README.md) | 4 × 4 × 4 × 4 | 28875 | 29250 | 31417 | 48625 | 20292 |
| [CO](boundary/CO/README.md) | 5 × 5 × 5 × 5 | 29166 | 47125 | 29792 | 47333 | 40916 |
| [CO](boundary/CO/README.md) | 8 × 8 × 8 × 8 | 36917 | 158250 | 31667 | 58708 | 73000 |
| [CO](boundary/CO/README.md) | 12 × 12 × 12 × 12 | 40000 | 34500 | 39625 | 65041 | — |
| [CO](boundary/CO/README.md) | 16 × 16 × 16 × 16 | 40542 | 36458 | 42792 | 66542 | — |
| [CO](boundary/CO/README.md) | 32 × 32 × 32 × 32 | 54334 | 47625 | 52083 | 81625 | — |
| [CO](boundary/CO/README.md) | 63 × 63 × 63 × 63 | 82542 | 72750 | 81750 | 122458 | — |
| [CO](boundary/CO/README.md) | 64 × 64 × 64 × 64 | 86334 | 72625 | 83667 | 121292 | — |
| [CO](boundary/CO/README.md) | 65 × 65 × 65 × 65 | 76500 | 71375 | 81125 | 121125 | — |
| [CO](boundary/CO/README.md) | 96 × 96 × 96 × 96 | 107791 | 95750 | 107875 | 156875 | — |
| [CO](boundary/CO/README.md) | 128 × 128 × 128 × 128 | 154542 | 149167 | 147250 | 242458 | — |
| [CO](boundary/CO/README.md) | 1024 × 1024 × 1024 × 1024 | 906250 | 918167 | 924083 | 1321583 | — |
| [CR](boundary/CR/README.md) | 1 × 1 × 1 × 1 × 1 | 2917 | 3458 | 31583 | 27375 | 1250 |
| [CR](boundary/CR/README.md) | 2 × 2 × 2 × 2 × 2 | 13167 | 14084 | 37459 | 49500 | 2916 |
| [CR](boundary/CR/README.md) | 4 × 4 × 4 × 4 × 4 | 41458 | 28917 | 41625 | 78667 | 26750 |
| [CR](boundary/CR/README.md) | 5 × 5 × 5 × 5 × 5 | 39667 | 53542 | 41000 | 66458 | 38417 |
| [CR](boundary/CR/README.md) | 8 × 8 × 8 × 8 × 8 | 44000 | 37375 | 38000 | 70875 | — |
| [CR](boundary/CR/README.md) | 12 × 12 × 12 × 12 × 12 | 47792 | 42792 | 47208 | 80542 | — |
| [CR](boundary/CR/README.md) | 16 × 16 × 16 × 16 × 16 | 47958 | 43541 | 50250 | 82167 | — |
| [CR](boundary/CR/README.md) | 32 × 32 × 32 × 32 × 32 | 60542 | 56417 | 59250 | 98875 | — |
| [CR](boundary/CR/README.md) | 63 × 63 × 63 × 63 × 63 | 78917 | 81541 | 79292 | 134750 | — |
| [CR](boundary/CR/README.md) | 64 × 64 × 64 × 64 × 64 | 82750 | 87292 | 81334 | 144500 | — |
| [CR](boundary/CR/README.md) | 65 × 65 × 65 × 65 × 65 | 82583 | 89208 | 83708 | 145584 | — |
| [CR](boundary/CR/README.md) | 96 × 96 × 96 × 96 × 96 | 106208 | 129042 | 106292 | 194208 | — |
| [CR](boundary/CR/README.md) | 128 × 128 × 128 × 128 × 128 | 123625 | 143875 | 123917 | 229291 | — |
| [CR](boundary/CR/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 744625 | 760959 | 744375 | 1507708 | — |

## Pass 2 medians in nanoseconds

| Formula | Shape | C | A | F | B | D |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [D](boundary/D/README.md) | 1 × 1 | 1542 | 2167 | 19000 | 12250 | 583 |
| [D](boundary/D/README.md) | 2 × 2 | 4666 | 6250 | 21625 | 34667 | 1000 |
| [D](boundary/D/README.md) | 4 × 4 | 7209 | 8958 | 24166 | 36584 | 2042 |
| [D](boundary/D/README.md) | 5 × 5 | 11333 | 11584 | 24375 | 37250 | 2666 |
| [D](boundary/D/README.md) | 8 × 8 | 12958 | 11708 | 27834 | 40417 | 3625 |
| [D](boundary/D/README.md) | 12 × 12 | 29958 | 21208 | 25500 | 43416 | 7000 |
| [D](boundary/D/README.md) | 16 × 16 | 32250 | 27875 | 31500 | 49250 | 9667 |
| [D](boundary/D/README.md) | 32 × 32 | 42500 | 62041 | 38208 | 59667 | 26667 |
| [D](boundary/D/README.md) | 63 × 63 | 64125 | 161000 | 59958 | 86667 | 86708 |
| [D](boundary/D/README.md) | 64 × 64 | 57000 | 152750 | 56167 | 75166 | 83625 |
| [D](boundary/D/README.md) | 65 × 65 | 59750 | 66500 | 57000 | 81125 | — |
| [D](boundary/D/README.md) | 96 × 96 | 73250 | 82667 | 72208 | 96375 | — |
| [D](boundary/D/README.md) | 128 × 128 | 82709 | 99625 | 86542 | 111042 | — |
| [D](boundary/D/README.md) | 1024 × 1024 | 481917 | 483417 | 480292 | 572083 | — |
| [D](boundary/D/README.md) | 1 × 64 | 35500 | 7625 | 32292 | 40750 | 1875 |
| [D](boundary/D/README.md) | 64 × 1 | 27667 | 11667 | 28625 | 43042 | 4375 |
| [D](boundary/D/README.md) | 3 × 80 | 41542 | 15083 | 40250 | 53708 | 5333 |
| [D](boundary/D/README.md) | 80 × 3 | 31375 | 23291 | 32500 | 61875 | 8500 |
| [D](boundary/D/README.md) | 8 × 128 | 57458 | 38292 | 54750 | 69541 | 18291 |
| [D](boundary/D/README.md) | 128 × 8 | 52958 | 53584 | 52542 | 77292 | 23334 |
| [D](boundary/D/README.md) | 16 × 256 | 106791 | 100666 | 100708 | 117875 | 66834 |
| [D](boundary/D/README.md) | 256 × 16 | 76209 | 78375 | 80083 | 114375 | 71042 |
| [G](boundary/G/README.md) | 1 × 1 | 834 | 1125 | 11000 | 8084 | 375 |
| [G](boundary/G/README.md) | 2 × 2 | 5500 | 6041 | 24333 | 35792 | 917 |
| [G](boundary/G/README.md) | 4 × 4 | 7417 | 7584 | 24792 | 37125 | 1750 |
| [G](boundary/G/README.md) | 5 × 5 | 9917 | 10292 | 27125 | 40459 | 2583 |
| [G](boundary/G/README.md) | 8 × 8 | 20667 | 18916 | 35542 | 74958 | 6125 |
| [G](boundary/G/README.md) | 12 × 12 | 28459 | 27875 | 30083 | 49250 | 10583 |
| [G](boundary/G/README.md) | 16 × 16 | 27792 | 42750 | 29500 | 48042 | 16750 |
| [G](boundary/G/README.md) | 32 × 32 | 36458 | 141125 | 35250 | 56958 | 67667 |
| [G](boundary/G/README.md) | 63 × 63 | 50083 | 559125 | 49958 | 77166 | 264750 |
| [G](boundary/G/README.md) | 64 × 64 | 46542 | 560625 | 49542 | 75208 | 273750 |
| [G](boundary/G/README.md) | 65 × 65 | 50125 | 49791 | 50542 | 77292 | — |
| [G](boundary/G/README.md) | 96 × 96 | 67125 | 67875 | 64709 | 102333 | — |
| [G](boundary/G/README.md) | 128 × 128 | 80958 | 86125 | 77958 | 122166 | — |
| [G](boundary/G/README.md) | 1024 × 1024 | 375834 | 375584 | 382625 | 574750 | — |
| [G](boundary/G/README.md) | 1 × 64 | 28333 | 9166 | 40917 | 38833 | 3958 |
| [G](boundary/G/README.md) | 64 × 1 | 29916 | 13667 | 26917 | 48958 | 5459 |
| [G](boundary/G/README.md) | 3 × 80 | 37917 | 39292 | 38459 | 49958 | 14750 |
| [G](boundary/G/README.md) | 80 × 3 | 42792 | 43250 | 38417 | 69917 | 17917 |
| [G](boundary/G/README.md) | 8 × 128 | 47125 | 128667 | 48416 | 65167 | 58375 |
| [G](boundary/G/README.md) | 128 × 8 | 47542 | 147125 | 48500 | 88000 | 64500 |
| [G](boundary/G/README.md) | 16 × 256 | 71209 | 71792 | 65625 | 88584 | 263417 |
| [G](boundary/G/README.md) | 256 × 16 | 82292 | 83250 | 81375 | 138584 | 268375 |
| [R](boundary/R/README.md) | 1 × 1 | 1542 | 1916 | 15500 | 11583 | 541 |
| [R](boundary/R/README.md) | 2 × 2 | 5125 | 6458 | 23208 | 32792 | 1041 |
| [R](boundary/R/README.md) | 4 × 4 | 8500 | 8125 | 26625 | 37500 | 1958 |
| [R](boundary/R/README.md) | 5 × 5 | 8625 | 8375 | 25334 | 36541 | 2292 |
| [R](boundary/R/README.md) | 8 × 8 | 14167 | 14209 | 26584 | 39167 | 4542 |
| [R](boundary/R/README.md) | 12 × 12 | 24625 | 26167 | 23666 | 41000 | 9208 |
| [R](boundary/R/README.md) | 16 × 16 | 29250 | 40042 | 28291 | 43750 | 15125 |
| [R](boundary/R/README.md) | 32 × 32 | 33458 | 130208 | 31333 | 51125 | 57625 |
| [R](boundary/R/README.md) | 63 × 63 | 48459 | 421375 | 46959 | 68625 | 192958 |
| [R](boundary/R/README.md) | 64 × 64 | 45083 | 408167 | 45791 | 65709 | 196375 |
| [R](boundary/R/README.md) | 65 × 65 | 49000 | 47167 | 49125 | 70458 | — |
| [R](boundary/R/README.md) | 96 × 96 | 62042 | 58500 | 58917 | 85625 | — |
| [R](boundary/R/README.md) | 128 × 128 | 72750 | 76084 | 77125 | 106084 | — |
| [R](boundary/R/README.md) | 1024 × 1024 | 378292 | 375917 | 378416 | 526917 | — |
| [R](boundary/R/README.md) | 1 × 64 | 27667 | 8125 | 24958 | 37458 | 5125 |
| [R](boundary/R/README.md) | 64 × 1 | 24292 | 13250 | 25125 | 41750 | 5208 |
| [R](boundary/R/README.md) | 3 × 80 | 34584 | 42000 | 35708 | 50792 | 16250 |
| [R](boundary/R/README.md) | 80 × 3 | 39709 | 46875 | 38875 | 62208 | 18750 |
| [R](boundary/R/README.md) | 8 × 128 | 41917 | 130542 | 44958 | 58250 | 57417 |
| [R](boundary/R/README.md) | 128 × 8 | 50625 | 104083 | 53167 | 80417 | 46375 |
| [R](boundary/R/README.md) | 16 × 256 | 65917 | 66417 | 68375 | 84667 | 224500 |
| [R](boundary/R/README.md) | 256 × 16 | 83833 | 88041 | 84666 | 130750 | 192666 |
| [V](boundary/V/README.md) | 1 × 1 | 1667 | 1750 | 12083 | 11625 | 500 |
| [V](boundary/V/README.md) | 2 × 2 | 4209 | 4708 | 19334 | 30125 | 667 |
| [V](boundary/V/README.md) | 4 × 4 | 5917 | 6500 | 20750 | 31458 | 1459 |
| [V](boundary/V/README.md) | 5 × 5 | 8500 | 8042 | 21541 | 32333 | 1958 |
| [V](boundary/V/README.md) | 8 × 8 | 11750 | 11792 | 21417 | 33833 | 3542 |
| [V](boundary/V/README.md) | 12 × 12 | 21875 | 20083 | 19666 | 36250 | 6375 |
| [V](boundary/V/README.md) | 16 × 16 | 20125 | 33208 | 22334 | 37292 | 11750 |
| [V](boundary/V/README.md) | 32 × 32 | 25750 | 111625 | 26125 | 44708 | 45167 |
| [V](boundary/V/README.md) | 63 × 63 | 36500 | 446666 | 33583 | 63708 | 180958 |
| [V](boundary/V/README.md) | 64 × 64 | 35625 | 427334 | 32375 | 59917 | 178791 |
| [V](boundary/V/README.md) | 65 × 65 | 37667 | 37583 | 34375 | 64458 | — |
| [V](boundary/V/README.md) | 96 × 96 | 41417 | 47750 | 44000 | 80750 | — |
| [V](boundary/V/README.md) | 128 × 128 | 48375 | 56250 | 50209 | 91125 | — |
| [V](boundary/V/README.md) | 1024 × 1024 | 292000 | 287208 | 282875 | 508750 | — |
| [V](boundary/V/README.md) | 1 × 64 | 20250 | 11042 | 18750 | 30500 | 4166 |
| [V](boundary/V/README.md) | 64 × 1 | 20292 | 12958 | 21625 | 36791 | 4792 |
| [V](boundary/V/README.md) | 3 × 80 | 29000 | 32584 | 29833 | 44625 | 11375 |
| [V](boundary/V/README.md) | 80 × 3 | 26584 | 23125 | 28209 | 54250 | 8708 |
| [V](boundary/V/README.md) | 8 × 128 | 37542 | 110791 | 36625 | 53417 | 45083 |
| [V](boundary/V/README.md) | 128 × 8 | 35584 | 112083 | 36083 | 75667 | 43208 |
| [V](boundary/V/README.md) | 16 × 256 | 50083 | 53584 | 50875 | 73375 | 172750 |
| [V](boundary/V/README.md) | 256 × 16 | 49458 | 49125 | 46583 | 113208 | 172708 |
| [AA](boundary/AA/README.md) | 1 × 1 | 1792 | 2000 | 15292 | 11625 | 584 |
| [AA](boundary/AA/README.md) | 2 × 2 | 6250 | 7000 | 26958 | 41500 | 1000 |
| [AA](boundary/AA/README.md) | 4 × 4 | 7292 | 7042 | 22625 | 36500 | 1750 |
| [AA](boundary/AA/README.md) | 5 × 5 | 8458 | 9250 | 24000 | 37291 | 2292 |
| [AA](boundary/AA/README.md) | 8 × 8 | 13791 | 14750 | 23584 | 38250 | 4625 |
| [AA](boundary/AA/README.md) | 12 × 12 | 24083 | 18125 | 22250 | 40833 | 6375 |
| [AA](boundary/AA/README.md) | 16 × 16 | 23541 | 28416 | 21416 | 41125 | 10791 |
| [AA](boundary/AA/README.md) | 32 × 32 | 29209 | 56708 | 29375 | 50542 | 24791 |
| [AA](boundary/AA/README.md) | 63 × 63 | 40084 | 133000 | 37875 | 65292 | 71958 |
| [AA](boundary/AA/README.md) | 64 × 64 | 38708 | 142792 | 39958 | 68416 | 76500 |
| [AA](boundary/AA/README.md) | 65 × 65 | 41084 | 38667 | 40291 | 69458 | — |
| [AA](boundary/AA/README.md) | 96 × 96 | 51792 | 49916 | 52417 | 86708 | — |
| [AA](boundary/AA/README.md) | 128 × 128 | 63375 | 58834 | 61625 | 102917 | — |
| [AA](boundary/AA/README.md) | 1024 × 1024 | 350209 | 345833 | 348833 | 545583 | — |
| [AA](boundary/AA/README.md) | 1 × 64 | 20500 | 5667 | 22208 | 33000 | 1584 |
| [AA](boundary/AA/README.md) | 64 × 1 | 24791 | 8208 | 24792 | 41208 | 2500 |
| [AA](boundary/AA/README.md) | 3 × 80 | 33500 | 14458 | 33875 | 45917 | 4833 |
| [AA](boundary/AA/README.md) | 80 × 3 | 32291 | 15750 | 31416 | 59292 | 5541 |
| [AA](boundary/AA/README.md) | 8 × 128 | 42583 | 33833 | 40417 | 56709 | 15916 |
| [AA](boundary/AA/README.md) | 128 × 8 | 42875 | 38375 | 39042 | 77666 | 18375 |
| [AA](boundary/AA/README.md) | 16 × 256 | 64917 | 64917 | 64583 | 86208 | 57458 |
| [AA](boundary/AA/README.md) | 256 × 16 | 62958 | 63333 | 58792 | 122167 | 65000 |
| [AE](boundary/AE/README.md) | 1 × 1 | 792 | 1000 | 7625 | 6750 | 375 |
| [AE](boundary/AE/README.md) | 2 × 2 | 5750 | 5875 | 21208 | 30500 | 917 |
| [AE](boundary/AE/README.md) | 4 × 4 | 5875 | 7500 | 21625 | 31250 | 1583 |
| [AE](boundary/AE/README.md) | 5 × 5 | 7000 | 8334 | 21250 | 31250 | 2041 |
| [AE](boundary/AE/README.md) | 8 × 8 | 12791 | 11708 | 22833 | 33708 | 4625 |
| [AE](boundary/AE/README.md) | 12 × 12 | 25541 | 23875 | 22500 | 39042 | 9958 |
| [AE](boundary/AE/README.md) | 16 × 16 | 25541 | 35625 | 23250 | 40916 | 17292 |
| [AE](boundary/AE/README.md) | 32 × 32 | 28791 | 115833 | 30792 | 46667 | 65375 |
| [AE](boundary/AE/README.md) | 63 × 63 | 38000 | 405541 | 41291 | 62458 | 238541 |
| [AE](boundary/AE/README.md) | 64 × 64 | 44792 | 467792 | 44375 | 68042 | 270500 |
| [AE](boundary/AE/README.md) | 65 × 65 | 41500 | 40583 | 39000 | 64292 | — |
| [AE](boundary/AE/README.md) | 96 × 96 | 52167 | 54625 | 50958 | 82333 | — |
| [AE](boundary/AE/README.md) | 128 × 128 | 64875 | 67291 | 63792 | 99875 | — |
| [AE](boundary/AE/README.md) | 1024 × 1024 | 368875 | 365334 | 365708 | 564125 | — |
| [AE](boundary/AE/README.md) | 1 × 64 | 20000 | 7625 | 18958 | 31709 | 4209 |
| [AE](boundary/AE/README.md) | 64 × 1 | 23125 | 10417 | 21000 | 39959 | 5250 |
| [AE](boundary/AE/README.md) | 3 × 80 | 38292 | 35750 | 38875 | 53750 | 16667 |
| [AE](boundary/AE/README.md) | 80 × 3 | 29958 | 33417 | 31709 | 56500 | 15167 |
| [AE](boundary/AE/README.md) | 8 × 128 | 49834 | 122542 | 47917 | 61375 | 67791 |
| [AE](boundary/AE/README.md) | 128 × 8 | 38584 | 114750 | 41292 | 74209 | 61833 |
| [AE](boundary/AE/README.md) | 16 × 256 | 63041 | 64833 | 63583 | 77833 | 236833 |
| [AE](boundary/AE/README.md) | 256 × 16 | 62750 | 67792 | 65042 | 124541 | 256583 |
| [AM](boundary/AM/README.md) | 1 × 1 | 1666 | 2084 | 20750 | 12667 | 541 |
| [AM](boundary/AM/README.md) | 2 × 2 | 5333 | 5625 | 24083 | 36334 | 875 |
| [AM](boundary/AM/README.md) | 4 × 4 | 6875 | 6416 | 30292 | 41042 | 1583 |
| [AM](boundary/AM/README.md) | 5 × 5 | 8417 | 8000 | 30500 | 40250 | 2000 |
| [AM](boundary/AM/README.md) | 8 × 8 | 11750 | 12459 | 31292 | 41417 | 3709 |
| [AM](boundary/AM/README.md) | 12 × 12 | 32750 | 23500 | 32083 | 45208 | 7500 |
| [AM](boundary/AM/README.md) | 16 × 16 | 34083 | 36542 | 30209 | 48417 | 13042 |
| [AM](boundary/AM/README.md) | 32 × 32 | 60750 | 136333 | 45542 | 64458 | 57500 |
| [AM](boundary/AM/README.md) | 63 × 63 | 52875 | 427916 | 54500 | 71791 | 188208 |
| [AM](boundary/AM/README.md) | 64 × 64 | 53291 | 438041 | 55167 | 72834 | 192750 |
| [AM](boundary/AM/README.md) | 65 × 65 | 55625 | 50667 | 51625 | 74875 | — |
| [AM](boundary/AM/README.md) | 96 × 96 | 70209 | 65917 | 70667 | 91833 | — |
| [AM](boundary/AM/README.md) | 128 × 128 | 84166 | 81459 | 83292 | 108417 | — |
| [AM](boundary/AM/README.md) | 1024 × 1024 | 495667 | 512792 | 489375 | 640125 | — |
| [AM](boundary/AM/README.md) | 1 × 64 | 32459 | 12500 | 28875 | 41792 | 4458 |
| [AM](boundary/AM/README.md) | 64 × 1 | 25250 | 8875 | 24375 | 39083 | 5875 |
| [AM](boundary/AM/README.md) | 3 × 80 | 51292 | 42459 | 47750 | 58833 | 15125 |
| [AM](boundary/AM/README.md) | 80 × 3 | 40083 | 32666 | 42333 | 64333 | 11083 |
| [AM](boundary/AM/README.md) | 8 × 128 | 55417 | 149000 | 57375 | 63584 | 61750 |
| [AM](boundary/AM/README.md) | 128 × 8 | 58708 | 98208 | 59500 | 92167 | 39542 |
| [AM](boundary/AM/README.md) | 16 × 256 | 83541 | 83917 | 77292 | 89625 | 206375 |
| [AM](boundary/AM/README.md) | 256 × 16 | 99792 | 93250 | 94792 | 153083 | 197250 |
| [AN](boundary/AN/README.md) | 1 × 1 | 1666 | 2000 | 15292 | 12250 | 583 |
| [AN](boundary/AN/README.md) | 2 × 2 | 4583 | 6333 | 23417 | 31125 | 1000 |
| [AN](boundary/AN/README.md) | 4 × 4 | 6000 | 7417 | 24458 | 33750 | 1583 |
| [AN](boundary/AN/README.md) | 5 × 5 | 8708 | 8625 | 24959 | 36125 | 2083 |
| [AN](boundary/AN/README.md) | 8 × 8 | 10875 | 11666 | 26250 | 36667 | 3625 |
| [AN](boundary/AN/README.md) | 12 × 12 | 25333 | 17417 | 27542 | 39708 | 6000 |
| [AN](boundary/AN/README.md) | 16 × 16 | 28000 | 28125 | 28583 | 44208 | 10417 |
| [AN](boundary/AN/README.md) | 32 × 32 | 33083 | 79209 | 36000 | 53959 | 34041 |
| [AN](boundary/AN/README.md) | 63 × 63 | 49792 | 336250 | 45292 | 68209 | 155042 |
| [AN](boundary/AN/README.md) | 64 × 64 | 54750 | 368458 | 52125 | 79208 | 165292 |
| [AN](boundary/AN/README.md) | 65 × 65 | 51333 | 46208 | 50042 | 74500 | — |
| [AN](boundary/AN/README.md) | 96 × 96 | 62375 | 57458 | 58083 | 84875 | — |
| [AN](boundary/AN/README.md) | 128 × 128 | 79833 | 87292 | 92750 | 113625 | — |
| [AN](boundary/AN/README.md) | 1024 × 1024 | 391084 | 384875 | 383416 | 547208 | — |
| [AN](boundary/AN/README.md) | 1 × 64 | 27167 | 8166 | 28541 | 37792 | 2375 |
| [AN](boundary/AN/README.md) | 64 × 1 | 25083 | 13208 | 25083 | 42958 | 4958 |
| [AN](boundary/AN/README.md) | 3 × 80 | 39625 | 30875 | 39000 | 50708 | 11375 |
| [AN](boundary/AN/README.md) | 80 × 3 | 42042 | 24792 | 38000 | 62708 | 9000 |
| [AN](boundary/AN/README.md) | 8 × 128 | 48583 | 69209 | 43250 | 60791 | 31834 |
| [AN](boundary/AN/README.md) | 128 × 8 | 49375 | 81917 | 50333 | 76958 | 34958 |
| [AN](boundary/AN/README.md) | 16 × 256 | 72125 | 70709 | 68500 | 88917 | 175458 |
| [AN](boundary/AN/README.md) | 256 × 16 | 75125 | 75958 | 78333 | 121000 | 193417 |
| [AS](boundary/AS/README.md) | 1 × 1 | 1625 | 1875 | 15625 | 11458 | 500 |
| [AS](boundary/AS/README.md) | 2 × 2 | 5750 | 6125 | 20125 | 30084 | 1125 |
| [AS](boundary/AS/README.md) | 4 × 4 | 6959 | 6834 | 18167 | 28833 | 1792 |
| [AS](boundary/AS/README.md) | 5 × 5 | 6667 | 7791 | 19333 | 30833 | 2250 |
| [AS](boundary/AS/README.md) | 8 × 8 | 9625 | 9375 | 23000 | 31292 | 3833 |
| [AS](boundary/AS/README.md) | 12 × 12 | 21834 | 16750 | 23334 | 34708 | 8042 |
| [AS](boundary/AS/README.md) | 16 × 16 | 24875 | 23417 | 27916 | 40625 | 11792 |
| [AS](boundary/AS/README.md) | 32 × 32 | 32833 | 56750 | 34334 | 51375 | 33667 |
| [AS](boundary/AS/README.md) | 63 × 63 | 43458 | 132833 | 42375 | 61916 | 82916 |
| [AS](boundary/AS/README.md) | 64 × 64 | 42583 | 136542 | 42000 | 59541 | 83042 |
| [AS](boundary/AS/README.md) | 65 × 65 | 43000 | 40667 | 42083 | 62625 | — |
| [AS](boundary/AS/README.md) | 96 × 96 | 58625 | 54166 | 56208 | 82208 | — |
| [AS](boundary/AS/README.md) | 128 × 128 | 64209 | 60208 | 67375 | 90917 | — |
| [AS](boundary/AS/README.md) | 1024 × 1024 | 387625 | 382708 | 387625 | 529000 | — |
| [AS](boundary/AS/README.md) | 1 × 64 | 22542 | 6542 | 21458 | 31208 | 1834 |
| [AS](boundary/AS/README.md) | 64 × 1 | 25667 | 7541 | 26125 | 40958 | 2875 |
| [AS](boundary/AS/README.md) | 3 × 80 | 27583 | 13125 | 27000 | 45208 | 5125 |
| [AS](boundary/AS/README.md) | 80 × 3 | 44500 | 16417 | 34333 | 63000 | 5917 |
| [AS](boundary/AS/README.md) | 8 × 128 | 48917 | 34791 | 51167 | 56625 | 18417 |
| [AS](boundary/AS/README.md) | 128 × 8 | 44542 | 38208 | 45000 | 70708 | 20791 |
| [AS](boundary/AS/README.md) | 16 × 256 | 73000 | 74208 | 74083 | 77250 | 61959 |
| [AS](boundary/AS/README.md) | 256 × 16 | 67083 | 68875 | 65875 | 110917 | 68333 |
| [AY](boundary/AY/README.md) | 1 × 1 | 750 | 1083 | 10125 | 7250 | 416 |
| [AY](boundary/AY/README.md) | 2 × 2 | 5041 | 5750 | 19458 | 33791 | 875 |
| [AY](boundary/AY/README.md) | 4 × 4 | 6833 | 5875 | 23667 | 37167 | 1375 |
| [AY](boundary/AY/README.md) | 5 × 5 | 18166 | 18375 | 56625 | 91250 | 4500 |
| [AY](boundary/AY/README.md) | 8 × 8 | 11500 | 10583 | 24667 | 37167 | 3542 |
| [AY](boundary/AY/README.md) | 12 × 12 | 22792 | 19000 | 21666 | 40000 | 6667 |
| [AY](boundary/AY/README.md) | 16 × 16 | 27250 | 30125 | 26875 | 45000 | 13042 |
| [AY](boundary/AY/README.md) | 32 × 32 | 33542 | 120000 | 33458 | 57666 | 56958 |
| [AY](boundary/AY/README.md) | 63 × 63 | 45291 | 428791 | 46583 | 71458 | 210084 |
| [AY](boundary/AY/README.md) | 64 × 64 | 44042 | 415875 | 44458 | 70625 | 224792 |
| [AY](boundary/AY/README.md) | 65 × 65 | 45458 | 45333 | 45875 | 72333 | — |
| [AY](boundary/AY/README.md) | 96 × 96 | 56959 | 58292 | 57042 | 89250 | — |
| [AY](boundary/AY/README.md) | 128 × 128 | 69375 | 72583 | 70125 | 108750 | — |
| [AY](boundary/AY/README.md) | 1024 × 1024 | 410708 | 409250 | 406375 | 602834 | — |
| [AY](boundary/AY/README.md) | 1 × 64 | 24292 | 9875 | 23333 | 32625 | 3750 |
| [AY](boundary/AY/README.md) | 64 × 1 | 26625 | 9125 | 25959 | 43459 | 3375 |
| [AY](boundary/AY/README.md) | 3 × 80 | 37792 | 36542 | 38709 | 52417 | 15500 |
| [AY](boundary/AY/README.md) | 80 × 3 | 34917 | 30000 | 31375 | 60333 | 11791 |
| [AY](boundary/AY/README.md) | 8 × 128 | 51125 | 119000 | 46834 | 65541 | 61458 |
| [AY](boundary/AY/README.md) | 128 × 8 | 42792 | 91458 | 43292 | 77750 | 46208 |
| [AY](boundary/AY/README.md) | 16 × 256 | 76834 | 76250 | 73833 | 95125 | 226334 |
| [AY](boundary/AY/README.md) | 256 × 16 | 63250 | 61709 | 62375 | 120375 | 198750 |
| [BD](boundary/BD/README.md) | 1 × 1 | 833 | 1041 | 10083 | 7583 | 334 |
| [BD](boundary/BD/README.md) | 2 × 2 | 5042 | 5083 | 22166 | 28667 | 916 |
| [BD](boundary/BD/README.md) | 4 × 4 | 5875 | 7541 | 24125 | 32750 | 1541 |
| [BD](boundary/BD/README.md) | 5 × 5 | 7625 | 8958 | 27417 | 36416 | 1833 |
| [BD](boundary/BD/README.md) | 8 × 8 | 11709 | 11708 | 25459 | 34583 | 3625 |
| [BD](boundary/BD/README.md) | 12 × 12 | 25875 | 21875 | 23083 | 36791 | 7875 |
| [BD](boundary/BD/README.md) | 16 × 16 | 28084 | 34500 | 23166 | 38167 | 13083 |
| [BD](boundary/BD/README.md) | 32 × 32 | 35666 | 134375 | 35416 | 49750 | 59666 |
| [BD](boundary/BD/README.md) | 63 × 63 | 55709 | 497500 | 47792 | 68583 | 231792 |
| [BD](boundary/BD/README.md) | 64 × 64 | 44584 | 489292 | 44416 | 56334 | 232959 |
| [BD](boundary/BD/README.md) | 65 × 65 | 49209 | 44792 | 47083 | 60459 | — |
| [BD](boundary/BD/README.md) | 96 × 96 | 64041 | 59041 | 62666 | 75916 | — |
| [BD](boundary/BD/README.md) | 128 × 128 | 72917 | 72500 | 70958 | 90209 | — |
| [BD](boundary/BD/README.md) | 1024 × 1024 | 400041 | 390791 | 417458 | 460542 | — |
| [BD](boundary/BD/README.md) | 1 × 64 | 20958 | 6625 | 21083 | 30292 | 1750 |
| [BD](boundary/BD/README.md) | 64 × 1 | 24125 | 10292 | 21417 | 33209 | 5500 |
| [BD](boundary/BD/README.md) | 3 × 80 | 34125 | 35375 | 35125 | 44542 | 13625 |
| [BD](boundary/BD/README.md) | 80 × 3 | 37500 | 42250 | 35500 | 55042 | 15875 |
| [BD](boundary/BD/README.md) | 8 × 128 | 49666 | 120583 | 46042 | 67167 | 51208 |
| [BD](boundary/BD/README.md) | 128 × 8 | 46750 | 130625 | 47000 | 66709 | 61584 |
| [BD](boundary/BD/README.md) | 16 × 256 | 60750 | 61959 | 61958 | 73167 | 194666 |
| [BD](boundary/BD/README.md) | 256 × 16 | 70417 | 74458 | 69625 | 96167 | 228583 |
| [BH](boundary/BH/README.md) | 1 × 1 | 1667 | 1875 | 14042 | 12125 | 542 |
| [BH](boundary/BH/README.md) | 2 × 2 | 5459 | 5083 | 16584 | 29708 | 1042 |
| [BH](boundary/BH/README.md) | 4 × 4 | 6458 | 7958 | 22125 | 35750 | 1750 |
| [BH](boundary/BH/README.md) | 5 × 5 | 9542 | 9709 | 25125 | 37584 | 2709 |
| [BH](boundary/BH/README.md) | 8 × 8 | 14333 | 14875 | 25042 | 40208 | 5375 |
| [BH](boundary/BH/README.md) | 12 × 12 | 25708 | 26542 | 23625 | 41625 | 10083 |
| [BH](boundary/BH/README.md) | 16 × 16 | 26042 | 37459 | 26708 | 42417 | 15959 |
| [BH](boundary/BH/README.md) | 32 × 32 | 33042 | 111542 | 28459 | 52500 | 54708 |
| [BH](boundary/BH/README.md) | 63 × 63 | 44500 | 391417 | 44291 | 68917 | 201208 |
| [BH](boundary/BH/README.md) | 64 × 64 | 48708 | 452250 | 47417 | 76208 | 227375 |
| [BH](boundary/BH/README.md) | 65 × 65 | 45333 | 37625 | 44750 | 71209 | — |
| [BH](boundary/BH/README.md) | 96 × 96 | 59417 | 50333 | 57500 | 91875 | — |
| [BH](boundary/BH/README.md) | 128 × 128 | 70750 | 60958 | 69125 | 107416 | — |
| [BH](boundary/BH/README.md) | 1024 × 1024 | 373542 | 377917 | 374458 | 581208 | — |
| [BH](boundary/BH/README.md) | 1 × 64 | 18667 | 8125 | 20625 | 32750 | 6000 |
| [BH](boundary/BH/README.md) | 64 × 1 | 26958 | 11833 | 25541 | 47375 | 4583 |
| [BH](boundary/BH/README.md) | 3 × 80 | 35792 | 39500 | 34084 | 49833 | 16541 |
| [BH](boundary/BH/README.md) | 80 × 3 | 103542 | 100750 | 111208 | 109875 | 43333 |
| [BH](boundary/BH/README.md) | 8 × 128 | 49625 | 145292 | 49209 | 65375 | 70584 |
| [BH](boundary/BH/README.md) | 128 × 8 | 51333 | 101625 | 51125 | 88708 | 51708 |
| [BH](boundary/BH/README.md) | 16 × 256 | 74083 | 72875 | 71458 | 92541 | 237125 |
| [BH](boundary/BH/README.md) | 256 × 16 | 69417 | 69375 | 68208 | 134125 | 234166 |
| [BJ](boundary/BJ/README.md) | 1 × 1 × 1 | 2000 | 2042 | 25417 | 15958 | 625 |
| [BJ](boundary/BJ/README.md) | 2 × 2 × 2 | 5042 | 6833 | 29917 | 41916 | 1125 |
| [BJ](boundary/BJ/README.md) | 4 × 4 × 4 | 7750 | 7209 | 31709 | 44292 | 2875 |
| [BJ](boundary/BJ/README.md) | 5 × 5 × 5 | 12959 | 12166 | 34917 | 47333 | 3708 |
| [BJ](boundary/BJ/README.md) | 8 × 8 × 8 | 36291 | 24417 | 32459 | 48000 | 8500 |
| [BJ](boundary/BJ/README.md) | 12 × 12 × 12 | 34083 | 47833 | 37084 | 50833 | 20125 |
| [BJ](boundary/BJ/README.md) | 16 × 16 × 16 | 41500 | 103333 | 44042 | 54041 | 42875 |
| [BJ](boundary/BJ/README.md) | 32 × 32 × 32 | 52500 | 48875 | 54042 | 64709 | — |
| [BJ](boundary/BJ/README.md) | 63 × 63 × 63 | 77041 | 71125 | 75875 | 86000 | — |
| [BJ](boundary/BJ/README.md) | 64 × 64 × 64 | 70667 | 70167 | 74750 | 82792 | — |
| [BJ](boundary/BJ/README.md) | 65 × 65 × 65 | 73708 | 70000 | 74708 | 83000 | — |
| [BJ](boundary/BJ/README.md) | 96 × 96 × 96 | 98208 | 91958 | 94833 | 101875 | — |
| [BJ](boundary/BJ/README.md) | 128 × 128 × 128 | 116041 | 109875 | 115750 | 118125 | — |
| [BJ](boundary/BJ/README.md) | 1024 × 1024 × 1024 | 736833 | 726750 | 755625 | 673209 | — |
| [BO](boundary/BO/README.md) | 1 × 1 × 1 × 1 | 2291 | 2333 | 26042 | 20167 | 875 |
| [BO](boundary/BO/README.md) | 2 × 2 × 2 × 2 | 9875 | 9084 | 32250 | 43084 | 1833 |
| [BO](boundary/BO/README.md) | 4 × 4 × 4 × 4 | 12541 | 14125 | 36792 | 50500 | 11875 |
| [BO](boundary/BO/README.md) | 5 × 5 × 5 × 5 | 36125 | 18208 | 35167 | 50042 | 21333 |
| [BO](boundary/BO/README.md) | 8 × 8 × 8 × 8 | 41416 | 159416 | 39584 | 53208 | 70958 |
| [BO](boundary/BO/README.md) | 12 × 12 × 12 × 12 | 44375 | 38584 | 41791 | 56791 | — |
| [BO](boundary/BO/README.md) | 16 × 16 × 16 × 16 | 42542 | 43208 | 44167 | 60417 | — |
| [BO](boundary/BO/README.md) | 32 × 32 × 32 × 32 | 59791 | 56542 | 58000 | 77458 | — |
| [BO](boundary/BO/README.md) | 63 × 63 × 63 × 63 | 91167 | 94000 | 98042 | 121834 | — |
| [BO](boundary/BO/README.md) | 64 × 64 × 64 × 64 | 80959 | 82417 | 80542 | 105667 | — |
| [BO](boundary/BO/README.md) | 65 × 65 × 65 × 65 | 86625 | 88625 | 83375 | 113292 | — |
| [BO](boundary/BO/README.md) | 96 × 96 × 96 × 96 | 121209 | 126667 | 112125 | 154292 | — |
| [BO](boundary/BO/README.md) | 128 × 128 × 128 × 128 | 135542 | 151416 | 135125 | 176000 | — |
| [BO](boundary/BO/README.md) | 1024 × 1024 × 1024 × 1024 | 726166 | 728500 | 717125 | 949625 | — |
| [BP](boundary/BP/README.md) | 1 × 1 × 1 × 1 × 1 | 2375 | 2709 | 27541 | 24500 | 875 |
| [BP](boundary/BP/README.md) | 2 × 2 × 2 × 2 × 2 | 14166 | 12042 | 37959 | 53458 | 2917 |
| [BP](boundary/BP/README.md) | 4 × 4 × 4 × 4 × 4 | 68959 | 37542 | 57125 | 103209 | 11125 |
| [BP](boundary/BP/README.md) | 5 × 5 × 5 × 5 × 5 | 40083 | 39583 | 38750 | 57625 | 15416 |
| [BP](boundary/BP/README.md) | 8 × 8 × 8 × 8 × 8 | 49833 | 43208 | 50208 | 66250 | — |
| [BP](boundary/BP/README.md) | 12 × 12 × 12 × 12 × 12 | 54250 | 47750 | 55250 | 74750 | — |
| [BP](boundary/BP/README.md) | 16 × 16 × 16 × 16 × 16 | 51000 | 48042 | 54375 | 71375 | — |
| [BP](boundary/BP/README.md) | 32 × 32 × 32 × 32 × 32 | 74459 | 66417 | 74666 | 94917 | — |
| [BP](boundary/BP/README.md) | 63 × 63 × 63 × 63 × 63 | 111709 | 113167 | 117208 | 142541 | — |
| [BP](boundary/BP/README.md) | 64 × 64 × 64 × 64 × 64 | 100209 | 95000 | 100000 | 125583 | — |
| [BP](boundary/BP/README.md) | 65 × 65 × 65 × 65 × 65 | 101167 | 96792 | 101083 | 130375 | — |
| [BP](boundary/BP/README.md) | 96 × 96 × 96 × 96 × 96 | 138500 | 137917 | 139334 | 177750 | — |
| [BP](boundary/BP/README.md) | 128 × 128 × 128 × 128 × 128 | 180458 | 172833 | 178917 | 221042 | — |
| [BP](boundary/BP/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 1033125 | 1042042 | 1018583 | 1371625 | — |
| [BQ](boundary/BQ/README.md) | 1 × 1 × 1 | 2209 | 2667 | 25375 | 19291 | 833 |
| [BQ](boundary/BQ/README.md) | 2 × 2 × 2 | 9875 | 9334 | 27291 | 46667 | 1667 |
| [BQ](boundary/BQ/README.md) | 4 × 4 × 4 | 15584 | 15708 | 34334 | 49709 | 4584 |
| [BQ](boundary/BQ/README.md) | 5 × 5 × 5 | 17458 | 15959 | 32583 | 48666 | 6833 |
| [BQ](boundary/BQ/README.md) | 8 × 8 × 8 | 39042 | 56417 | 34625 | 53042 | 19792 |
| [BQ](boundary/BQ/README.md) | 12 × 12 × 12 | 42625 | 115000 | 40875 | 60792 | 43458 |
| [BQ](boundary/BQ/README.md) | 16 × 16 × 16 | 47334 | 187667 | 44625 | 65041 | 73166 |
| [BQ](boundary/BQ/README.md) | 32 × 32 × 32 | 57333 | 55042 | 56875 | 83709 | — |
| [BQ](boundary/BQ/README.md) | 63 × 63 × 63 | 77000 | 70375 | 76625 | 101208 | — |
| [BQ](boundary/BQ/README.md) | 64 × 64 × 64 | 86708 | 81625 | 84166 | 110666 | — |
| [BQ](boundary/BQ/README.md) | 65 × 65 × 65 | 74209 | 71042 | 78875 | 102666 | — |
| [BQ](boundary/BQ/README.md) | 96 × 96 × 96 | 109042 | 109834 | 108500 | 144208 | — |
| [BQ](boundary/BQ/README.md) | 128 × 128 × 128 | 121125 | 118666 | 119250 | 154500 | — |
| [BQ](boundary/BQ/README.md) | 1024 × 1024 × 1024 | 754917 | 775917 | 756625 | 963083 | — |
| [BT](boundary/BT/README.md) | 1 × 1 × 1 × 1 | 2708 | 3083 | 36666 | 23000 | 875 |
| [BT](boundary/BT/README.md) | 2 × 2 × 2 × 2 | 12834 | 14208 | 39500 | 53875 | 2709 |
| [BT](boundary/BT/README.md) | 4 × 4 × 4 × 4 | 31958 | 31125 | 50000 | 63375 | 19875 |
| [BT](boundary/BT/README.md) | 5 × 5 × 5 × 5 | 59208 | 54167 | 57917 | 75542 | 26292 |
| [BT](boundary/BT/README.md) | 8 × 8 × 8 × 8 | 57916 | 165416 | 57167 | 70000 | 64667 |
| [BT](boundary/BT/README.md) | 12 × 12 × 12 × 12 | 56125 | 55875 | 52417 | 71167 | — |
| [BT](boundary/BT/README.md) | 16 × 16 × 16 × 16 | 66375 | 64333 | 65500 | 79042 | — |
| [BT](boundary/BT/README.md) | 32 × 32 × 32 × 32 | 83542 | 85958 | 81459 | 93625 | — |
| [BT](boundary/BT/README.md) | 63 × 63 × 63 × 63 | 113500 | 124208 | 112041 | 119375 | — |
| [BT](boundary/BT/README.md) | 64 × 64 × 64 × 64 | 110667 | 123708 | 113250 | 119083 | — |
| [BT](boundary/BT/README.md) | 65 × 65 × 65 × 65 | 122042 | 136125 | 120667 | 129792 | — |
| [BT](boundary/BT/README.md) | 96 × 96 × 96 × 96 | 168042 | 200250 | 179250 | 174875 | — |
| [BT](boundary/BT/README.md) | 128 × 128 × 128 × 128 | 190166 | 216708 | 187167 | 188459 | — |
| [BT](boundary/BT/README.md) | 1024 × 1024 × 1024 × 1024 | 1198333 | 1225084 | 1369958 | 1339000 | — |
| [BU](boundary/BU/README.md) | 1 × 1 × 1 × 1 × 1 | 1333 | 1667 | 20375 | 7708 | 666 |
| [BU](boundary/BU/README.md) | 2 × 2 × 2 × 2 × 2 | 10000 | 9291 | 45291 | 57208 | 1334 |
| [BU](boundary/BU/README.md) | 4 × 4 × 4 × 4 × 4 | 46750 | 32750 | 50125 | 67083 | 9375 |
| [BU](boundary/BU/README.md) | 5 × 5 × 5 × 5 × 5 | 55666 | 69125 | 51500 | 70375 | 22875 |
| [BU](boundary/BU/README.md) | 8 × 8 × 8 × 8 × 8 | 58583 | 51667 | 59125 | 77416 | — |
| [BU](boundary/BU/README.md) | 12 × 12 × 12 × 12 × 12 | 61708 | 56709 | 62417 | 81333 | — |
| [BU](boundary/BU/README.md) | 16 × 16 × 16 × 16 × 16 | 72458 | 65000 | 72792 | 91583 | — |
| [BU](boundary/BU/README.md) | 32 × 32 × 32 × 32 × 32 | 85084 | 79250 | 84666 | 102000 | — |
| [BU](boundary/BU/README.md) | 63 × 63 × 63 × 63 × 63 | 131875 | 121125 | 129667 | 147625 | — |
| [BU](boundary/BU/README.md) | 64 × 64 × 64 × 64 × 64 | 125000 | 118875 | 124500 | 141333 | — |
| [BU](boundary/BU/README.md) | 65 × 65 × 65 × 65 × 65 | 131750 | 123000 | 129458 | 148375 | — |
| [BU](boundary/BU/README.md) | 96 × 96 × 96 × 96 × 96 | 204083 | 190709 | 184833 | 211292 | — |
| [BU](boundary/BU/README.md) | 128 × 128 × 128 × 128 × 128 | 219125 | 208833 | 222708 | 233792 | — |
| [BU](boundary/BU/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 1230875 | 1228042 | 1225875 | 1260750 | — |
| [BW](boundary/BW/README.md) | 1 × 1 × 1 | 1917 | 2125 | 22875 | 16542 | 709 |
| [BW](boundary/BW/README.md) | 2 × 2 × 2 | 7375 | 6125 | 30083 | 40875 | 1333 |
| [BW](boundary/BW/README.md) | 4 × 4 × 4 | 9000 | 8834 | 29750 | 41834 | 4709 |
| [BW](boundary/BW/README.md) | 5 × 5 × 5 | 11166 | 10166 | 32000 | 44750 | 9000 |
| [BW](boundary/BW/README.md) | 8 × 8 × 8 | 30250 | 39291 | 32875 | 44792 | 13833 |
| [BW](boundary/BW/README.md) | 12 × 12 × 12 | 33084 | 105542 | 34583 | 47709 | 42375 |
| [BW](boundary/BW/README.md) | 16 × 16 × 16 | 32667 | 223458 | 37875 | 51750 | 93708 |
| [BW](boundary/BW/README.md) | 32 × 32 × 32 | 42584 | 40417 | 43834 | 59458 | — |
| [BW](boundary/BW/README.md) | 63 × 63 × 63 | 62500 | 58958 | 58709 | 81917 | — |
| [BW](boundary/BW/README.md) | 64 × 64 × 64 | 62208 | 56958 | 62458 | 80375 | — |
| [BW](boundary/BW/README.md) | 65 × 65 × 65 | 63292 | 60542 | 63042 | 81542 | — |
| [BW](boundary/BW/README.md) | 96 × 96 × 96 | 78666 | 80083 | 80625 | 105042 | — |
| [BW](boundary/BW/README.md) | 128 × 128 × 128 | 97042 | 96917 | 92666 | 120583 | — |
| [BW](boundary/BW/README.md) | 1024 × 1024 × 1024 | 542917 | 523500 | 536541 | 690542 | — |
| [BY](boundary/BY/README.md) | 1 × 1 × 1 × 1 | 2000 | 2250 | 26916 | 19625 | 792 |
| [BY](boundary/BY/README.md) | 2 × 2 × 2 × 2 | 7625 | 7333 | 36917 | 50375 | 1291 |
| [BY](boundary/BY/README.md) | 4 × 4 × 4 × 4 | 15125 | 16209 | 40500 | 58541 | 4042 |
| [BY](boundary/BY/README.md) | 5 × 5 × 5 × 5 | 38125 | 26417 | 41791 | 59542 | 8000 |
| [BY](boundary/BY/README.md) | 8 × 8 × 8 × 8 | 49583 | 105666 | 47875 | 70125 | 41792 |
| [BY](boundary/BY/README.md) | 12 × 12 × 12 × 12 | 50459 | 42917 | 48958 | 71334 | — |
| [BY](boundary/BY/README.md) | 16 × 16 × 16 × 16 | 52833 | 44292 | 51375 | 74917 | — |
| [BY](boundary/BY/README.md) | 32 × 32 × 32 × 32 | 62292 | 60750 | 65375 | 89000 | — |
| [BY](boundary/BY/README.md) | 63 × 63 × 63 × 63 | 92084 | 88167 | 89291 | 118916 | — |
| [BY](boundary/BY/README.md) | 64 × 64 × 64 × 64 | 96083 | 90708 | 93875 | 125542 | — |
| [BY](boundary/BY/README.md) | 65 × 65 × 65 × 65 | 100709 | 94417 | 96709 | 130833 | — |
| [BY](boundary/BY/README.md) | 96 × 96 × 96 × 96 | 136500 | 143166 | 139250 | 194500 | — |
| [BY](boundary/BY/README.md) | 128 × 128 × 128 × 128 | 160125 | 160000 | 155125 | 207042 | — |
| [BY](boundary/BY/README.md) | 1024 × 1024 × 1024 × 1024 | 890458 | 887250 | 888500 | 1203708 | — |
| [CI](boundary/CI/README.md) | 1 × 1 × 1 × 1 × 1 | 2542 | 3041 | 34833 | 24833 | 1000 |
| [CI](boundary/CI/README.md) | 2 × 2 × 2 × 2 × 2 | 6958 | 7916 | 38667 | 59000 | 4375 |
| [CI](boundary/CI/README.md) | 4 × 4 × 4 × 4 × 4 | 52583 | 34334 | 52208 | 72041 | 11250 |
| [CI](boundary/CI/README.md) | 5 × 5 × 5 × 5 × 5 | 52958 | 64125 | 56292 | 80709 | 25625 |
| [CI](boundary/CI/README.md) | 8 × 8 × 8 × 8 × 8 | 60833 | 55500 | 59167 | 85583 | — |
| [CI](boundary/CI/README.md) | 12 × 12 × 12 × 12 × 12 | 74417 | 60375 | 74083 | 97667 | — |
| [CI](boundary/CI/README.md) | 16 × 16 × 16 × 16 × 16 | 180208 | 146667 | 180583 | 246916 | — |
| [CI](boundary/CI/README.md) | 32 × 32 × 32 × 32 × 32 | 87541 | 73750 | 88084 | 113292 | — |
| [CI](boundary/CI/README.md) | 63 × 63 × 63 × 63 × 63 | 123833 | 109583 | 127416 | 161667 | — |
| [CI](boundary/CI/README.md) | 64 × 64 × 64 × 64 × 64 | 151334 | 130708 | 146875 | 194875 | — |
| [CI](boundary/CI/README.md) | 65 × 65 × 65 × 65 × 65 | 142667 | 122750 | 137959 | 178166 | — |
| [CI](boundary/CI/README.md) | 96 × 96 × 96 × 96 × 96 | 201750 | 186333 | 195750 | 255375 | — |
| [CI](boundary/CI/README.md) | 128 × 128 × 128 × 128 × 128 | 217959 | 192416 | 214250 | 266667 | — |
| [CI](boundary/CI/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 1281375 | 1292458 | 1303916 | 1517750 | — |
| [CJ](boundary/CJ/README.md) | 1 × 1 × 1 | 1083 | 1291 | 11625 | 7334 | 458 |
| [CJ](boundary/CJ/README.md) | 2 × 2 × 2 | 6291 | 7709 | 18750 | 31791 | 1334 |
| [CJ](boundary/CJ/README.md) | 4 × 4 × 4 | 13125 | 14000 | 20625 | 37625 | 3917 |
| [CJ](boundary/CJ/README.md) | 5 × 5 × 5 | 14375 | 15667 | 20375 | 34000 | 6166 |
| [CJ](boundary/CJ/README.md) | 8 × 8 × 8 | 22083 | 31042 | 21667 | 37333 | 21042 |
| [CJ](boundary/CJ/README.md) | 12 × 12 × 12 | 22292 | 72458 | 21875 | 41916 | 28458 |
| [CJ](boundary/CJ/README.md) | 16 × 16 × 16 | 25416 | 217375 | 24125 | 45333 | 91250 |
| [CJ](boundary/CJ/README.md) | 32 × 32 × 32 | 31125 | 37625 | 31875 | 66292 | — |
| [CJ](boundary/CJ/README.md) | 63 × 63 × 63 | 34917 | 43583 | 37625 | 69666 | — |
| [CJ](boundary/CJ/README.md) | 64 × 64 × 64 | 36209 | 43083 | 37458 | 70041 | — |
| [CJ](boundary/CJ/README.md) | 65 × 65 × 65 | 38417 | 45792 | 37583 | 72875 | — |
| [CJ](boundary/CJ/README.md) | 96 × 96 × 96 | 47375 | 58625 | 49458 | 92166 | — |
| [CJ](boundary/CJ/README.md) | 128 × 128 × 128 | 59000 | 71250 | 57500 | 108791 | — |
| [CJ](boundary/CJ/README.md) | 1024 × 1024 × 1024 | 325791 | 326541 | 330208 | 582959 | — |
| [CO](boundary/CO/README.md) | 1 × 1 × 1 × 1 | 2167 | 2541 | 21542 | 20500 | 791 |
| [CO](boundary/CO/README.md) | 2 × 2 × 2 × 2 | 10333 | 11458 | 27833 | 42250 | 2291 |
| [CO](boundary/CO/README.md) | 4 × 4 × 4 × 4 | 28000 | 30250 | 30584 | 46542 | 16250 |
| [CO](boundary/CO/README.md) | 5 × 5 × 5 × 5 | 26959 | 48167 | 27542 | 45750 | 30583 |
| [CO](boundary/CO/README.md) | 8 × 8 × 8 × 8 | 38750 | 171875 | 38500 | 62667 | 62459 |
| [CO](boundary/CO/README.md) | 12 × 12 × 12 × 12 | 37667 | 33833 | 38625 | 61875 | — |
| [CO](boundary/CO/README.md) | 16 × 16 × 16 × 16 | 43834 | 38958 | 41417 | 68125 | — |
| [CO](boundary/CO/README.md) | 32 × 32 × 32 × 32 | 55417 | 47292 | 50375 | 80917 | — |
| [CO](boundary/CO/README.md) | 63 × 63 × 63 × 63 | 81458 | 69167 | 80584 | 116042 | — |
| [CO](boundary/CO/README.md) | 64 × 64 × 64 × 64 | 85042 | 72584 | 85417 | 118875 | — |
| [CO](boundary/CO/README.md) | 65 × 65 × 65 × 65 | 83417 | 69791 | 82250 | 116833 | — |
| [CO](boundary/CO/README.md) | 96 × 96 × 96 × 96 | 110625 | 93459 | 110125 | 151250 | — |
| [CO](boundary/CO/README.md) | 128 × 128 × 128 × 128 | 131125 | 114875 | 134667 | 185291 | — |
| [CO](boundary/CO/README.md) | 1024 × 1024 × 1024 × 1024 | 851958 | 845833 | 850750 | 1139917 | — |
| [CR](boundary/CR/README.md) | 1 × 1 × 1 × 1 × 1 | 3042 | 2917 | 32208 | 27917 | 1166 |
| [CR](boundary/CR/README.md) | 2 × 2 × 2 × 2 × 2 | 13333 | 14375 | 38000 | 52584 | 2334 |
| [CR](boundary/CR/README.md) | 4 × 4 × 4 × 4 × 4 | 43667 | 31000 | 41875 | 75292 | 20583 |
| [CR](boundary/CR/README.md) | 5 × 5 × 5 × 5 × 5 | 42500 | 52917 | 41041 | 66959 | 27416 |
| [CR](boundary/CR/README.md) | 8 × 8 × 8 × 8 × 8 | 45750 | 39291 | 45625 | 74125 | — |
| [CR](boundary/CR/README.md) | 12 × 12 × 12 × 12 × 12 | 47959 | 42042 | 47958 | 80625 | — |
| [CR](boundary/CR/README.md) | 16 × 16 × 16 × 16 × 16 | 52375 | 47458 | 52792 | 85833 | — |
| [CR](boundary/CR/README.md) | 32 × 32 × 32 × 32 × 32 | 63792 | 59250 | 61208 | 102000 | — |
| [CR](boundary/CR/README.md) | 63 × 63 × 63 × 63 × 63 | 86917 | 85084 | 81083 | 143834 | — |
| [CR](boundary/CR/README.md) | 64 × 64 × 64 × 64 × 64 | 83833 | 84375 | 81209 | 140459 | — |
| [CR](boundary/CR/README.md) | 65 × 65 × 65 × 65 × 65 | 87667 | 90333 | 87500 | 145250 | — |
| [CR](boundary/CR/README.md) | 96 × 96 × 96 × 96 × 96 | 108833 | 117125 | 108250 | 188416 | — |
| [CR](boundary/CR/README.md) | 128 × 128 × 128 × 128 × 128 | 129292 | 146750 | 127042 | 230291 | — |
| [CR](boundary/CR/README.md) | 1024 × 1024 × 1024 × 1024 × 1024 | 670125 | 666125 | 667625 | 1302458 | — |
