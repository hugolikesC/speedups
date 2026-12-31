// A zero count marks an absent key. A zero sum can be a valid answer.
#[derive(Clone, Copy, Default)]
struct Totals {
    count: u128,
    sum: i128,
}

impl Totals {
    #[inline]
    fn row(weight: i32) -> Self {
        Self {
            count: 1,
            sum: i128::from(weight),
        }
    }

    #[inline]
    fn add(&mut self, other: Self) {
        self.count += other.count;
        self.sum += other.sum;
    }

    #[inline]
    fn multiply(&mut self, factor: Self) {
        self.count *= factor.count;
        self.sum *= factor.sum;
    }

    #[inline]
    fn join(mut self, children: &[Branch], key: impl Fn(usize) -> i32) -> Self {
        for (column, child) in children {
            let Some(part) = child.get(key(*column)) else {
                return Self::default();
            };
            self.multiply(part);
        }
        self
    }
}

enum Keys {
    Range(i32),
    Sorted(Vec<i32>),
}

impl Keys {
    fn at(&self, i: usize) -> i32 {
        match self {
            Self::Range(base) => base + i as i32,
            Self::Sorted(keys) => keys[i],
        }
    }
}

struct Index {
    keys: Keys,
    values: Vec<Totals>,
}

type Branch = (usize, Index);

impl Index {
    #[inline]
    fn get(&self, key: i32) -> Option<Totals> {
        let i = match &self.keys {
            Keys::Range(base) => key.checked_sub(*base)? as usize,
            Keys::Sorted(keys) if keys.len() <= 8 => keys.iter().position(|&k| k == key)?,
            Keys::Sorted(keys) => keys.binary_search(&key).ok()?,
        };
        self.values.get(i).copied().filter(|v| v.count != 0)
    }

    // Fold equal keys in order without sorting the wide totals.
    fn ordered(entries: impl Iterator<Item = (i32, Totals)>) -> Self {
        let capacity = entries.size_hint().0;
        let mut keys = Vec::with_capacity(capacity);
        let mut values: Vec<Totals> = Vec::with_capacity(capacity);
        for (key, value) in entries {
            if value.count == 0 {
                continue;
            }
            if keys.last() == Some(&key) {
                values.last_mut().unwrap().add(value);
            } else {
                keys.push(key);
                values.push(value);
            }
        }
        let keys = if keys.len() == 1 {
            Keys::Range(keys[0])
        } else {
            Keys::Sorted(keys)
        };
        Self { keys, values }
    }

    // Both indexes are in ascending order. Scan a shorter sparse child once.
    fn intersect(&mut self, child: &Self) {
        let scan = match &child.keys {
            Keys::Sorted(keys) if keys.len() <= self.values.len() => Some(keys),
            _ => None,
        };
        let mut cursor = 0;
        for (i, value) in self.values.iter_mut().enumerate() {
            if value.count == 0 {
                continue;
            }
            let key = self.keys.at(i);
            if let Some(keys) = scan {
                while cursor < keys.len() && keys[cursor] < key {
                    cursor += 1;
                }
                if keys.get(cursor) == Some(&key) {
                    value.multiply(child.values[cursor]);
                } else {
                    *value = Totals::default();
                }
            } else {
                value.multiply(child.get(key).unwrap_or_default());
            }
        }
    }

