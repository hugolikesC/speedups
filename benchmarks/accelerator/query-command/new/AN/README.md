# Glue for folding carton trials

A packaging lab plans to run each sample batch on every setup wide enough for its flat blanks. The result is total adhesive in milligrams for that trial plan.

Each batch gives a carton style, blank width in millimetres, samples to keep and samples to tear apart for inspection. Each seam gives a style, a span and two unglued end margins in millimetres. A setup specifies maximum feed width in millimetres, startup blanks, milligrams of adhesive per millimetre and milligrams needed to prime each head.

Each seam uses its own head. Every run primes each head once and glues the startup blanks too. Several batches may use the same style. Equal feed widths qualify. The model assumes every setup can handle every seam pattern and ignores cleaning losses, downtime and differences in board absorbency.
