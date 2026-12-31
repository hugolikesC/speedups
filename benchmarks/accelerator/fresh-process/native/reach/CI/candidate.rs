// Convert counts with a trailing zero into exclusive ends. Filling each
// bucket backwards leaves its start in place and the total in the last slot.
fn bucket_ends(counts: &mut [usize]) {
    let mut total = 0;
    for count in counts {
        total += *count;
        *count = total;
    }
}

pub fn solve(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
    if requests.is_empty() {
        return Vec::new();
    }
    let n = graph.len();
    let mut sources = vec![0usize; n + 1];
    let mut targets = vec![0usize; n + 1];
    let (mut ns, mut nt) = (0usize, 0usize);
    for &(s, t) in requests {
        ns += (sources[s] == 0) as usize;
        nt += (targets[t] == 0) as usize;
        sources[s] += 1;
        targets[t] += 1;
    }
    let reverse = nt < ns;
    let mut starts = if reverse { targets } else { sources };
    bucket_ends(&mut starts);
    let mut jobs = vec![(0, 0); requests.len()];
    for (index, &(s, t)) in requests.iter().enumerate() {
        let (root, goal) = if reverse { (t, s) } else { (s, t) };
        starts[root] -= 1;
        jobs[starts[root]] = (goal, index);
    }

    if !reverse {
        return search(&starts, &jobs, |v| graph[v].as_slice());
    }

    let mut offsets = vec![0usize; n + 1];
    for row in graph {
        for &v in row {
            offsets[v] += 1;
        }
    }
    bucket_ends(&mut offsets);
    let mut edges = vec![0; offsets[n]];
    for (u, row) in graph.iter().enumerate() {
        for &v in row {
            offsets[v] -= 1;
            edges[offsets[v]] = u;
        }
    }
    search(&starts, &jobs, |v| &edges[offsets[v]..offsets[v + 1]])
}

fn search<'a>(
    starts: &[usize],
    jobs: &[(usize, usize)],
    neighbors: impl Fn(usize) -> &'a [usize],
) -> Vec<bool> {
    let n = starts.len() - 1;
    let mut answers = vec![false; jobs.len()];
    let mut marks = vec![0i16; n];
    let mut queue = Vec::with_capacity(n);
    for (root, range) in starts.windows(2).enumerate() {
        let group = &jobs[range[0]..range[1]];
        if group.is_empty() {
            continue;
        }

        // Each root is used once. Both signs fit for at most 8192 vertices.
        let seen = (root + 1) as i16;
        let wanted = -seen;
        marks[root] = seen;
        let mut left = 0;
        for &(goal, _) in group {
            if goal != root && marks[goal] != wanted {
                marks[goal] = wanted;
                left += 1;
            }
        }

        queue.clear();
        queue.push(root);
        let mut head = 0;
        'walk: while left > 0 && head < queue.len() {
            let u = queue[head];
            head += 1;
            for &v in neighbors(u) {
                let mark = marks[v];
                if mark == seen {
                    continue;
                }
                marks[v] = seen;
                if mark == wanted {
                    left -= 1;
                    if left == 0 {
                        break 'walk;
                    }
                }
                queue.push(v);
            }
        }
        for &(goal, index) in group {
            answers[index] = marks[goal] == seen;
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
        let n = graph.len();
        let mut reachable = vec![vec![false; n]; n];
        for (i, row) in graph.iter().enumerate() {
            reachable[i][i] = true;
            for &j in row {
                reachable[i][j] = true;
            }
        }
        for k in 0..n {
            for i in 0..n {
                if reachable[i][k] {
                    for j in 0..n {
                        if reachable[k][j] {
                            reachable[i][j] = true;
                        }
                    }
                }
            }
        }
        requests.iter().map(|&(s, t)| reachable[s][t]).collect()
    }

    #[test]
    fn empty_and_isolated() {
        assert!(solve(&[], &[]).is_empty());
        assert!(solve(&[vec![0]], &[]).is_empty());
        let graph = [vec![], vec![], vec![]];
        assert_eq!(
            solve(&graph, &[(2, 2), (0, 1), (1, 1), (0, 1)]),
            [true, false, true, false]
        );
    }

    #[test]
    fn both_directions_and_repeated_requests() {
        let graph = [vec![1, 1], vec![2, 1], vec![1, 3], vec![], vec![4]];
        let forward = [(0, 3), (3, 1), (0, 4), (0, 2), (3, 3), (0, 3)];
        assert_eq!(
            solve(&graph, &forward),
            [true, false, false, true, true, true]
        );
        let backward = [(0, 3), (4, 1), (2, 3), (3, 1), (1, 1), (0, 3), (2, 1)];
        assert_eq!(
            solve(&graph, &backward),
            [true, false, true, false, true, true, true]
        );
    }

    #[test]
    fn seeded_against_transitive_closure() {
        for seed in 1..=256u64 {
            let mut x = seed;
            let mut draw = |limit: usize| {
                x = x
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (x >> 32) as usize % limit
            };
            let n = draw(17) + 1;
            let mut graph = vec![Vec::new(); n];
            let degree_limit = [1, 2, 4, n + 3][draw(4)];
            for row in &mut graph {
                for _ in 0..draw(degree_limit) {
                    row.push(draw(n));
                }
            }
            let (s_limit, t_limit) = match seed % 3 {
                0 => (1, n),
                1 => (n, 1),
                _ => (n, n),
            };
            let queries: Vec<_> = (0..draw(65))
                .map(|_| (draw(s_limit), draw(t_limit)))
                .collect();
            assert_eq!(
                solve(&graph, &queries),
                oracle(&graph, &queries),
                "seed {seed}"
            );
        }
    }

    #[test]
    fn maximum_chain_with_parallel_edges_and_loops() {
        let n = 8192;
        let graph: Vec<_> = (0..n)
            .map(|v| {
                let next = (v + 1).min(n - 1);
                vec![v, next, next, next, v, v]
            })
            .collect();
        let forward: Vec<_> = (0..n).map(|t| (0, t)).collect();
        let backward: Vec<_> = (0..n).map(|s| (s, n - 1)).collect();
        assert_eq!(solve(&graph, &forward), vec![true; n]);
        assert_eq!(solve(&graph, &backward), vec![true; n]);
        assert_eq!(solve(&graph, &vec![(n - 1, 0); n]), vec![false; n]);
    }
}