    fn build(rows: &[[i32; 4]], column: usize, children: &[Branch], required: Option<i32>) -> Self {
        let evaluate = |row: &[i32; 4]| Totals::row(row[0]).join(children, |c| row[c]);
        if let Some(key) = required {
            // A singleton child rules out every other group before sorting.
            let mut total = Totals::default();
            for row in rows {
                if row[column] == key {
                    total.add(evaluate(row));
                }
            }
            return Self {
                keys: Keys::Range(key),
                values: vec![total],
            };
        }
        let mut lo = rows[0][column];
        let mut hi = lo;
        let mut ordered = true;
        for row in &rows[1..] {
            let key = row[column];
            ordered &= key >= hi;
            lo = lo.min(key);
            hi = hi.max(key);
        }
        if lo == hi {
            let mut total = Totals::default();
            if children.is_empty() {
                total.count = rows.len() as u128;
                total.sum = rows.iter().map(|row| i128::from(row[0])).sum();
            } else {
                for row in rows {
                    total.add(evaluate(row));
                }
            }
            return Self {
                keys: Keys::Range(lo),
                values: vec![total],
            };
        }

        // Use a direct offset only when even the holes fit in the row budget.
        let width = i64::from(hi) - i64::from(lo) + 1;
        if width <= rows.len() as i64 {
            let mut values = vec![Totals::default(); width as usize];
            for row in rows {
                values[(row[column] - lo) as usize].add(evaluate(row));
            }
            return Self {
                keys: Keys::Range(lo),
                values,
            };
        }
        if ordered {
            return Self::ordered(rows.iter().map(|r| (r[column], evaluate(r))));
        }

        // A leaf needs just a key and weight. Other nodes need a row offset.
        let mut local = [(0i32, 0i32); 16];
        let mut heap;
        let pairs = if rows.len() <= local.len() {
            &mut local[..rows.len()]
        } else {
            heap = vec![(0, 0); rows.len()];
            &mut heap[..]
        };
        if children.is_empty() {
            for (pair, row) in pairs.iter_mut().zip(rows) {
                *pair = (row[column], row[0]);
            }
            pairs.sort_unstable_by_key(|p| p.0);
            Self::ordered(pairs.iter().map(|&(key, w)| (key, Totals::row(w))))
        } else {
            for (i, row) in rows.iter().enumerate() {
                pairs[i] = (row[column], i as i32);
            }
            pairs.sort_unstable_by_key(|p| p.0);
            Self::ordered(
                pairs
                    .iter()
                    .map(|&(key, i)| (key, evaluate(&rows[i as usize]))),
            )
        }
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
    let mut pending: Vec<Vec<Branch>> = (0..tables.len()).map(|_| Vec::new()).collect();
    for i in (0..tables.len()).rev() {
        let column = if i == 0 { group } else { edges[i - 1].2 };
        let mut children = std::mem::take(&mut pending[i]);
        // A child depending only on the output key can be joined once per group.
        children.sort_unstable_by_key(|(c, index)| (*c == column, index.values.len()));
        let split = children.partition_point(|(c, _)| *c != column);
        let (per_row, per_key) = children.split_at(split);
        let required = per_key
            .first()
            .and_then(|(_, child)| (child.values.len() == 1).then(|| child.keys.at(0)));
        let mut index = Index::build(&tables[i], column, per_row, required);
        for (_, child) in per_key {
            index.intersect(child);
        }
        if i == 0 {
            let mut output = Vec::with_capacity(index.values.len());
            for (j, value) in index.values.into_iter().enumerate() {
                if value.count != 0 {
                    output.push((index.keys.at(j), value.count, value.sum));
                }
            }
            return output;
        }
        if index.values.iter().all(|v| v.count == 0) {
            return Vec::new();
        }
        let (parent, parent_column, _) = edges[i - 1];
        pending[parent].push((parent_column, index));
    }
    Vec::new()
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Enumerate full mixed-radix choices before applying any joins.
    fn exhaustive(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let mut answer = BTreeMap::new();
        let choices: usize = tables.iter().map(Vec::len).product();
        let mut selected = vec![[0; 4]; tables.len()];
        for mut code in 0..choices {
            for (slot, table) in selected.iter_mut().zip(tables) {
                *slot = table[code % table.len()];
                code /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(j, &(p, a, b))| selected[p][a] == selected[j + 1][b])
            {
                let entry = answer.entry(selected[0][group]).or_insert((0u128, 0i128));
                entry.0 += 1;
                entry.1 += selected.iter().map(|r| i128::from(r[0])).product::<i128>();
            }
        }
        answer
            .into_iter()
            .map(|(key, (n, sum))| (key, n, sum))
            .collect()
    }

    #[test]
    fn one_table_and_empty_joins() {
        let (lo, hi) = (i32::MIN, i32::MAX);
        let rows = vec![[lo, 0, hi, 0], [hi, 0, lo, 0], [lo, 0, hi, 0], [0; 4]];
        assert_eq!(
            solve(&[rows], &[], 2),
            vec![(lo, 1, i128::from(hi)), (0, 1, 0), (hi, 2, -4_294_967_296)]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
        assert!(solve(&[vec![[1; 4]], vec![]], &[(0, 2, 1)], 3).is_empty());
        let tables = [vec![[1, lo, 2, 3]], vec![[1, hi, 2, 3]]];
        assert!(solve(&tables, &[(0, 1, 1)], 1).is_empty());
        assert!(solve(&tables, &[(0, 1, 1)], 2).is_empty());
    }

    #[test]
    fn sibling_joins_and_cancellation() {
        let tables = [
            vec![
                [2, 7, 9, -5],
                [2, 7, 9, -5],
                [-3, 8, 10, 2],
                [0, 8, 9, 1],
                [7, 9, 9, 2],
            ],
            vec![[1, 5, 7, 0], [-2, 6, 7, 0], [4, 8, 8, 0]],
            vec![[2, 0, 0, 7], [-2, 0, 0, 7], [-2, 0, 0, 8]],
            vec![[1, 5, 0, 0], [3, 5, 0, 0], [-1, 6, 0, 0], [1, 8, 0, 0]],
        ];
        let edges = [(0, 1, 2), (0, 1, 3), (1, 1, 1)];
        assert_eq!(
            solve(&tables, &edges, 3),
            vec![(-5, 12, 0), (1, 1, 0), (2, 1, 24)]
        );
        assert_eq!(solve(&tables, &edges, 1), vec![(7, 12, 0), (8, 2, 24)]);
    }

    #[test]
    fn dense_holes_and_sparse_offsets() {
        let mut sparse: Vec<_> = (0..37).map(|i| [i - 10, i * 70001, i % 3 - 1, 0]).collect();
        let probes = vec![
            [1, 0, 0, 1],
            [3, 0, 1, -2],
            [6, 0, 420006, 1],
            [-2, 0, 70001, 0],
        ];
        let dense = vec![[1, 1, 0, 0], [-1, -1, 0, 0], [1, 1, 0, 0]];
        let edges = [(0, 2, 1), (1, 2, 1)];
        for _ in 0..2 {
            let tables = [probes.clone(), sparse.clone(), dense.clone()];
            assert_eq!(solve(&tables, &edges, 3), exhaustive(&tables, &edges, 3));
            sparse.reverse();
        }
        let tables = [probes, sparse];
        assert_eq!(
            solve(&tables, &edges[..1], 3),
            exhaustive(&tables, &edges[..1], 3)
        );
    }

    #[test]
    fn ordered_intersection_and_singleton_restriction() {
        let parent: Vec<_> = (0..39).map(|i| [i - 8, 5 * i - 80, 1, 0]).collect();
        let child: Vec<_> = (0..20).rev().map(|i| [2, 0, 9 * i - 94, 0]).collect();
        let edges = [(0, 1, 2)];
        for (tables, edge, group) in [
            ([parent.clone(), child.clone()], edges, 1),
            ([child, parent], [(0, 2, 1)], 2),
        ] {
            assert_eq!(
                solve(&tables, &edge, group),
                exhaustive(&tables, &edge, group)
            );
        }
        let root = vec![[4, 6, 0, 0], [3, -7, 0, 0], [-1, 6, 0, 0]];
        let matching = vec![[2, 0, 6, 0], [3, 0, 6, 0]];
        let mut data = vec![root, matching];
        assert_eq!(solve(&data, &edges, 1), vec![(6, 4, 15)]);
        data.push(vec![[1, 0, -7, 0]]);
        assert!(solve(&data, &[edges[0], edges[0]], 1).is_empty());
    }

    #[test]
    fn seeded_tiny_joins() {
        for seed in 0..256u64 {
            let mut state = seed;
            let mut next = |n: usize| {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                ((state >> 32) as usize) % n
            };
            let size = 1 + next(6);
            let group = 1 + next(3);
            let keys = [0, -1, 1, i32::MIN, i32::MAX, 300007];
            let width = 1 + next(keys.len());
            let mut tables = Vec::new();
            let mut edges = Vec::new();
            for i in 0..size {
                if i > 0 {
                    edges.push((next(i), 1 + next(3), 1 + next(3)));
                }
                let mut rows = Vec::new();
                let n = if seed % 23 == 0 && i == size - 1 {
                    0
                } else {
                    1 + next(4)
                };
                for _ in 0..n {
                    rows.push([
                        next(5) as i32 - 2,
                        keys[next(width)],
                        keys[next(width)],
                        keys[next(width)],
                    ]);
                }
                tables.push(rows);
            }
            assert_eq!(
                solve(&tables, &edges, group),
                exhaustive(&tables, &edges, group),
                "seed={seed}"
            );
        }
    }

    #[test]
    fn full_native_bound_and_wide_signed_product() {
        let mut tables = vec![vec![[1, 7, 7, 7]; 1024]; 12];
        for row in &mut tables[0] {
            row[0] = -1;
        }
        let edges = vec![(0, 1, 1); 11];
        assert_eq!(
            solve(&tables, &edges, 1),
            vec![(7, 1u128 << 120, -(1i128 << 120))]
        );
        let chain = vec![vec![[i32::MIN, 2, 2, 2]]; 3];
        assert_eq!(
            solve(&chain, &[(0, 1, 2), (1, 2, 3)], 3),
            vec![(2, 1, -(1i128 << 93))]
        );
    }
}
