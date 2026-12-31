use std::collections::HashMap;

#[derive(Clone, Copy, Default)]
struct Tally {
    count: u128,
    total: i128,
}

impl Tally {
    #[inline]
    fn multiply(&mut self, other: &Tally) {
        self.count *= other.count;
        self.total *= other.total;
    }
}

// A missing key has zero count. A zero weighted sum alone never removes a key.
enum Factor {
    Dense(i32, Vec<Tally>),
    Sparse(HashMap<i32, Tally>),
}

impl Factor {
    fn new(rows: &[[i32; 4]], col: usize) -> Self {
        let mut lo = rows[0][col];
        let mut hi = lo;
        for row in rows {
            lo = lo.min(row[col]);
            hi = hi.max(row[col]);
        }
        let width = i64::from(hi) - i64::from(lo) + 1;
        if width <= 2 * rows.len() as i64 {
            Self::Dense(lo, vec![Tally::default(); width as usize])
        } else {
            Self::Sparse(HashMap::with_capacity(rows.len()))
        }
    }

    #[inline]
    fn add(&mut self, key: i32, part: Tally) {
        let cell = match self {
            Self::Dense(lo, cells) => &mut cells[(i64::from(key) - i64::from(*lo)) as usize],
            Self::Sparse(map) => map.entry(key).or_default(),
        };
        cell.count += part.count;
        cell.total += part.total;
    }

    #[inline]
    fn get(&self, key: i32) -> Option<&Tally> {
        match self {
            Self::Dense(lo, cells) => cells
                .get((i64::from(key) - i64::from(*lo)) as usize)
                .filter(|x| x.count != 0),
            Self::Sparse(map) => map.get(&key),
        }
    }

    fn extent(&self) -> usize {
        match self {
            Self::Dense(_, cells) => cells.len(),
            Self::Sparse(map) => map.len(),
        }
    }

    fn is_empty(&self) -> bool {
        match self {
            Self::Dense(_, cells) => cells.iter().all(|x| x.count == 0),
            Self::Sparse(map) => map.is_empty(),
        }
    }

    // Both factors depend on the same key. Keep only their intersection.
    fn intersect(mut self, mut other: Self) -> Self {
        if let (Self::Dense(a, left), Self::Dense(b, right)) = (&mut self, &mut other) {
            // Start at the higher lower bound. Missing interior keys already
            // have zero in both fields, so the overlapping slices can be zipped.
            if *a < *b {
                std::mem::swap(a, b);
                std::mem::swap(left, right);
            }
            let offset = (i64::from(*a) - i64::from(*b)) as usize;
            let aligned = right.get(offset..).unwrap_or_default();
            left.truncate(aligned.len());
            for (cell, value) in left.iter_mut().zip(aligned) {
                cell.multiply(value);
            }
            return self;
        }
        if self.extent() > other.extent() {
            std::mem::swap(&mut self, &mut other);
        }
        match &mut self {
            Self::Dense(lo, cells) => {
                for (i, cell) in cells.iter_mut().enumerate() {
                    if cell.count != 0 {
                        if let Some(value) = other.get(*lo + i as i32) {
                            cell.multiply(value);
                        } else {
                            *cell = Tally::default();
                        }
                    }
                }
            }
            Self::Sparse(map) => map.retain(|&key, cell| {
                if let Some(value) = other.get(key) {
                    cell.multiply(value);
                    true
                } else {
                    false
                }
            }),
        }
        self
    }

    fn answers(self) -> Vec<(i32, u128, i128)> {
        match self {
            Self::Dense(lo, cells) => cells
                .into_iter()
                .enumerate()
                .filter(|(_, x)| x.count != 0)
                .map(|(i, x)| (lo + i as i32, x.count, x.total))
                .collect(),
            Self::Sparse(map) => {
                let mut result: Vec<_> = map
                    .into_iter()
                    .map(|(key, x)| (key, x.count, x.total))
                    .collect();
                result.sort_unstable_by_key(|x| x.0);
                result
            }
        }
    }
}

