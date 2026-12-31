use std::collections::HashMap;

type Row = [i32; 4];
type Stat = (u128, i128);
const EMPTY: Stat = (0, 0);
const CELL_LIMIT: usize = 65_536;

enum Index {
    Dense(i32, Vec<Stat>),
    Sparse(HashMap<i32, Stat>),
}

impl Index {
    #[inline]
    fn get(&self, key: i32) -> Stat {
        match self {
            Self::Dense(low, cells) => {
                // A key below low wraps past every valid offset, even at i32::MIN.
                let offset = key.wrapping_sub(*low) as u32 as usize;
                cells.get(offset).copied().unwrap_or(EMPTY)
            }
            Self::Sparse(map) => map.get(&key).copied().unwrap_or(EMPTY),
        }
    }

    fn sorted(self) -> Vec<(i32, u128, i128)> {
        match self {
            Self::Dense(low, cells) => {
                let mut out = Vec::with_capacity(cells.len());
                for (offset, (count, total)) in cells.into_iter().enumerate() {
                    if count != 0 {
                        out.push((low + offset as i32, count, total));
                    }
                }
                out
            }
            Self::Sparse(map) => {
                let mut out: Vec<_> = map.into_iter().map(|(k, (n, s))| (k, n, s)).collect();
                out.sort_unstable_by_key(|x| x.0);
                out
            }
        }
    }
}

// Return early on widely separated keys. Widen before subtracting signed extrema.
fn dense_range(rows: &[Row], by: usize) -> Option<(i32, usize)> {
    let limit = rows.len().saturating_mul(2).min(CELL_LIMIT) as i64;
    let (mut lo, mut hi) = (i32::MAX, i32::MIN);
    for row in rows {
        lo = lo.min(row[by]);
        hi = hi.max(row[by]);
        if i64::from(hi) - i64::from(lo) >= limit {
            return None;
        }
    }
    Some((lo, (hi - lo) as usize + 1))
}

#[inline]
fn add(cell: &mut Stat, value: Stat) {
    cell.0 += value.0;
    cell.1 += value.1;
}

// Each row chooses child subtrees independently. Only a zero count proves absence.
fn visit(rows: &[Row], by: usize, children: &[(usize, Index)], mut emit: impl FnMut(i32, Stat)) {
    let Some(((col, first), rest)) = children.split_first() else {
        for row in rows {
            emit(row[by], (1, i128::from(row[0])));
        }
        return;
    };
    'rows: for row in rows {
        let (mut count, mut total) = first.get(row[*col]);
        if count == 0 {
            continue;
        }
        total *= i128::from(row[0]);
        for (column, index) in rest {
            let (n, s) = index.get(row[*column]);
            if n == 0 {
                continue 'rows;
            }
            count *= n;
            total *= s;
        }
        emit(row[by], (count, total));
    }
}

fn summarize(rows: &[Row], by: usize, children: &mut [(usize, Index)]) -> Option<Index> {
    let Some((low, width)) = dense_range(rows, by) else {
        let mut map = HashMap::with_capacity(rows.len());
        visit(rows, by, children, |key, stat| {
            add(map.entry(key).or_default(), stat)
        });
        return (!map.is_empty()).then_some(Index::Sparse(map));
    };

    // Factors keyed by the outgoing column are constant within each bin.
    // Defer them only when the extra bin traversal visits at most half as many slots.
    let mut cut = children.len();
    if width <= rows.len() / 2 {
        for i in (0..children.len()).rev() {
            if children[i].0 == by {
                cut -= 1;
                children.swap(i, cut);
            }
        }
    }
    let (per_row, per_key) = children.split_at(cut);
    let mut cells = vec![EMPTY; width];
    let mut found = false;
    visit(rows, by, per_row, |key, stat| {
        add(&mut cells[(key - low) as usize], stat);
        found = true;
    });
    if found && !per_key.is_empty() {
        found = false;
        for (offset, stat) in cells.iter_mut().enumerate() {
            if stat.0 == 0 {
                continue;
            }
            let key = low + offset as i32;
            for (_, child) in per_key {
                let (n, s) = child.get(key);
                if n == 0 {
                    *stat = EMPTY;
                    break;
                }
                stat.0 *= n;
                stat.1 *= s;
            }
            found |= stat.0 != 0;
        }
    }
    found.then_some(Index::Dense(low, cells))
}

