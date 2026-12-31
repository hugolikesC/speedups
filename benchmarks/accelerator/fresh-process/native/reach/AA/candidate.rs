// Batched directed reachability with a topologically ordered bitset worklist.

struct Components {
    id: Vec<usize>,
    members: Vec<usize>,
    // (least reachable ID, first ID completed during this root's DFS)
    bounds: Vec<(usize, usize)>,
}

fn components(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Components {
    let n = graph.len();
    let mut result = Components {
        id: vec![n; n],
        members: Vec::with_capacity(n),
        bounds: Vec::new(),
    };
    let mut order = vec![n; n];
    let mut low = vec![0; n];
    let mut least = vec![0; n];
    let mut open = Vec::new();
    let mut frames = Vec::new();
    let mut number = 0;

    // Iterative Tarjan search restricted to vertices reachable from sources.
    for &(s, t) in requests {
        if s == t || order[s] != n {
            continue;
        }
        frames.push((s, 0, result.bounds.len()));
        while let Some(&(u, next, first)) = frames.last() {
            if next == 0 {
                order[u] = number;
                low[u] = number;
                number += 1;
                least[u] = first;
                open.push(u);
            }
            if let Some(&v) = graph[u].get(next) {
                frames.last_mut().unwrap().1 += 1;
                if order[v] == n {
                    frames.push((v, 0, result.bounds.len()));
                } else if result.id[v] == n {
                    low[u] = low[u].min(order[v]);
                } else {
                    least[u] = least[u].min(result.bounds[result.id[v]].0);
                }
                continue;
            }

            frames.pop();
            if low[u] == order[u] {
                // Components close in sink-first order. Every component
                // closed since entry is a descendant of this root.
                loop {
                    let v = open.pop().unwrap();
                    result.id[v] = result.bounds.len();
                    result.members.push(v);
                    if v == u {
                        break;
                    }
                }
                result.bounds.push((least[u], first));
            }
            if let Some(&(parent, _, _)) = frames.last() {
                low[parent] = low[parent].min(low[u]);
                least[parent] = least[parent].min(least[u]);
            }
        }
    }
    result
}

fn propagate(dag: &[Vec<usize>], jobs: &[Vec<(usize, usize)>], answer: &mut [bool]) {
    let seeds: Vec<_> = (0..dag.len()).filter(|&v| !jobs[v].is_empty()).collect();
    let mut mask = vec![0u128; dag.len()];
    let mut ready = vec![0u64; (dag.len() + 63) / 64];
    for batch in seeds.chunks(128) {
        mask.fill(0);
        let mut last = 0;
        for (bit, &s) in batch.iter().enumerate() {
            mask[s] = 1u128 << bit;
            ready[s / 64] |= 1u64 << (s % 64);
            for &(t, _) in &jobs[s] {
                last = last.max(t);
            }
        }
        // All edges go to larger IDs. Taking the smallest ready ID means
        // every incoming bit has arrived before the vertex is expanded.
        for block in batch[0] / 64..=last / 64 {
            while ready[block] != 0 {
                let u = block * 64 + ready[block].trailing_zeros() as usize;
                ready[block] &= ready[block] - 1;
                let bits = mask[u];
                for &v in &dag[u] {
                    if v > last {
                        continue;
                    }
                    if mask[v] == 0 {
                        ready[v / 64] |= 1u64 << (v % 64);
                    }
                    mask[v] |= bits;
                }
            }
        }
        for (bit, &s) in batch.iter().enumerate() {
            for &(t, i) in &jobs[s] {
                answer[i] = mask[t] & (1u128 << bit) != 0;
            }
        }
    }
}

pub fn solve(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
    let mut sources = requests.iter().filter(|(s, t)| s != t).map(|&(s, _)| s);
    let Some(root) = sources.next() else {
        return vec![true; requests.len()];
    };
    if sources.all(|s| s == root) {
        let mut seen = vec![false; graph.len()];
        seen[root] = true;
        let mut stack = vec![root];
        while let Some(u) = stack.pop() {
            for &v in &graph[u] {
                if !seen[v] {
                    seen[v] = true;
                    stack.push(v);
                }
            }
        }
        return requests.iter().map(|&(s, t)| s == t || seen[t]).collect();
    }

    let Components {
        id,
        members,
        bounds,
    } = components(graph, requests);
    let count = bounds.len();
    let mut answer = vec![false; requests.len()];
    let mut pending = Vec::new();
    let mut from = vec![false; count];
    let mut to = vec![false; count];
    for (i, &(s, t)) in requests.iter().enumerate() {
        if s == t {
            answer[i] = true;
            continue;
        }
        let (a, b) = (id[s], id[t]);
        let (least, first) = bounds[a];
        if b < least || b > a {
            continue;
        }
        if b >= first || b == least {
            answer[i] = true;
        } else {
            pending.push((a, b, i));
            from[a] = true;
            to[b] = true;
        }
    }
    if pending.is_empty() {
        return answer;
    }

    // Orient both the requests and the graph so that the less numerous
    // endpoints supply the bits and all paths have increasing IDs.
    let reverse = to.iter().filter(|&&b| b).count() < from.iter().filter(|&&b| b).count();
    let orient = |a: usize, b: usize| {
        if reverse {
            (b, a)
        } else {
            (count - 1 - a, count - 1 - b)
        }
    };
    let mut jobs = vec![Vec::new(); count];
    for (a, b, i) in pending {
        let (s, t) = orient(a, b);
        jobs[s].push((t, i));
    }
    let mut dag = vec![Vec::new(); count];
    let mut owner = vec![count; count];
    // Members are contiguous by component, so one stamp removes parallel arcs.
    for u in members {
        let a = id[u];
        for &v in &graph[u] {
            let b = id[v];
            if a != b && owner[b] != a {
                owner[b] = a;
                let (s, t) = orient(a, b);
                dag[s].push(t);
            }
        }
    }
    propagate(&dag, &jobs, &mut answer);
    answer
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::VecDeque;

    fn reachable(graph: &[Vec<usize>], s: usize, t: usize) -> bool {
        let mut reached = vec![false; graph.len()];
        let mut queue = VecDeque::from([s]);
        reached[s] = true;
        while let Some(u) = queue.pop_front() {
            if u == t {
                return true;
            }
            for &v in &graph[u] {
                if !reached[v] {
                    queue.push_back(v);
                    reached[v] = true;
                }
            }
        }
        false
    }

    fn check(graph: &[Vec<usize>], requests: &[(usize, usize)]) {
        let expected: Vec<_> = requests
            .iter()
            .map(|&(s, t)| reachable(graph, s, t))
            .collect();
        assert_eq!(solve(graph, requests), expected);
    }

    #[test]
    fn examples() {
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[vec![]], &[(0, 0)]), [true]);
        let g = [
            vec![0, 1, 1],
            vec![2],
            vec![0, 3],
            vec![],
            vec![1, 4],
            vec![],
        ];
        let q = [
            (0, 0),
            (0, 3),
            (3, 0),
            (2, 1),
            (4, 0),
            (0, 4),
            (5, 3),
            (5, 5),
            (0, 3),
        ];
        assert_eq!(
            solve(&g, &q),
            [true, true, false, true, true, false, false, true, true]
        );
        check(&g, &[(3, 3), (4, 0), (4, 3), (4, 5), (4, 0)]);
        check(&g, &[(4, 5), (0, 5)]);
        check(&g, &[]);
    }

    #[test]
    fn three_vertex_graphs() {
        let pairs: Vec<_> = (0..9).map(|i| (i / 3, i % 3)).collect();
        for edges in 0..512 {
            let mut graph = vec![vec![]; 3];
            for (i, &(s, t)) in pairs.iter().enumerate() {
                if edges & (1 << i) != 0 {
                    graph[s].push(t);
                }
            }
            check(&graph, &pairs);
        }
    }

    #[test]
    fn earlier_components_and_gaps() {
        // Close the three sink components first. A later cycle reaches the
        // first and third sinks via different members but misses the second.
        let g = [
            vec![1, 3, 5],
            vec![2],
            vec![1],
            vec![4],
            vec![3],
            vec![6],
            vec![5],
            vec![8, 5, 6],
            vec![7, 1],
            vec![7, 8, 9],
            vec![2, 3],
        ];
        let mut q = vec![(0, 6)];
        for s in [7, 8, 9, 10] {
            q.extend((0..g.len()).map(|t| (s, t)));
        }
        check(&g, &q);
        q.reverse();
        check(&g, &q);
    }

    fn sample(state: &mut u32, limit: usize) -> usize {
        *state = state.wrapping_mul(1664525).wrapping_add(1013904223);
        ((*state as u64 * limit as u64) >> 32) as usize
    }

    #[test]
    fn seeded_graphs() {
        for seed in 0..256 {
            let mut state = seed;
            let n = 1 + sample(&mut state, 28);
            let mut graph = vec![vec![]; n];
            for _ in 0..sample(&mut state, 5 * n + 1) {
                let s = sample(&mut state, n);
                let t = sample(&mut state, n);
                match seed % 4 {
                    0 => graph[s.min(t)].push(s.max(t)),
                    1 if s / 6 != t / 6 => continue,
                    2 => graph[s].extend([t, t]),
                    _ => graph[s].push(t),
                }
            }
            let mut queries = Vec::new();
            for _ in 0..sample(&mut state, 70) {
                queries.push((sample(&mut state, n), sample(&mut state, n)));
            }
            check(&graph, &queries);
            queries.reverse();
            check(&graph, &queries);
        }
    }

    #[test]
    fn several_batches_in_both_directions() {
        for (ns, nt) in [(257, 310), (311, 258)] {
            let mut graph = vec![vec![]; 1 + nt + 2 * ns];
            graph[0].extend(1..=nt);
            let mut requests = vec![(0, 1)];
            // The first search closes the sinks before these branches enter.
            for i in 0..ns {
                let s = 1 + nt + i;
                let via = s + ns;
                let t = 2 + i % (nt - 1);
                graph[s].extend([via, via, s]);
                if i % 7 != 0 {
                    graph[s].push(s - 1);
                }
                graph[via].extend([1, t, 1]);
                requests.extend([(s, t), (s, 2 + (i + 1) % (nt - 1)), (s, t)]);
            }
            check(&graph, &requests);
        }
    }

    #[test]
    fn deep_chain_then_cycle() {
        let n = 8192;
        let mut graph: Vec<_> = (0..n).map(|i| vec![(i + 1).min(n - 1); 6]).collect();
        let requests: Vec<_> = (0..n).map(|i| (i, n - 1 - i)).collect();
        let expected: Vec<_> = requests.iter().map(|&(s, t)| s <= t).collect();
        assert_eq!(solve(&graph, &requests), expected);
        graph[n - 1][0] = 0;
        assert_eq!(solve(&graph, &requests), vec![true; n]);
    }
}
