# Finding distant copies in two maps

Distinct labels can yield repeating shelf codes. Each stage samples both ends and every wth key, where w is the integer square root of the length. For period p leaving at least w repeated positions, the first grid point j at or beyond p matches position j-p in the first window. Sampling guides the search. Two anchors suggest periods, and full slice comparisons verify them. Halving the comparison length can also find a prefix or suffix copied elsewhere.

For scattered repeats, an ordered dictionary can group equal keys. The two expansions restore prepared results first and then the original item order. Expected work and storage are linear.

A counterexample puts distinct keys at every sampled position and one common key everywhere else. With identity preparation, both stages miss every repeat and still pay for sampling and the intermediate tuple.
