// A slot represents one distinct key among the surviving parent rows.
use std::collections::HashMap;

enum Lookup {
    Dense(i32, Vec<usize>),
    Sparse(HashMap<i32, usize>),
}

struct Keys {
    lookup: Lookup,
    labels: Vec<i32>,
    slots: Vec<usize>,
}

impl Keys {
    fn new(values: impl ExactSizeIterator<Item = i32> + Clone) -> Self {
        let n = values.len();
        let (lo, hi) = values
            .clone()
            .fold((i32::MAX, i32::MIN), |(lo, hi), x| (lo.min(x), hi.max(x)));
        let width = i64::from(hi) - i64::from(lo) + 1;
        let mut lookup = if width <= 2 * n as i64 {
            Lookup::Dense(lo, vec![usize::MAX; width as usize])
        } else {
            Lookup::Sparse(HashMap::with_capacity(n))
        };
        let mut labels = Vec::new();
        let mut slots = Vec::with_capacity(n);
        for x in values {
            let id = match &mut lookup {
                Lookup::Dense(base, map) => &mut map[(x - *base) as usize],
                Lookup::Sparse(map) => map.entry(x).or_insert(usize::MAX),
            };
            if *id == usize::MAX {
                *id = labels.len();
                labels.push(x);
            }
            slots.push(*id);
        }
        Self {
            lookup,
            labels,
            slots,
        }
    }

    #[inline]
    fn find(&self, x: i32) -> Option<usize> {
        match &self.lookup {
            Lookup::Dense(base, map) => {
                let offset = (i64::from(x) - i64::from(*base)) as usize;
                map.get(offset).copied().filter(|&id| id != usize::MAX)
            }
            Lookup::Sparse(map) => map.get(&x).copied(),
        }
    }
}

#[derive(Clone, Copy, Default)]
struct Totals {
    count: u128,
    sum: i128,
}

impl Totals {
    const UNIT: Self = Self { count: 1, sum: 1 };

    fn multiply(&mut self, other: Self) {
        self.count *= other.count;
        self.sum *= other.sum;
    }
}

type Branches = [Vec<(usize, usize)>; 4];

struct Plan<'a> {
    tables: &'a [Vec<[i32; 4]>],
    children: Vec<Branches>,
}

