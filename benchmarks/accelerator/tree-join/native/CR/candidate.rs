// Exact tree joins with shared key directories and a checked positional shortcut.
use std::collections::HashMap;

type Row = [i32; 4];
type Edge = (usize, usize, usize);
type Answer = Vec<(i32, u128, i128)>;

#[derive(Clone, Copy, Default)]
struct Stats {
    count: u128,
    sum: i128,
}

impl Stats {
    #[inline]
    fn add(&mut self, term: Self) {
        self.count += term.count;
        self.sum += term.sum;
    }

    #[inline]
    fn join(self, other: Self) -> Self {
        Self {
            count: self.count * other.count,
            sum: self.sum * other.sum,
        }
    }
}

// All factors of an equality use the same slots. Even with holes, a
// range directory needs at most two slots per row of its source table.
enum Keys {
    Range { low: i32, width: usize },
    Sparse(HashMap<i32, usize>),
}

impl Keys {
    fn new(rows: &[Row], column: usize) -> Self {
        let mut low = rows[0][column];
        let mut high = low;
        for row in rows {
            low = low.min(row[column]);
            high = high.max(row[column]);
        }
        let width = i64::from(high) - i64::from(low) + 1;
        if width <= 2 * rows.len() as i64 {
            Self::Range {
                low,
                width: width as usize,
            }
        } else {
            let mut slots = HashMap::with_capacity(rows.len());
            for row in rows {
                let next = slots.len();
                slots.entry(row[column]).or_insert(next);
            }
            Self::Sparse(slots)
        }
    }

    fn len(&self) -> usize {
        match self {
            Self::Range { width, .. } => *width,
            Self::Sparse(slots) => slots.len(),
        }
    }

    #[inline]
    fn slot(&self, key: i32) -> Option<usize> {
        match self {
            Self::Range { low, width } => {
                let i = usize::try_from(i64::from(key) - i64::from(*low)).ok()?;
                (i < *width).then_some(i)
            }
            Self::Sparse(slots) => slots.get(&key).copied(),
        }
    }

    fn finish(self, cells: &[Stats]) -> Answer {
        let mut result = Vec::new();
        let mut emit = |key, value: Stats| {
            if value.count != 0 {
                result.push((key, value.count, value.sum));
            }
        };
        match self {
            Self::Range { low, .. } => {
                for (i, &value) in cells.iter().enumerate() {
                    emit((i64::from(low) + i as i64) as i32, value);
                }
            }
            Self::Sparse(slots) => {
                for (key, i) in slots {
                    emit(key, cells[i]);
                }
                result.sort_unstable_by_key(|entry| entry.0);
            }
        }
        result
    }
}

struct Tree<'a> {
    tables: &'a [Vec<Row>],
    edges: &'a [Edge],
}

struct Factor {
    column: usize,
    keys: Keys,
    cells: Vec<Stats>,
}

impl Factor {
    #[inline]
    fn get(&self, row: &Row) -> Stats {
        match self.keys.slot(row[self.column]) {
            Some(i) => self.cells[i],
            None => Stats::default(),
        }
    }
}

