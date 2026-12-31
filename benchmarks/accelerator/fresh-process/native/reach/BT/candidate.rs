// Direct reachability searches with visitation and stack links in one word.

pub fn solve(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
    // At most 8192 vertices and 8192 requests. A half-word holds either.
    const END: u32 = u16::MAX as u32;
    let mut state = Vec::new();

    requests
        .iter()
        .enumerate()
        .map(|(i, &(source, target))| {
            if source == target {
                return true;
            }
            if graph[source].is_empty() {
                return false;
            }
            if state.is_empty() {
                state.resize(graph.len(), 0u32);
            }

            // The high half marks discovery. The low half links pending vertices.
            let epoch = ((i + 1) as u32) << 16;
            state[source] = epoch | END;
            let mut top = source as u32;
            while top != END {
                let u = top as usize;
                top = state[u] & END;
                for &v in &graph[u] {
                    let word = &mut state[v];
                    // All earlier epochs, even with END links, are smaller.
                    if *word < epoch {
                        if v == target {
                            return true;
                        }
                        *word = epoch | top;
                        top = v as u32;
                    }
                }
            }
            false
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(graph: &[Vec<usize>], queries: &[(usize, usize)]) -> Vec<bool> {
        let n = graph.len();
        let mut paths = vec![vec![false; n]; n];
        for (u, neighbors) in graph.iter().enumerate() {
            paths[u][u] = true;
            for &v in neighbors {
                paths[u][v] = true;
            }
        }
        for k in 0..n {
            let suffix = paths[k].clone();
            for row in &mut paths {
                if row[k] {
                    for (cell, &reachable) in row.iter_mut().zip(&suffix) {
                        *cell |= reachable;
                    }
                }
            }
        }
        queries.iter().map(|&(s, t)| paths[s][t]).collect()
    }

    #[test]
    fn zero_length_and_no_queries() {
        assert!(solve(&[], &[]).is_empty());
        assert!(solve(&[vec![0]], &[]).is_empty());
        assert_eq!(solve(&[vec![]], &[(0, 0)]), vec![true]);
    }

    #[test]
    fn cycles_duplicates_and_abandoned_stack() {
        let graph = vec![
            vec![0, 1, 1, 2],
            vec![2, 3],
            vec![0],
            vec![3],
            vec![],
            vec![4],
        ];
        let requests = [
            (0, 2),
            (3, 1),
            (2, 3),
            (0, 4),
            (4, 4),
            (5, 4),
            (4, 5),
            (0, 2),
            (3, 0),
            (1, 0),
            (5, 3),
            (0, 0),
        ];
        assert_eq!(
            solve(&graph, &requests),
            vec![true, false, true, false, true, true, false, true, false, true, false, true]
        );
    }

    #[test]
    fn largest_chain_and_last_epoch() {
        let n = 8192;
        let mut graph = vec![vec![]; n];
        for (u, row) in graph.iter_mut().enumerate().take(n - 1) {
            row.push(u + 1);
        }
        let mut requests = vec![(n - 3, n - 1); 8192];
        requests[0] = (0, n - 1);
        requests[8190] = (n - 3, 0);
        requests[8191] = (0, n - 1);
        let mut expected = vec![true; 8192];
        expected[8190] = false;
        assert_eq!(solve(&graph, &requests), expected);
    }

    #[test]
    fn wide_stack_with_zero_at_bottom() {
        let n = 8192;
        let mut graph = vec![vec![]; n];
        graph[n - 1] = (0..n - 2).collect();
        graph[n - 1].resize(49151, n - 1);
        graph[0].push(n - 2);
        let requests = [(n - 1, n - 3), (n - 1, n - 2), (0, n - 1)];
        assert_eq!(solve(&graph, &requests), vec![true, true, false]);
    }

    #[test]
    fn seeded_pairs_against_transitive_closure() {
        for seed in 1..=256u64 {
            let mut state = seed;
            let mut draw = |bound: usize| {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                ((state >> 32) as usize) % bound
            };
            let n = 1 + draw(15);
            let mut graph = vec![vec![]; n];
            for (u, row) in graph.iter_mut().enumerate() {
                let degree = draw(2 + (seed % 8) as usize);
                for _ in 0..degree {
                    let v = match seed % 3 {
                        0 => draw(u + 1),
                        1 => (u + draw(3)) % n,
                        _ => draw(n),
                    };
                    row.push(v);
                    if draw(5) == 0 {
                        row.push(v);
                    }
                }
            }
            let mut queries: Vec<_> = (0..n).flat_map(|s| (0..n).map(move |t| (s, t))).collect();
            for i in (1..queries.len()).rev() {
                queries.swap(i, draw(i + 1));
            }
            queries.extend_from_within(..n);
            assert_eq!(
                solve(&graph, &queries),
                oracle(&graph, &queries),
                "seed {seed}"
            );
        }
    }
}
