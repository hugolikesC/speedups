//! Exact grouped counts and signed weight products for bounded tree joins.

type Entry = (i32, u128, i128);
type Summary = Vec<Entry>;
type Factors = [Option<Summary>; 3];

// Keep only matching probes. Use binary search for a singleton or when
// probing costs at most one pass over the other side in key comparisons.
fn match_keys<T>(
    probes: &mut Vec<T>,
    sorted: bool,
    mut keys: &[Entry],
    key: impl Fn(&T) -> i32,
    mut apply: impl FnMut(&mut T, u128, i128),
) {
    if keys.is_empty() {
        probes.clear();
        return;
    }
    let depth = 1 + (usize::BITS - (keys.len() - 1).leading_zeros()) as usize;
    let binary = keys.len() == 1 || probes.len() <= keys.len() / depth;
    if !binary && !sorted {
        probes.sort_unstable_by_key(&key);
    }
    probes.retain_mut(|probe| {
        let wanted = key(probe);
        let hit = if binary {
            keys.binary_search_by_key(&wanted, |v| v.0)
                .ok()
                .map(|i| &keys[i])
        } else {
            // Keep the match at the cursor for duplicate parent keys.
            while !keys.is_empty() && keys[0].0 < wanted {
                keys = &keys[1..];
            }
            keys.first().filter(|v| v.0 == wanted)
        };
        if let Some(&(_, count, total)) = hit {
            apply(probe, count, total);
            true
        } else {
            false
        }
    });
}

// Independent branches joined on one parent column share the same key.
// Probe with the shorter summary and keep keys with a zero weighted total.
fn intersect(mut a: Summary, mut b: Summary) -> Summary {
    if a.len() > b.len() {
        std::mem::swap(&mut a, &mut b);
    }
    match_keys(
        &mut a,
        true,
        &b,
        |v| v.0,
        |v, n, w| {
            v.1 *= n;
            v.2 *= w;
        },
    );
    a
}

// Sort compact keys and payloads. Only the distinct keys need wide entries.
fn aggregate<T>(mut pairs: Vec<(i32, T)>, value: impl Fn(T) -> (u128, i128)) -> Summary {
    pairs.sort_unstable_by_key(|pair| pair.0);
    let mut result = Summary::with_capacity(pairs.len());
    for (key, payload) in pairs {
        let (count, total) = value(payload);
        match result.last_mut() {
            Some((last, n, w)) if *last == key => {
                *n += count;
                *w += total;
            }
            _ => result.push((key, count, total)),
        }
    }
    result
}

fn contract(rows: &[[i32; 4]], out: usize, mut factors: Factors) -> Summary {
    // A multiplier depending only on the outgoing key can be applied once
    // after adding all rows for that key. At most two other columns remain.
    let aligned = factors[out - 1].take();
    let mut joins = factors
        .iter()
        .enumerate()
        .filter_map(|(i, factor)| factor.as_deref().map(|s| (i + 1, s)));
    let first = joins.next();
    let second = joins.next();
    let local = match (first, second) {
        (None, _) => {
            let projected = rows.iter().map(|row| (row[out], row[0])).collect();
            aggregate(projected, |weight| (1, i128::from(weight)))
        }
        (Some(mut first), mut second) => {
            // Try the smaller key set first so misses can skip the next sort.
            if let Some(other) = &mut second {
                if other.1.len() < first.1.len() {
                    std::mem::swap(&mut first, other);
                }
            }
            let mut order: Vec<_> = rows
                .iter()
                .enumerate()
                .map(|(i, row)| (row[first.0], i))
                .collect();
            let mut values: Vec<_> = rows
                .iter()
                .map(|row| (1_u128, i128::from(row[0])))
                .collect();
            let next_key = second.map_or(out, |(column, _)| column);
            for (summary, next) in std::iter::once((first.1, next_key))
                .chain(second.map(|(_, summary)| (summary, out)))
            {
                match_keys(
                    &mut order,
                    false,
                    summary,
                    |v| v.0,
                    |(key, i), count, total| {
                        let v = &mut values[*i];
                        v.0 *= count;
                        v.1 *= total;
                        *key = rows[*i][next];
                    },
                );
                if order.is_empty() {
                    return Vec::new();
                }
            }
            aggregate(order, |i| values[i])
        }
    };
    match aligned {
        Some(summary) => intersect(local, summary),
        None => local,
    }
}

