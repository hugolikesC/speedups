use std::collections::HashMap;

type Row = [i32; 4];
type Edge = (usize, usize, usize);

#[derive(Clone, Copy, Default)]
struct Stats {
    count: u128,
    total: i128,
}

impl Stats {
    fn single(weight: i32) -> Self {
        Self {
            count: 1,
            total: i128::from(weight),
        }
    }

    fn add(&mut self, other: Self) {
        self.count += other.count;
        self.total += other.total;
    }
}

struct Live<'a> {
    row: &'a Row,
    // The parent chose dest. This node can reuse slot for each child.
    dest: u32,
    slot: u32,
    stats: Stats,
}

impl<'a> Live<'a> {
    fn new(row: &'a Row, dest: u32) -> Self {
        Self {
            row,
            dest,
            slot: 0,
            stats: Stats::single(row[0]),
        }
    }
}

enum Index {
    Dense(i32, Vec<Option<u32>>),
    Sparse(HashMap<i32, u32>),
}

impl Index {
    fn find(&self, key: i32) -> Option<u32> {
        match self {
            Self::Dense(base, map) => {
                let offset = usize::try_from(key.checked_sub(*base)?).ok()?;
                map.get(offset).copied().flatten()
            }
            Self::Sparse(map) => map.get(&key).copied(),
        }
    }
}

