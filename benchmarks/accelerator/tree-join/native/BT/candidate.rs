use std::collections::HashMap;
use std::mem;

// Each key maps to the number of subtree choices and their sum of products.
type Message = HashMap<i32, (u128, i128)>;

fn contract(rows: &[[i32; 4]], key: usize, children: Vec<(usize, Message)>) -> Message {
    let mut groups = Message::with_capacity(rows.len());
    'rows: for row in rows {
        let mut count = 1u128;
        let mut total = i128::from(row[0]);
        for (column, child) in &children {
            let Some(&(ways, sum)) = child.get(&row[*column]) else {
                continue 'rows;
            };
            count *= ways;
            total *= sum;
        }
        let entry = groups.entry(row[key]).or_default();
        entry.0 += count;
        entry.1 += total;
    }
    groups
}

pub fn solve(
    tables: &[Vec<[i32; 4]>],
    edges: &[(usize, usize, usize)],
    group: usize,
) -> Vec<(i32, u128, i128)> {
    if tables.iter().any(Vec::is_empty) {
        return Vec::new();
    }
    // Every child has a larger index than its parent. Drop its inputs after use.
    let mut pending = vec![Vec::new(); tables.len()];
    for t in (1..tables.len()).rev() {
        let (parent, parent_col, key) = edges[t - 1];
        let message = contract(&tables[t], key, mem::take(&mut pending[t]));
        if message.is_empty() {
            return Vec::new();
        }
        pending[parent].push((parent_col, message));
    }

    let groups = contract(&tables[0], group, mem::take(&mut pending[0]));
    let mut result: Vec<_> = groups
        .into_iter()
        .map(|(label, (count, total))| (label, count, total))
        .collect();
    result.sort_unstable_by_key(|row| row.0);
    result
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::BTreeMap;

    // Decode every tuple of row positions independently, only on tiny tables.
    fn exhaustive(
        tables: &[Vec<[i32; 4]>],
        edges: &[(usize, usize, usize)],
        group: usize,
    ) -> Vec<(i32, u128, i128)> {
        let choices: usize = tables.iter().map(Vec::len).product();
        let mut selected = Vec::with_capacity(tables.len());
        let mut answer = BTreeMap::<i32, (u128, i128)>::new();
        for mut code in 0..choices {
            selected.clear();
            for table in tables {
                selected.push(table[code % table.len()]);
                code /= table.len();
            }
            if edges
                .iter()
                .enumerate()
                .all(|(i, &(parent, a, b))| selected[parent][a] == selected[i + 1][b])
            {
                let entry = answer.entry(selected[0][group]).or_default();
                entry.0 += 1;
                entry.1 += selected
                    .iter()
                    .map(|row| i128::from(row[0]))
                    .product::<i128>();
            }
        }
        answer.into_iter().map(|(k, (n, w))| (k, n, w)).collect()
    }

    #[test]
    fn root_only_signed_groups_and_duplicates() {
        let rows = vec![
            [i32::MIN, 1, 2, 9],
            [i32::MAX, 1, 2, 9],
            [1, 1, 2, 9],
            [0, 0, 0, i32::MAX],
            [-2, 0, 0, i32::MIN],
            [-2, 0, 0, i32::MIN],
        ];
        assert_eq!(
            solve(&[rows], &[], 3),
            vec![(i32::MIN, 2, -4), (9, 3, 0), (i32::MAX, 1, 0)]
        );
        assert!(solve(&[vec![]], &[], 1).is_empty());
    }

    #[test]
    fn siblings_share_a_column_with_an_extra_descendant() {
        let tables = vec![
            vec![[2, 7, -2, 4], [-1, 7, 6, 4], [0, 7, 9, 0], [1, 8, 0, -1]],
            vec![[3, 11, 7, 5], [3, 11, 7, 5], [-2, 12, 7, 0], [5, 13, 7, 0]],
            vec![[-2, 0, 0, 7], [1, 1, 1, 7]],
            vec![[1, 11, 0, 0], [2, 11, 0, 0], [3, 12, 0, 0]],
        ];
        let edges = [(0, 1, 2), (0, 1, 3), (1, 1, 1)];
        assert_eq!(solve(&tables, &edges, 3), vec![(0, 10, 0), (4, 20, -12)]);
    }

    #[test]
    fn cancellation_is_distinct_from_no_match() {
        let mut tables = vec![
            vec![[9, 4, 5, i32::MIN]],
            vec![[1, 0, i32::MIN, 0], [-1, 0, i32::MIN, 0]],
            vec![[-3, 0, 0, 0]],
        ];
        let edges = [(0, 3, 2), (1, 1, 3)];
        assert_eq!(solve(&tables, &edges, 2), vec![(5, 2, 0)]);
        tables[2][0][3] = 8;
        assert!(solve(&tables, &edges, 2).is_empty());
        tables[2].clear();
        assert!(solve(&tables, &edges, 2).is_empty());
    }

    #[test]
    fn extreme_weight_chain() {
        let tables = vec![vec![[i32::MIN, -1, -1, -1]]; 3];
        assert_eq!(
            solve(&tables, &[(0, 1, 3), (1, 3, 2)], 1),
            vec![(-1, 1, -(1i128 << 93))]
        );
    }

    #[test]
    fn fanout_at_the_native_limit() {
        let mut tables = vec![vec![[1, 7, 7, 7]; 1024]; 12];
        for row in &mut tables[0] {
            row[0] = -1;
        }
        let edges: Vec<_> = (1..12)
            .map(|t| ((t - 1) / 2, 1 + t % 3, 3 - t % 3))
            .collect();
        assert_eq!(
            solve(&tables, &edges, 2),
            vec![(7, 1u128 << 120, -(1i128 << 120))]
        );
    }

    #[test]
    fn seeded_trees_match_exhaustive_enumeration() {
        let keys = [i32::MIN, -1, 0, 1, i32::MAX];
        for seed in 0..256u64 {
            let mut state = seed;
            let mut draw = |bound: usize| {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                ((state >> 32) as usize) % bound
            };
            let n = 1 + draw(6);
            let group = 1 + draw(3);
            let mut tables: Vec<Vec<[i32; 4]>> = Vec::new();
            let mut edges = Vec::new();
            for t in 0..n {
                let mut rows = Vec::new();
                for _ in 0..1 + draw(3) {
                    rows.push([
                        draw(5) as i32 - 2,
                        keys[draw(keys.len())],
                        keys[draw(keys.len())],
                        keys[draw(keys.len())],
                    ]);
                }
                if t != 0 {
                    let (parent, a, b) = (draw(t), 1 + draw(3), 1 + draw(3));
                    edges.push((parent, a, b));
                    if seed % 2 == 0 {
                        rows[0][b] = tables[parent][0][a];
                    }
                }
                if rows.len() > 1 && draw(4) == 0 {
                    rows[1] = rows[0];
                }
                tables.push(rows);
            }
            if seed % 13 == 0 {
                tables[draw(n)].clear();
            }
            assert_eq!(
                solve(&tables, &edges, group),
                exhaustive(&tables, &edges, group),
                "seed {seed}"
            );
        }
    }
}
