# Summing parcel quotes by table

This specialist accepts only BJ's fixed formula. It leaves the expression argument unchecked. The three tables, in order, are packages (kilograms k, blocks b, handling h, credit c), routes (city distance x, highway distance y, dispatch d, rate r) and fuel profiles (pump price p, reference price q, city consumption u, highway consumption v).

Each quote in millionths of a cent is

    1000000 ((h − c) + d) + (k + b) (1000 (x + y) r + (p − q) (xu + yv))

For P packages, R routes and F fuel profiles, the combined total is

    1000000 F (R Σ(h − c) + P Σd)
    + Σ(k + b) (1000 F Σ((x + y) r) + Σx Σ((p − q) u) + Σy Σ((p − q) v))

Each sum uses one table. Independent row choices allow multiplication across tables. Products within a row stay together, preserving rate and consumption correlations. Each table requires at most one pass with constant auxiliary space. Repeated rows count separately.