impl Plan<'_> {
    // Multiply the caller's totals by the contributions of this subtree.
    // An empty set of surviving keys makes the complete inner join empty.
    fn attach(&self, node: usize, key: usize, keys: &Keys, totals: &mut [Totals]) -> bool {
        let branches = &self.children[node];
        let rows = &self.tables[node];
        let locate = |i: usize, row: &[i32; 4]| {
            if node == 0 {
                Some(keys.slots[i])
            } else {
                keys.find(row[key])
            }
        };

        let simple = (1..=3).all(|c| c == key || branches[c].is_empty());
        if simple && totals.len() == 1 {
            // A common parent key permits a single accumulator per child.
            let target = keys.labels[0];
            let (mut count, mut sum) = (0_u32, 0_i64);
            for row in rows {
                if row[key] == target {
                    count += 1;
                    sum += i64::from(row[0]);
                }
            }
            totals[0].count *= u128::from(count);
            totals[0].sum *= i128::from(sum);
        } else if simple {
            // Leaves and rows with only same-key children need no row state.
            // At most 32768 signed 32-bit weights fit comfortably in i64.
            let mut bins = vec![(0_u32, 0_i64); totals.len()];
            for (i, row) in rows.iter().enumerate() {
                if let Some(id) = locate(i, row) {
                    let bin = &mut bins[id];
                    bin.0 += 1;
                    bin.1 += i64::from(row[0]);
                }
            }
            for (value, (count, sum)) in totals.iter_mut().zip(bins) {
                value.count *= u128::from(count);
                value.sum *= i128::from(sum);
            }
        } else {
            let mut live = Vec::with_capacity(rows.len());
            for (i, row) in rows.iter().enumerate() {
                if let Some(id) = locate(i, row) {
                    if totals[id].count != 0 {
                        live.push((
                            row,
                            id,
                            Totals {
                                count: 1,
                                sum: i128::from(row[0]),
                            },
                        ));
                    }
                }
            }
            if live.is_empty() {
                return false;
            }
            for col in 1..=3 {
                if col == key || branches[col].is_empty() {
                    continue;
                }
                let domain = Keys::new(live.iter().map(|(row, _, _)| row[col]));
                let mut factors = vec![Totals::UNIT; domain.labels.len()];
                for &(child, child_key) in &branches[col] {
                    if !self.attach(child, child_key, &domain, &mut factors) {
                        return false;
                    }
                }
                let mut slots = domain.slots.into_iter();
                live.retain_mut(|(_, _, value)| {
                    value.multiply(factors[slots.next().unwrap()]);
                    value.count != 0
                });
                if live.is_empty() {
                    return false;
                }
            }
            let mut bins = vec![Totals::default(); totals.len()];
            for (_, id, value) in live {
                bins[id].count += value.count;
                bins[id].sum += value.sum;
            }
            for (value, bin) in totals.iter_mut().zip(bins) {
                value.multiply(bin);
            }
        }

        // A child keyed by the output column has one common factor for
        // every row in a bin. Apply it after summation using the same index.
        if !totals.iter().any(|x| x.count != 0) {
            return false;
        }
        for &(child, child_key) in &branches[key] {
            if !self.attach(child, child_key, keys, totals) {
                return false;
            }
        }
        true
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
    let mut children = vec![Branches::default(); tables.len()];
    for (i, &(parent, a, b)) in edges.iter().enumerate() {
        children[parent][a].push((i + 1, b));
    }
    let plan = Plan { tables, children };
    let keys = Keys::new(tables[0].iter().map(|row| row[group]));
    let mut totals = vec![Totals::UNIT; keys.labels.len()];
    if !plan.attach(0, group, &keys, &mut totals) {
        return Vec::new();
    }
    let mut output: Vec<_> = keys
        .labels
        .into_iter()
        .zip(totals)
        .filter(|(_, value)| value.count != 0)
        .map(|(label, value)| (label, value.count, value.sum))
        .collect();
    output.sort_unstable_by_key(|x| x.0);
    output
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Enumerate the Cartesian product independently of the tree structure.
    fn exhaustive(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let mut out = BTreeMap::new();
        let combinations = tables.iter().map(Vec::len).product::<usize>();
        let mut selected = vec![[0; 4]; tables.len()];
        for mut code in 0..combinations {
            for (slot, rows) in selected.iter_mut().zip(tables) {
                *slot = rows[code % rows.len()];
                code /= rows.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(i, &(p, a, b))| selected[p][a] == selected[i + 1][b])
            {
                let entry = out.entry(selected[0][group]).or_insert((0, 0));
                entry.0 += 1;
                entry.1 += selected
                    .iter()
                    .map(|row| i128::from(row[0]))
                    .product::<i128>();
            }
        }
        out.into_iter()
            .map(|(label, (count, sum))| (label, count, sum))
            .collect()
    }

    #[test]
    fn root_only_and_empty_inputs() {
        let root = vec![
            [i32::MAX, 0, i32::MAX, 0],
            [0, 0, 1, 0],
            [i32::MIN, 0, i32::MIN, 0],
            [i32::MAX, 0, i32::MAX, 0],
        ];
        assert_eq!(
            solve(&[root.clone()], &[], 2),
            vec![
                (i32::MIN, 1, -2147483648),
                (1, 1, 0),
                (i32::MAX, 2, 4294967294),
            ]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
        assert!(solve(&[root, vec![]], &[(0, 2, 3)], 2).is_empty());
    }

    #[test]
    fn dense_holes_and_distinct_extremes() {
        let root = vec![[1, 5, 0, 0], [2, 7, 0, 0]];
        let other = vec![[1, 6, 0, 0], [1, i32::MIN, 0, 0], [2, i32::MAX, 0, 0]];
        assert!(solve(&[root, other], &[(0, 1, 1)], 1).is_empty());
        let row = [i32::MIN, i32::MAX, i32::MIN, 0];
        let tables = vec![vec![row]; 3];
        assert_eq!(
            solve(&tables, &[(0, 2, 2), (1, 1, 1)], 1),
            vec![(i32::MAX, 1, -(1_i128 << 93))]
        );
    }

    #[test]
    fn one_wanted_key_filters_other_leaf_rows() {
        let menu = vec![[-2, -7, 1, 0], [3, -7, 2, 0]];
        let mut offers = vec![[i32::MIN, 0, -7, 1]; 64];
        offers.push([i32::MAX, 0, 8, 1]);
        let third = vec![[1, -7, 0, 0], [2, 8, 0, 0]];
        let tables = [menu, offers, third];
        let edges = [(0, 1, 2), (0, 1, 1)];
        assert_eq!(solve(&tables, &edges, 1), vec![(-7, 128, -(1_i128 << 37))]);
    }

    #[test]
    fn mixed_branches_keep_zero_sums() {
        let tables = vec![
            vec![[2, 9, 1, 4], [2, 9, 1, 4], [-3, -8, 2, 7], [3, 6, 1, 44]],
            vec![[1, 1, 5, 0], [-1, 1, 5, 0], [4, 2, 6, 0]],
            vec![[5, 0, 0, 1], [2, 0, 0, 2], [1, 0, 0, 2]],
            vec![[2, 5, 0, 0], [-1, 6, 0, 0]],
            vec![[2, 0, 4, 0], [-1, 0, 7, 0]],
            vec![[-2, 0, 0, 9], [1, 0, 0, -8]],
        ];
        let edges = [(0, 2, 1), (0, 2, 3), (1, 2, 1), (0, 3, 2), (0, 1, 3)];
        assert_eq!(solve(&tables, &edges, 1), vec![(-8, 2, -36), (9, 4, 0)]);
    }

    #[test]
    fn seeded_tiny_cartesian_products() {
        for seed in 1..=256_u64 {
            let mut state = seed;
            let mut draw = |bound: usize| {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (state >> 32) as usize % bound
            };
            let n = 1 + draw(6);
            let group = 1 + draw(3);
            let palette = if seed % 2 == 0 {
                [i32::MIN, -99, 0, 0, i32::MAX]
            } else {
                [-1, 0, 0, 1, 2]
            };
            let mut tables: Vec<Vec<[i32; 4]>> = Vec::new();
            let mut edges = Vec::new();
            for i in 0..n {
                let mut rows = Vec::new();
                for _ in 0..=draw(4) {
                    rows.push([
                        draw(5) as i32 - 2,
                        palette[draw(5)],
                        palette[draw(5)],
                        palette[draw(5)],
                    ]);
                }
                if i != 0 {
                    let parent = if seed % 4 == 0 { 0 } else { draw(i) };
                    let a = if seed % 5 == 0 { group } else { 1 + draw(3) };
                    let b = 1 + draw(3);
                    edges.push((parent, a, b));
                    if seed % 3 != 0 {
                        rows[0][b] = tables[parent][0][a];
                    }
                }
                if rows.len() > 1 && draw(3) == 0 {
                    rows[1] = rows[0];
                }
                tables.push(rows);
            }
            let expected = exhaustive(&tables, &edges, group);
            assert_eq!(solve(&tables, &edges, group), expected, "seed {seed}");
        }
    }

    #[test]
    fn exact_bound_for_star_and_chain() {
        let mut tables = vec![vec![[1, 4, 4, 7]; 1024]; 12];
        tables[0].fill([-1, 4, 4, 7]);
        let star = vec![(0, 1, 1); 11];
        let chain: Vec<_> = (0..11).map(|p| (p, 2, 1)).collect();
        let count = 1_u128 << 120;
        let weighted = -(1_i128 << 120);
        assert_eq!(solve(&tables, &star, 1), vec![(4, count, weighted)]);
        assert_eq!(solve(&tables, &star, 3), vec![(7, count, weighted)]);
        assert_eq!(solve(&tables, &chain, 3), vec![(7, count, weighted)]);
    }
}
