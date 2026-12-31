# Summing a triangular sprite’s squared travel

The solver reads height n from the outer bound and offsets a and b from the two displacement terms. It assumes the supplied quarter turn and exactly the pixels with 0 ≤ x ≤ y < n.

Expanding (a − x − y)² + (b + x − y)² cancels the mixed products. Each pixel contributes a² + b², linear terms 2(b − a)x − 2(a + b)y and twice the sum of the squared coordinates.

For positive n there are n(n + 1)/2 pixels. Weighting each row by its length gives mean y of 2(n − 1)/3. Mean x is half that. Each index k occurs in n − k pixels as x and k + 1 as y. Thus the sum of x² + y² is (n + 1) times the sum of squares below n.

Substitution leaves one exact division by six. The formula also returns zero at height zero. The operation count is fixed, while integer widths grow with height.
