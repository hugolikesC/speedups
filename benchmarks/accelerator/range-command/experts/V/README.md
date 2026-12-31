# Ribbon for all layered bookmark pairs

Each distinct pair uses its longer ribbon for the backing and its shorter one for the overlay. Every catalogue length occurs in exactly n−1 samples. Because the cuts are equally spaced, the shortest and longest cuts together equal twice the mean cut length. Multiplying their sum by the number of pairs gives the total millimetres, including trim on both strips.

For fewer than two lengths the total is zero. Otherwise the solver halves the even factor in n(n−1) before multiplication. With at most a trillion lengths, the pair count fits in 79 bits. The longest step is 20 mm and the shortest cut including trim is at most 194 mm. The endpoint sum fits in 45 bits.

Two full-width multiplications and a scaled high-word addition therefore suffice. The solver returns a fresh big integer. Wider catalogues or different parameter limits require a new overflow bound.