// Number just the keys that surviving parent rows ask for. A hole in the
// dense range has no slot, even if a child happens to have that key.
fn number(rows: &mut [Live<'_>], col: usize) -> (Index, usize) {
    let mut lo = i32::MAX;
    let mut hi = i32::MIN;
    for r in rows.iter() {
        let key = r.row[col];
        lo = lo.min(key);
        hi = hi.max(key);
    }
    let width = i64::from(hi) - i64::from(lo) + 1;
    let mut index = if width <= 2 * rows.len() as i64 {
        Index::Dense(lo, vec![None; width as usize])
    } else {
        Index::Sparse(HashMap::with_capacity(rows.len()))
    };

    let mut next = 0u32;
    for r in rows {
        let key = r.row[col];
        let id = match &mut index {
            Index::Dense(base, map) => *map[(key - *base) as usize].get_or_insert(next),
            Index::Sparse(map) => *map.entry(key).or_insert(next),
        };
        if id == next {
            next += 1;
        }
        r.slot = id;
    }
    (index, next as usize)
}

fn reduce(node: usize, tables: &[Vec<Row>], children: &[Vec<Edge>], rows: &mut Vec<Live<'_>>) {
    let mut previous = 0;
    let mut demand = None;
    for &(child, a, b) in &children[node] {
        if rows.is_empty() {
            return;
        }
        if previous != a {
            demand = None;
        }
        let (index, size) = demand.get_or_insert_with(|| number(rows, a));
        // Defer allocating the subtotals until any descendant work is done.
        let mut sums;
        if children[child].is_empty() {
            sums = vec![Stats::default(); *size];
            for row in &tables[child] {
                if let Some(id) = index.find(row[b]) {
                    sums[id as usize].add(Stats::single(row[0]));
                }
            }
        } else {
            let mut matched = Vec::with_capacity(tables[child].len());
            for row in &tables[child] {
                if let Some(id) = index.find(row[b]) {
                    matched.push(Live::new(row, id));
                }
            }
            reduce(child, tables, children, &mut matched);
            sums = vec![Stats::default(); *size];
            for r in matched {
                sums[r.dest as usize].add(r.stats);
            }
        }

        let before = rows.len();
        rows.retain_mut(|r| {
            let sub = sums[r.slot as usize];
            if sub.count == 0 {
                return false;
            }
            r.stats.count *= sub.count;
            r.stats.total *= sub.total;
            true
        });
        // Reuse numbering only while the column and surviving rows agree.
        previous = if rows.len() == before { a } else { 0 };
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
    let mut groups = HashMap::<i32, Stats>::new();
    if edges.is_empty() {
        for row in &tables[0] {
            groups
                .entry(row[group])
                .or_default()
                .add(Stats::single(row[0]));
        }
    } else {
        let mut children = vec![Vec::new(); tables.len()];
        for (i, &(parent, a, b)) in edges.iter().enumerate() {
            children[parent].push((i + 1, a, b));
        }
        for list in &mut children {
            list.sort_unstable_by_key(|&(child, a, _)| (tables[child].len(), a));
        }
        let mut root = tables[0].iter().map(|row| Live::new(row, 0)).collect();
        reduce(0, tables, &children, &mut root);
        for r in root {
            groups.entry(r.row[group]).or_default().add(r.stats);
        }
    }
    let mut result: Vec<_> = groups
        .into_iter()
        .map(|(key, stats)| (key, stats.count, stats.total))
        .collect();
    result.sort_unstable_by_key(|r| r.0);
    result
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Decode every choice of row positions before inspecting any constraint.
    fn exhaustive(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let n: usize = tables.iter().map(Vec::len).product();
        let mut chosen = vec![[0; 4]; tables.len()];
        let mut groups = BTreeMap::new();
        for mut code in 0..n {
            for (row, table) in chosen.iter_mut().zip(tables) {
                *row = table[code % table.len()];
                code /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(i, &(p, a, b))| chosen[p][a] == chosen[i + 1][b])
            {
                let stats = groups.entry(chosen[0][group]).or_insert((0u128, 0i128));
                stats.0 += 1;
                stats.1 += chosen
                    .iter()
                    .map(|row| i128::from(row[0]))
                    .product::<i128>();
            }
        }
        groups.into_iter().map(|(k, (n, w))| (k, n, w)).collect()
    }

    #[test]
    fn single_table_and_empty_joins() {
        let t = vec![[2, 1, 1, 12], [2, 1, 1, 12], [0, 2, 1, -7], [-4, 1, 1, 12]];
        assert_eq!(solve(&[t], &[], 3), vec![(-7, 1, 0), (12, 3, 0)]);
        assert!(solve(&[vec![]], &[], 1).is_empty());
        let one = vec![[1, 1, 1, 1]];
        let two = vec![[2, 2, 2, 2]];
        assert!(solve(&[one.clone(), vec![]], &[(0, 1, 1)], 1).is_empty());
        assert!(solve(&[one.clone(), two.clone()], &[(0, 1, 1)], 1).is_empty());
        assert!(solve(&[one.clone(), one, two], &[(0, 1, 2), (1, 2, 3)], 2).is_empty());
    }

    #[test]
    fn repeated_column_and_branch_cancellation() {
        let tables = [
            vec![[2, 1, -2, 0], [2, 1, -2, 0], [-1, 2, 3, 0], [1, 3, 4, 0]],
            vec![[1, 1, 2, 8], [-1, 1, 4, 8], [2, 2, 4, 1]],
            vec![[2, 1, 0, 0], [2, 1, 0, 0], [3, 2, 0, 0], [2, 3, 0, 0]],
            vec![[1, 2, 0, 0], [1, 4, 0, 0], [5, 5, 0, 0]],
            vec![[1, 1, 0, 0], [1, 2, 0, 0], [4, 3, 0, 0], [5, 3, 0, 0]],
        ];
        let edges = [(0, 1, 1), (0, 1, 1), (1, 2, 1), (0, 1, 1)];
        assert_eq!(solve(&tables, &edges, 2), vec![(-2, 8, 0), (3, 1, -6)]);
    }

    #[test]
    fn a_grandchild_filters_only_some_paths() {
        let tables = [
            vec![
                [2, -4, 0, 17],
                [5, -4, 0, 17],
                [-1, 9, 0, -2],
                [7, 10, 0, 63],
            ],
            vec![[3, 1, 0, -4], [-1, 2, 0, -4], [2, 3, 0, 9], [3, 99, 0, 10]],
            vec![[6, 0, 1, 0], [-2, 0, 1, 0], [0, 0, 3, 0], [8, 0, 2, 0]],
        ];
        assert_eq!(
            solve(&tables, &[(0, 1, 3), (1, 1, 2)], 3),
            vec![(-2, 1, 0), (17, 6, 28)]
        );
    }

    #[test]
    fn extreme_keys_weights_and_holes() {
        let (lo, hi) = (i32::MIN, i32::MAX);
        let sparse = [
            vec![[lo, lo, 9, 1], [hi, hi, 9, 1], [0, 0, 9, 1]],
            vec![[lo, 0, lo, 0], [hi, 0, hi, 0], [3, 0, 0, 0]],
        ];
        assert_eq!(
            solve(&sparse, &[(0, 1, 2)], 1),
            vec![
                (lo, 1, 1 << 62),
                (0, 1, 0),
                (hi, 1, (1i128 << 62) - (1i128 << 32) + 1)
            ]
        );
        for base in [lo, hi - 2] {
            let dense = [
                vec![[1, base, 0, 0], [1, base + 2, 0, 0]],
                vec![[3, base + 1, 0, 0], [4, base, 0, 0], [5, !base, 0, 0]],
            ];
            assert_eq!(solve(&dense, &[(0, 1, 1)], 1), vec![(base, 1, 4)]);
        }
    }

    #[test]
    fn tiny_cartesian_comparisons() {
        fn draw(state: &mut u64, modulus: usize) -> usize {
            *state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
            ((*state >> 32) as usize) % modulus
        }
        let keys = [0, -1, 1, i32::MIN, i32::MAX, 2];
        for seed in 0u64..240 {
            let mut state = seed;
            let n = 1 + draw(&mut state, 6);
            let group = 1 + draw(&mut state, 3);
            let palette = 1 + draw(&mut state, keys.len());
            let mut tables: Vec<Vec<[i32; 4]>> = Vec::new();
            let mut edges = Vec::new();
            for i in 0..n {
                let mut rows = Vec::new();
                for _ in 0..1 + draw(&mut state, 4) {
                    let mut row = [draw(&mut state, 5) as i32 - 2, 0, 0, 0];
                    for key in &mut row[1..] {
                        *key = keys[draw(&mut state, palette)];
                    }
                    rows.push(row);
                }
                if i > 0 {
                    let parent = draw(&mut state, i);
                    let a = 1 + draw(&mut state, 3);
                    let b = 1 + draw(&mut state, 3);
                    edges.push((parent, a, b));
                    if seed % 2 == 0 {
                        rows[0][b] = tables[parent][0][a];
                    }
                }
                tables.push(rows);
            }
            if seed % 23 == 0 {
                tables[draw(&mut state, n)].clear();
            }
            assert_eq!(
                solve(&tables, &edges, group),
                exhaustive(&tables, &edges, group),
                "seed {seed}"
            );
        }
    }

    #[test]
    fn huge_fanout_at_absolute_weight_limit() {
        let mut tables = vec![vec![[2, -9, -9, -9]; 512]; 12];
        for row in &mut tables[0] {
            row[0] = -2;
        }
        let edges: Vec<_> = (1..12).map(|i| ((i - 1) / 2, 1, 1)).collect();
        assert_eq!(
            solve(&tables, &edges, 1),
            vec![(-9, 1u128 << 108, -(1i128 << 120))]
        );
    }
}