// The outgoing key occupies one of the three columns, leaving at most two
// independent lookups per row. Empty and single lookup loops specialize too.
fn project<const N: usize>(rows: &[[i32; 4]], key: usize, inputs: [(usize, &Factor); N]) -> Factor {
    let mut result = Factor::new(rows, key);
    if N == 0 {
        if let Factor::Dense(_, cells) = &mut result {
            if cells.len() == 1 {
                cells[0].count = rows.len() as u128;
                cells[0].total = rows.iter().map(|r| i128::from(r[0])).sum();
                return result;
            }
        }
    }
    'row: for row in rows {
        let mut part = Tally {
            count: 1,
            total: i128::from(row[0]),
        };
        for &(col, input) in &inputs {
            let Some(value) = input.get(row[col]) else {
                continue 'row;
            };
            part.multiply(value);
        }
        result.add(row[key], part);
    }
    result
}

pub fn solve(
    tables: &[Vec<[i32; 4]>],
    edges: &[(usize, usize, usize)],
    group: usize,
) -> Vec<(i32, u128, i128)> {
    if tables.iter().any(Vec::is_empty) {
        return Vec::new();
    }
    let mut pending: Vec<[Option<Factor>; 4]> =
        (0..tables.len()).map(|_| Default::default()).collect();
    for (i, rows) in tables.iter().enumerate().rev() {
        let mut factors = pending.pop().unwrap();
        let key = if i == 0 { group } else { edges[i - 1].2 };
        // Every row with this outgoing key has the same delayed multiplier.
        let delayed = factors[key].take();
        let mut inputs = factors
            .iter()
            .enumerate()
            .filter_map(|(col, x)| x.as_ref().map(|factor| (col, factor)));
        let mut result = match (inputs.next(), inputs.next()) {
            (Some(a), Some(b)) => project(rows, key, [a, b]),
            (Some(a), None) => project(rows, key, [a]),
            _ => project(rows, key, []),
        };
        if let Some(same_key) = delayed {
            result = result.intersect(same_key);
        }
        if result.is_empty() {
            return Vec::new();
        }
        if i == 0 {
            return result.answers();
        }
        let (parent, column, _) = edges[i - 1];
        let slot = &mut pending[parent][column];
        if let Some(sibling) = slot.take() {
            result = result.intersect(sibling);
            if result.is_empty() {
                return Vec::new();
            }
        }
        *slot = Some(result);
    }
    Vec::new()
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Mixed-radix enumeration of complete tuples, used only on tiny inputs.
    fn exhaustive(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let mut totals = BTreeMap::new();
        let mut chosen = vec![[0; 4]; tables.len()];
        let size: usize = tables.iter().map(Vec::len).product();
        for mut code in 0..size {
            for (dest, table) in chosen.iter_mut().zip(tables) {
                *dest = table[code % table.len()];
                code /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(i, &(p, a, b))| chosen[p][a] == chosen[i + 1][b])
            {
                let answer = totals.entry(chosen[0][group]).or_insert((0u128, 0i128));
                answer.0 += 1;
                answer.1 += chosen.iter().map(|r| i128::from(r[0])).product::<i128>();
            }
        }
        totals.into_iter().map(|(k, (c, s))| (k, c, s)).collect()
    }

    #[test]
    fn single_table() {
        let rows = vec![
            [4, i32::MAX, 1, 0],
            [i32::MIN, i32::MIN, 2, 0],
            [0, 0, 0, 0],
            [4, i32::MAX, 1, 0],
            [i32::MAX, i32::MIN, 3, 0],
        ];
        assert_eq!(
            solve(&[rows], &[], 1),
            vec![(i32::MIN, 2, -1), (0, 1, 0), (i32::MAX, 2, 8)]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
    }

    #[test]
    fn branching_with_shared_keys_and_cancellation() {
        let tables = vec![
            vec![
                [2, 10, 41, -1],
                [2, 10, 41, -1],
                [4, 10, 42, 5],
                [5, 11, 41, 5],
                [4, 12, 42, -1],
            ],
            vec![[2, 0, 10, 9], [-1, 0, 10, 9], [3, 0, 11, 9]],
            vec![[3, 0, 0, 10], [4, 0, 0, 10], [9, 0, 0, 12]],
            vec![[2, 9, 0, 0], [1, 9, 0, 0]],
            vec![[-2, 41, 0, 0], [3, 42, 0, 0]],
            vec![[1, 0, -1, 0], [-1, 0, 5, 0], [1, 0, 5, 0]],
        ];
        let edges = [(0, 1, 2), (0, 1, 3), (1, 3, 1), (0, 2, 1), (0, 3, 2)];
        assert_eq!(solve(&tables, &edges, 3), vec![(-1, 16, -168), (5, 16, 0)]);
        assert_eq!(solve(&tables, &edges, 1), vec![(10, 32, -168)]);
    }

    #[test]
    fn no_complete_choice() {
        let mut tables = vec![
            vec![[1, 1, 2, 1], [1, 2, 1, 2]],
            vec![[1, 1, 0, 1]],
            vec![[1, 2, 0, 2]],
        ];
        let edges = [(0, 1, 1), (0, 1, 1)];
        assert!(solve(&tables, &edges, 3).is_empty());
        tables[2].clear();
        assert!(solve(&tables, &edges, 3).is_empty());
    }

    #[test]
    fn offset_siblings_with_an_interior_hole() {
        let mut tables = vec![
            vec![
                [1, 5, 0, -1],
                [2, 6, 0, -1],
                [4, 7, 0, -1],
                [8, 8, 0, -1],
                [16, 9, 0, -1],
            ],
            vec![[1, 4, 0, 0], [0, 6, 0, 0], [2, 8, 0, 0]],
            vec![[3, 6, 0, 0], [4, 7, 0, 0], [5, 8, 0, 0], [5, 9, 0, 0]],
        ];
        let edges = [(0, 1, 1), (0, 1, 1)];
        for _ in 0..2 {
            assert_eq!(solve(&tables, &edges, 1), vec![(6, 1, 0), (8, 1, 80)]);
            assert_eq!(solve(&tables, &edges, 3), vec![(-1, 2, 80)]);
            tables.swap(1, 2);
        }
        tables[1] = vec![[1, i32::MIN, 0, 0]];
        tables[2] = vec![[1, i32::MAX, 0, 0]];
        assert!(solve(&tables, &edges, 1).is_empty());
    }

    #[test]
    fn endpoint_keys_and_large_signed_products() {
        let lo = i32::MIN;
        let hi = i32::MAX;
        let tables = vec![
            vec![[lo, hi, lo, 0], [1, hi - 1, hi, 0], [1, lo, lo + 1, 0]],
            vec![[lo, hi, 0, 0], [1, hi - 1, 0, 0]],
            vec![[lo, hi, 0, 0], [-2, hi - 1, 0, 0]],
        ];
        assert_eq!(
            solve(&tables, &[(0, 1, 1), (1, 1, 1)], 2),
            vec![(lo, 1, -(1i128 << 93)), (hi, 1, -2)]
        );
    }

    #[test]
    fn seeded_tiny_comparisons() {
        for seed in 0..128u64 {
            let mut state = seed + 1;
            let mut draw = |bound: usize| {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                (state >> 32) as usize % bound
            };
            let keys = match seed % 4 {
                0 => [i32::MIN, -1, i32::MAX],
                1 => [i32::MAX - 2, i32::MAX - 1, i32::MAX],
                2 => [i32::MIN, i32::MIN + 1, i32::MIN + 2],
                _ => [-1, 0, 1],
            };
            let mut tables = Vec::new();
            let mut edges = Vec::new();
            for node in 0..1 + draw(6) {
                if node != 0 {
                    edges.push((draw(node), 1 + draw(3), 1 + draw(3)));
                }
                let mut rows = Vec::new();
                for i in 0..1 + draw(4) {
                    let mut row = [draw(7) as i32 - 3, keys[1], keys[1], keys[1]];
                    if i != 0 || seed % 3 == 0 {
                        for k in &mut row[1..] {
                            *k = keys[draw(3)];
                        }
                    }
                    if i > 0 && draw(5) == 0 {
                        row = rows[0];
                    }
                    rows.push(row);
                }
                tables.push(rows);
            }
            for group in 1..=3 {
                assert_eq!(
                    solve(&tables, &edges, group),
                    exhaustive(&tables, &edges, group),
                    "seed {seed} group {group}"
                );
            }
        }
    }

    #[test]
    fn exact_limit_without_enumeration() {
        let mut tables = vec![vec![[1, 7, -1, -1]; 1024]; 12];
        for row in &mut tables[6] {
            row[0] = -1;
        }
        let edges = [(0, 2, 3); 11];
        assert_eq!(
            solve(&tables, &edges, 2),
            vec![(-1, 1u128 << 120, -(1i128 << 120))]
        );
        for row in &mut tables[6][..512] {
            row[0] = 1;
        }
        assert_eq!(solve(&tables, &edges, 2), vec![(-1, 1u128 << 120, 0)]);
    }
}