pub fn solve(
    tables: &[Vec<[i32; 4]>],
    edges: &[(usize, usize, usize)],
    group: usize,
) -> Vec<(i32, u128, i128)> {
    if tables.iter().any(Vec::is_empty) {
        return Vec::new();
    }
    // Each pending slot collects child summaries for one parent column.
    let mut pending: Vec<Factors> = (0..tables.len()).map(|_| [None, None, None]).collect();
    for child in (1..tables.len()).rev() {
        let (parent, a, b) = edges[child - 1];
        let summary = contract(&tables[child], b, pending.pop().unwrap());
        let slot = &mut pending[parent][a - 1];
        let combined = match slot.take() {
            Some(old) => intersect(old, summary),
            None => summary,
        };
        if combined.is_empty() {
            return Vec::new();
        }
        *slot = Some(combined);
    }
    contract(&tables[0], group, pending.pop().unwrap())
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Decode every position in the tiny Cartesian product before checking
    // any edge. Each tuple of row positions is a distinct choice.
    fn exhaustive(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let size = tables.iter().map(Vec::len).product::<usize>();
        let mut groups = BTreeMap::new();
        let mut selected = vec![[0; 4]; tables.len()];
        for mut code in 0..size {
            for (row, table) in selected.iter_mut().zip(tables) {
                *row = table[code % table.len()];
                code /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(j, &(p, a, b))| selected[p][a] == selected[j + 1][b])
            {
                let entry = groups.entry(selected[0][group]).or_insert((0_u128, 0_i128));
                entry.0 += 1;
                entry.1 += selected
                    .iter()
                    .map(|row| i128::from(row[0]))
                    .product::<i128>();
            }
        }
        groups
            .into_iter()
            .map(|(key, (count, total))| (key, count, total))
            .collect()
    }

    #[test]
    fn one_table_and_cancellation() {
        let rows = vec![
            [4, 0, i32::MAX, 1],
            [-2, 4, i32::MIN, 5],
            [0, 0, 0, 0],
            [-2, 4, i32::MIN, 5],
            [-4, 0, i32::MAX, 1],
        ];
        assert_eq!(
            solve(&[rows], &[], 2),
            vec![(i32::MIN, 2, -4), (0, 1, 0), (i32::MAX, 2, 0)]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
    }

    #[test]
    fn shared_keys_and_separate_columns() {
        let tables = vec![
            vec![
                [2, 4, 5, -7],
                [2, 4, 5, -7],
                [-1, 4, 9, 11],
                [0, 4, 5, 9],
                [3, 8, 5, -6],
            ],
            vec![[-1, 7, 4, 8], [2, 7, 4, 8], [1, 99, 4, 2]],
            vec![[3, 4, 1, 0], [3, 4, 1, 0]],
            vec![[-2, 1, 5, 0], [1, 1, 9, 0], [0, 3, 9, 0]],
            vec![[1, 7, 0, 0], [1, 7, 0, 0]],
        ];
        let edges = [(0, 1, 2), (0, 1, 1), (0, 2, 2), (1, 1, 1)];
        assert_eq!(
            solve(&tables, &edges, 3),
            vec![(-7, 16, -96), (9, 8, 0), (11, 16, -12)]
        );
    }

    #[test]
    fn signed_extremes_and_empty_joins() {
        let root = vec![[i32::MIN, i32::MAX, i32::MIN, -2]];
        let matching = vec![[i32::MIN, 0, 0, i32::MAX]];
        let edge = [(0, 1, 3)];
        assert_eq!(
            solve(&[root.clone(), matching.clone()], &edge, 1),
            vec![(i32::MAX, 1, 1_i128 << 62)]
        );
        assert!(solve(&[root.clone(), vec![]], &edge, 3).is_empty());
        let missing = vec![[1, 0, 0, i32::MIN]];
        assert!(solve(&[root.clone(), missing.clone()], &edge, 3).is_empty());
        assert!(solve(&[root, matching, missing], &[edge[0], edge[0]], 3).is_empty());
    }

    #[test]
    fn equal_keys_and_cancelled_branch() {
        let tables = vec![
            vec![[7, 5, 5, 5], [7, 5, 5, 5]],
            vec![[1, 5, 5, 5], [-1, 5, 5, 5]],
            vec![[2, 5, 5, 5]],
            vec![[-7, 5, 5, 5]],
        ];
        let edges = [(0, 2, 2), (1, 2, 3), (0, 2, 1)];
        assert_eq!(solve(&tables, &edges, 2), vec![(5, 4, 0)]);
    }

    #[test]
    fn three_columns_and_reordered_matching() {
        let tables = vec![
            vec![
                [2, 4, 1, -3],
                [5, 5, 1, -3],
                [0, 4, 1, 7],
                [-1, 4, 1, 9],
                [3, 5, 2, 9],
            ],
            vec![[2, 4, 0, 0], [1, 5, 0, 0], [3, 5, 0, 0]],
            vec![[-1, 1, 0, 0], [2, 1, 0, 0]],
            vec![[1, -3, 0, 0], [0, -3, 0, 0], [-1, 7, 0, 0]],
        ];
        let edges = [(0, 1, 1), (0, 2, 1), (0, 3, 1)];
        assert_eq!(solve(&tables, &edges, 3), vec![(-3, 12, 24), (7, 2, 0)]);
    }

    #[test]
    fn sparse_probes_into_large_summaries() {
        let root = vec![
            [2, 5, 0, -6],
            [3, -7, 0, 8],
            [-2, 5, 0, -6],
            [1, 1000, 0, 0],
            [1, 1, 0, -400],
        ];
        let by_first = (-64..=64).map(|k| [k, k, 0, 0]).collect();
        let by_group = (-64..=64).map(|k| [2, k, 0, 0]).collect();
        assert_eq!(
            solve(&[root, by_first, by_group], &[(0, 1, 1), (0, 3, 1)], 3),
            vec![(-6, 2, 0), (8, 1, -42)]
        );
    }

    #[test]
    fn fanout_at_the_bound() {
        // Twelve independent choices of 1024 rows have exactly 2^120 outcomes.
        let mut tables = vec![vec![[1, 7, 7, 7]; 1024]; 12];
        tables[0].fill([-1, 7, 7, 7]);
        let edges: Vec<_> = (1..12).map(|child| ((child - 1) / 2, 1, 2)).collect();
        assert_eq!(
            solve(&tables, &edges, 3),
            vec![(7, 1_u128 << 120, -(1_i128 << 120))]
        );
    }

    struct Rng(u64);

    impl Rng {
        fn pick(&mut self, bound: usize) -> usize {
            self.0 = self
                .0
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((self.0 >> 32) as usize) % bound
        }

        fn key(&mut self) -> i32 {
            [i32::MIN, -1, 0, 1, i32::MAX][self.pick(5)]
        }
    }

    #[test]
    fn seeded_tiny_products() {
        let mut nonempty = 0;
        for seed in 0..200 {
            let mut rng = Rng(seed);
            let size = 1 + rng.pick(7);
            let group = 1 + rng.pick(3);
            let mut tables: Vec<Vec<[i32; 4]>> = Vec::new();
            let mut edges = Vec::new();
            for child in 0..size {
                if child > 0 {
                    edges.push((rng.pick(child), 1 + rng.pick(3), 1 + rng.pick(3)));
                }
                let len = if rng.pick(24) == 0 {
                    0
                } else {
                    1 + rng.pick(4)
                };
                let mut rows = Vec::new();
                for j in 0..len {
                    if j > 0 && rng.pick(5) == 0 {
                        rows.push(rows[rng.pick(j)]);
                        continue;
                    }
                    let mut row = [rng.pick(7) as i32 - 3, rng.key(), rng.key(), rng.key()];
                    if child > 0 {
                        let (parent, a, b) = edges[child - 1];
                        let source = &tables[parent];
                        if !source.is_empty() && rng.pick(3) != 0 {
                            row[b] = source[rng.pick(source.len())][a];
                        }
                    }
                    rows.push(row);
                }
                tables.push(rows);
            }
            let expected = exhaustive(&tables, &edges, group);
            if !expected.is_empty() {
                nonempty += 1;
            }
            assert_eq!(solve(&tables, &edges, group), expected, "seed {seed}");
        }
        assert!(nonempty >= 100 && nonempty < 200);
    }
}