impl Tree<'_> {
    // Equal lengths and pairwise equality alone would be wrong for duplicate
    // keys. Strict order in either direction proves each match is unique.
    fn aligned(&self) -> bool {
        let n = self.tables[0].len();
        if self.edges.is_empty() || self.tables.iter().any(|t| t.len() != n) {
            return false;
        }
        for (i, &(parent, a, b)) in self.edges.iter().enumerate() {
            let child = &self.tables[i + 1];
            let ascending = child[0][b] < child[n - 1][b];
            let mut previous = child[0][b];
            if self.tables[parent][0][a] != previous {
                return false;
            }
            for (left, right) in self.tables[parent][1..].iter().zip(&child[1..]) {
                let next = right[b];
                let ordered = if ascending {
                    previous < next
                } else {
                    previous > next
                };
                if left[a] != next || !ordered {
                    return false;
                }
                previous = next;
            }
        }
        true
    }

    fn children(&self, node: usize, column: usize) -> impl Iterator<Item = (usize, usize)> + '_ {
        self.edges
            .iter()
            .enumerate()
            .filter_map(move |(i, &(p, a, b))| (p == node && a == column).then_some((i + 1, b)))
    }

    // Every complete match needs this key in every table tied to it
    // through equalities. The smallest such table bounds the directory.
    fn directory(&self, node: usize, column: usize) -> Keys {
        let mut linked = [0; 12];
        linked[node] = column;
        let mut source = node;
        for (i, &(parent, a, b)) in self.edges.iter().enumerate().skip(node) {
            if linked[parent] == a {
                let child = i + 1;
                linked[child] = b;
                if self.tables[child].len() < self.tables[source].len() {
                    source = child;
                }
            }
        }
        Keys::new(&self.tables[source], linked[source])
    }

    fn aligned_answer(&self, group: usize) -> Answer {
        let root = &self.tables[0];
        let mut weights: Vec<i128> = root.iter().map(|r| i128::from(r[0])).collect();
        for table in &self.tables[1..] {
            for (w, row) in weights.iter_mut().zip(table) {
                *w *= i128::from(row[0]);
            }
        }
        let rows = root.iter().zip(weights);
        if self.edges.iter().any(|&(p, a, _)| p == 0 && a == group) {
            // Alignment proved this column is already strictly ordered.
            let mut answer: Answer = rows.map(|(r, w)| (r[group], 1, w)).collect();
            if root[0][group] > root[root.len() - 1][group] {
                answer.reverse();
            }
            return answer;
        }
        let keys = Keys::new(root, group);
        let mut cells = vec![Stats::default(); keys.len()];
        for (row, sum) in rows {
            let i = keys.slot(row[group]).unwrap();
            cells[i].add(Stats { count: 1, sum });
        }
        keys.finish(&cells)
    }

    // A star on one field reuses the same directory and one scratch vector
    // across every spoke. The first table is already present in cells.
    fn multiply_children(
        &self,
        node: usize,
        column: usize,
        first: usize,
        keys: &Keys,
        cells: &mut [Stats],
    ) {
        let mut scratch = Vec::new();
        for (child, b) in self.children(node, column) {
            if child == first {
                continue;
            }
            if scratch.is_empty() {
                scratch.resize(cells.len(), Stats::default());
            } else {
                scratch.fill(Stats::default());
            }
            self.reduce(child, b, keys, &mut scratch);
            let mut alive = false;
            for (v, &w) in cells.iter_mut().zip(&scratch) {
                *v = v.join(w);
                alive |= v.count != 0;
            }
            if !alive {
                break;
            }
        }
    }

    // For children joined on a field different from the upward key, start
    // with the shortest child. A key absent from it can never qualify.
    fn factor(&self, node: usize, column: usize) -> Option<Factor> {
        let (first, b) = self
            .children(node, column)
            .min_by_key(|&(c, _)| self.tables[c].len())?;
        let keys = self.directory(node, column);
        let mut cells = vec![Stats::default(); keys.len()];
        self.reduce(first, b, &keys, &mut cells);
        self.multiply_children(node, column, first, &keys, &mut cells);
        Some(Factor {
            column,
            keys,
            cells,
        })
    }

    // Only two fields besides the output field are available. Sum over
    // alternatives before multiplying any branches on the output field.
    fn reduce(&self, node: usize, column: usize, keys: &Keys, cells: &mut [Stats]) {
        {
            let mut sides = (1..=3)
                .filter(|&k| k != column)
                .filter_map(|k| self.factor(node, k));
            let first = sides.next();
            let second = sides.next();
            for row in &self.tables[node] {
                let Some(i) = keys.slot(row[column]) else {
                    continue;
                };
                let mut term = Stats {
                    count: 1,
                    sum: i128::from(row[0]),
                };
                if let Some(f) = &first {
                    term = term.join(f.get(row));
                    if term.count == 0 {
                        continue;
                    }
                }
                if let Some(f) = &second {
                    term = term.join(f.get(row));
                }
                cells[i].add(term);
            }
        }
        self.multiply_children(node, column, node, keys, cells);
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
    let tree = Tree { tables, edges };
    if tree.aligned() {
        return tree.aligned_answer(group);
    }
    let keys = tree.directory(0, group);
    let mut cells = vec![Stats::default(); keys.len()];
    tree.reduce(0, group, &keys, &mut cells);
    keys.finish(&cells)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;

    // Enumerate raw row positions with a mixed-radix counter. Only tiny
    // test data reaches this code. No grouping or pruning before selection.
    fn exhaustive(tables: &[Vec<Row>], edges: &[Edge], group: usize) -> Answer {
        let mut result = BTreeMap::new();
        let choices: usize = tables.iter().map(Vec::len).product();
        for mut ordinal in 0..choices {
            let mut selected = Vec::new();
            for table in tables {
                selected.push(table[ordinal % table.len()]);
                ordinal /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(i, &(p, a, b))| selected[p][a] == selected[i + 1][b])
            {
                let value: i128 = selected.iter().map(|r| i128::from(r[0])).product();
                let entry = result.entry(selected[0][group]).or_insert((0u128, 0i128));
                entry.0 += 1;
                entry.1 += value;
            }
        }
        result.into_iter().map(|(k, (n, w))| (k, n, w)).collect()
    }

    #[test]
    fn single_table_and_empty_inputs() {
        let root = vec![
            [i32::MIN, 0, 0, i32::MAX],
            [0, 0, 0, -7],
            [3, 0, 0, i32::MIN],
            [-3, 0, 0, i32::MIN],
        ];
        assert_eq!(
            solve(&[root.clone()], &[], 3),
            vec![
                (i32::MIN, 2, 0),
                (-7, 1, 0),
                (i32::MAX, 1, i128::from(i32::MIN))
            ]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
        assert!(solve(&[root, vec![], vec![[1; 4]]], &[(0, 1, 2), (1, 2, 1)], 3).is_empty());
    }

    #[test]
    fn shared_keys_and_cancellation() {
        let tables = [
            vec![
                [2, -8, 1, 4],
                [3, -8, 1, 4],
                [1, 11, 1, 5],
                [7, 12, 2, 4],
                [-9, 13, 1, 9],
            ],
            vec![[-2, 1, 42, 0], [-2, 1, 42, 0], [5, 2, 11, 0]],
            vec![[3, 0, 1, 0], [-1, 0, 1, 0], [1, 0, 2, 0]],
            vec![[1, 0, 0, 4], [2, 0, 0, 5], [-2, 0, 0, 5]],
            vec![[2, 42, 0, 0]],
            vec![[2, -8, 0, 0], [-1, 11, 0, 0]],
        ];
        let edges = [(0, 2, 1), (0, 2, 2), (0, 3, 3), (1, 2, 1), (0, 1, 1)];
        assert_eq!(solve(&tables, &edges, 1), vec![(-8, 8, -160), (11, 8, 0)]);
    }

    #[test]
    fn strict_alignment_and_permutations() {
        let mut tables = [
            vec![[-2, 7, i32::MIN, 1], [0, 7, 0, 1], [3, -1, i32::MAX, 1]],
            vec![[3, i32::MIN, 40, 0], [4, 0, 30, 0], [-2, i32::MAX, 20, 0]],
            vec![[5, 40, 0, 0], [7, 30, 0, 0], [-6, 20, 0, 0]],
        ];
        let edges = [(0, 2, 1), (1, 2, 1)];
        let want = vec![(-1, 1, 36), (7, 2, -30)];
        assert!(Tree {
            tables: &tables,
            edges: &edges
        }
        .aligned());
        assert_eq!(solve(&tables, &edges, 1), want);
        tables[1].swap(0, 2);
        assert!(!Tree {
            tables: &tables,
            edges: &edges
        }
        .aligned());
        assert_eq!(solve(&tables, &edges, 1), want);

        let tied = [
            vec![[1, 1, 0, 0], [2, 1, 0, 0], [3, 2, 0, 0]],
            vec![[2, 1, 0, 0], [3, 1, 0, 0], [0, 2, 0, 0]],
        ];
        assert_eq!(solve(&tied, &[(0, 1, 1)], 1), vec![(1, 4, 15), (2, 1, 0)]);
    }

    #[test]
    fn descending_group_and_small_transitive_domain() {
        let left = vec![[3, i32::MAX, 1, 0], [1, 8, 2, 0], [-1, i32::MIN, 3, 0]];
        let right = vec![[4, 0, i32::MAX, 0], [2, 0, 8, 0], [0, 0, i32::MIN, 0]];
        let mut tables = vec![left, right];
        assert_eq!(
            solve(&tables, &[(0, 1, 2)], 1),
            vec![(i32::MIN, 1, 0), (8, 1, 2), (i32::MAX, 1, 12)]
        );
        tables.push(vec![[5, 0, 0, 8]]);
        let edges = [(0, 1, 2), (1, 2, 3)];
        let tree = Tree {
            tables: &tables,
            edges: &edges,
        };
        assert_eq!(tree.directory(0, 1).len(), 1);
        assert_eq!(solve(&tables, &edges, 1), vec![(8, 1, 10)]);
        assert_eq!(solve(&tables, &edges, 2), vec![(2, 1, 10)]);
    }

    #[test]
    fn dense_holes_and_outside_keys() {
        let high = i32::MAX;
        let tables = [
            vec![[2, high - 2, 0, 0], [2, high, 0, 0]],
            vec![
                [3, high - 1, 0, 0],
                [1, i32::MIN, 0, 0],
                [5, high - 3, 0, 0],
            ],
        ];
        assert!(solve(&tables, &[(0, 1, 1)], 1).is_empty());
        let tables = [
            vec![[2, i32::MIN, 0, 0], [3, i32::MIN + 2, 0, 0]],
            vec![[4, i32::MIN + 2, 0, 0], [1, high, 0, 0]],
        ];
        assert_eq!(solve(&tables, &[(0, 1, 1)], 1), vec![(i32::MIN + 2, 1, 12)]);
    }

    #[test]
    fn signed_products_and_huge_fanout() {
        let tables = vec![vec![[i32::MIN, 8, 8, 8]]; 3];
        assert_eq!(
            solve(&tables, &[(0, 1, 2), (1, 3, 1)], 2),
            vec![(8, 1, -(1i128 << 93))]
        );

        // 1024^12 choices. Every product is -1.
        let mut tables = vec![vec![[1, -4, -4, -4]; 1024]; 12];
        for row in &mut tables[7] {
            row[0] = -1;
        }
        let expected = vec![(-4, 1u128 << 120, -(1i128 << 120))];
        let star = vec![(0, 2, 3); 11];
        let path: Vec<Edge> = (0..11).map(|i| (i, 1, 3)).collect();
        assert_eq!(solve(&tables, &star, 2), expected);
        assert_eq!(solve(&tables, &star, 1), expected);
        assert_eq!(solve(&tables, &path, 3), expected);
    }

    struct Draw(u64);

    impl Draw {
        fn next(&mut self, bound: usize) -> usize {
            self.0 = self
                .0
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (self.0 >> 32) as usize % bound
        }

        fn key(&mut self) -> i32 {
            match self.next(8) {
                0 => i32::MIN,
                1 => i32::MAX,
                i => (i % 3) as i32 - 1,
            }
        }
    }

    #[test]
    fn compare_seeded_trees() {
        for seed in 0..256 {
            let mut draw = Draw(seed);
            let count = 1 + draw.next(6);
            let group = 1 + draw.next(3);
            let mut tables: Vec<Vec<Row>> = Vec::new();
            let mut edges = Vec::new();
            for c in 0..count {
                let mut rows = Vec::new();
                for _ in 0..1 + draw.next(3) {
                    let row = if !rows.is_empty() && draw.next(5) == 0 {
                        rows[0]
                    } else {
                        [draw.next(7) as i32 - 3, draw.key(), draw.key(), draw.key()]
                    };
                    rows.push(row);
                }
                if c != 0 {
                    let parent = match seed % 3 {
                        0 => 0,
                        1 => c - 1,
                        _ => draw.next(c),
                    };
                    let a = 1 + draw.next(3);
                    let b = 1 + draw.next(3);
                    edges.push((parent, a, b));
                    // Seed a complete match in half the cases.
                    if seed % 2 == 0 {
                        rows[0][b] = tables[parent][0][a];
                    }
                }
                tables.push(rows);
            }
            if seed % 19 == 0 {
                tables[draw.next(count)].clear();
            }
            assert_eq!(
                solve(&tables, &edges, group),
                exhaustive(&tables, &edges, group),
                "seed {seed}, tables {tables:?}, edges {edges:?}, group {group}"
            );
        }
    }
}