pub fn solve(
    tables: &[Vec<[i32; 4]>],
    edges: &[(usize, usize, usize)],
    group: usize,
) -> Vec<(i32, u128, i128)> {
    if tables.iter().any(Vec::is_empty) {
        return Vec::new();
    }
    let mut pending: Vec<Vec<(usize, Index)>> = (0..tables.len()).map(|_| Vec::new()).collect();
    // Every parent precedes its children. Release their maps once folded.
    for child in (1..tables.len()).rev() {
        let (parent, a, b) = edges[child - 1];
        let mut children = std::mem::take(&mut pending[child]);
        let Some(index) = summarize(&tables[child], b, &mut children) else {
            return Vec::new();
        };
        pending[parent].push((a, index));
    }
    summarize(&tables[0], group, &mut pending[0]).map_or_else(Vec::new, Index::sorted)
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Decode a mixed-radix row number, then check all edges on the full choice.
    fn enumerate(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let mut out = BTreeMap::new();
        let mut rows = vec![[0; 4]; tables.len()];
        let choices = tables.iter().map(Vec::len).product::<usize>();
        for mut id in 0..choices {
            for (slot, table) in rows.iter_mut().zip(tables) {
                *slot = table[id % table.len()];
                id /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(i, &(p, a, b))| rows[p][a] == rows[i + 1][b])
            {
                let stat = out.entry(rows[0][group]).or_insert((0, 0));
                stat.0 += 1;
                stat.1 += rows.iter().map(|r| i128::from(r[0])).product::<i128>();
            }
        }
        out.into_iter().map(|(k, (n, s))| (k, n, s)).collect()
    }

    #[test]
    fn isolated_rows_and_empty_results() {
        let table = vec![
            [2, i32::MAX, 0, 0],
            [2, i32::MAX, 0, 0],
            [-4, i32::MAX, 0, 0],
            [-3, 0, 0, 0],
            [0, i32::MIN, 0, 0],
        ];
        assert_eq!(
            solve(&[table], &[], 1),
            vec![(i32::MIN, 1, 0), (0, 1, -3), (i32::MAX, 3, 0)]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
        let r = [1, 0, 1, 2];
        assert!(solve(&[vec![r], vec![]], &[(0, 1, 1)], 2).is_empty());
        assert!(solve(&[vec![r], vec![r], vec![r]], &[(0, 1, 1), (1, 2, 3)], 2).is_empty());
    }

    #[test]
    fn dense_branch_with_two_shared_factors() {
        let tables = vec![
            vec![
                [2, -1, 7, 0],
                [-1, -1, 7, 0],
                [3, 0, 7, 0],
                [3, 0, 7, 0],
                [4, 1, 7, 0],
                [-9, 1, 8, 0],
            ],
            vec![[2, 5, -1, 0], [-2, 5, -1, 0], [3, 6, 0, 0], [8, 7, 1, 0]],
            vec![[4, 0, 0, 7], [1, 0, 0, 7]],
            vec![[1, 5, 0, 0], [1, 5, 0, 0], [-1, 6, 0, 0]],
            vec![[1, -1, 0, 0], [1, 0, 0, 0], [1, 1, 0, 0]],
        ];
        let edges = [(0, 1, 2), (0, 2, 3), (1, 1, 1), (0, 1, 1)];
        let expected = vec![(-1, 16, 0), (0, 4, -90)];
        assert_eq!(enumerate(&tables, &edges, 1), expected);
        assert_eq!(solve(&tables, &edges, 1), expected);
    }

    #[test]
    fn extreme_offsets_and_products() {
        let (lo, hi) = (i32::MIN, i32::MAX);
        let tables = vec![
            vec![[lo, hi, 0, -5], [1, lo, 0, 7], [1, hi - 1, 0, 4]],
            vec![[lo, hi, 0, 0], [0, hi - 1, 0, 0]],
            vec![[lo, hi, 0, 0], [0, lo, 0, 0], [1, hi - 1, 0, 0]],
        ];
        assert_eq!(
            solve(&tables, &[(0, 1, 1), (0, 1, 1)], 3),
            vec![(-5, 1, -(1_i128 << 93)), (4, 1, 0)]
        );
        for (a, b) in [(lo, hi), (hi, lo)] {
            assert!(solve(
                &[vec![[1, a, 0, 0]; 4], vec![[1, b, 0, 0]]],
                &[(0, 1, 1)],
                1
            )
            .is_empty());
        }
    }

    #[test]
    fn sparse_cutover_and_unmatched_hole() {
        let low = i32::MIN;
        for gap in [3, 4] {
            let high = low + gap;
            let child = vec![[2, low, 0, 0], [-1, high, 0, 0]];
            assert_eq!(
                super::dense_range(&child, 1),
                (gap == 3).then_some((low, 4))
            );
            let parent = vec![
                [1, low, 0, 0],
                [1, low + 1, 0, 0],
                [0, high, 0, 0],
                [2, high, 0, 0],
            ];
            assert_eq!(
                solve(&[parent, child], &[(0, 1, 1)], 1),
                vec![(low, 1, 2), (high, 2, -2)]
            );
        }
    }

    #[test]
    fn seeded_tiny_products() {
        for seed in 0_u64..192 {
            let mut state = seed;
            let mut pick = |bound: usize| {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (state >> 32) as usize % bound
            };
            let domain: &[i32] = match seed % 4 {
                0 => &[0],
                1 => &[-2, -1, 0, 1],
                2 => &[i32::MIN, i32::MAX],
                _ => &[i32::MAX - 2, i32::MAX - 1, i32::MAX],
            };
            let n = 1 + pick(6);
            let mut edges = Vec::new();
            let mut tables = Vec::new();
            for i in 0..n {
                if i != 0 {
                    edges.push((pick(i), 1 + pick(3), 1 + pick(3)));
                }
                let mut rows = Vec::new();
                for _ in 0..1 + pick(3) {
                    let mut row = [pick(7) as i32 - 3, 0, 0, 0];
                    for key in &mut row[1..] {
                        *key = domain[pick(domain.len())];
                    }
                    rows.push(row);
                }
                tables.push(rows);
            }
            let group = 1 + pick(3);
            assert_eq!(
                solve(&tables, &edges, group),
                enumerate(&tables, &edges, group),
                "seed {seed}"
            );
        }
    }

    #[test]
    fn exact_fanout_at_the_bound() {
        let mut tables = vec![vec![[1, 7, 7, 7]; 1024]; 12];
        for row in &mut tables[0] {
            row[0] = -1;
        }
        let edges: Vec<_> = (1..12).map(|i| ((i - 1) / 2, 1, 1)).collect();
        assert_eq!(
            solve(&tables, &edges, 1),
            vec![(7, 1_u128 << 120, -(1_i128 << 120))]
        );
    }
}
