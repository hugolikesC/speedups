// Offline reachability with sink-first components and projected bit sets.

struct Component {
    arcs: std::ops::Range<usize>,
    least: usize,
    solid: usize,
}

// Iterative Tarjan, visiting only vertices reachable from a requested source.
fn condense(
    graph: &[Vec<usize>],
    requests: &[(usize, usize)],
) -> (Vec<usize>, Vec<Component>, Vec<usize>) {
    let n = graph.len();
    let mut index = vec![0; n];
    let mut low = vec![0; n];
    let mut owner = vec![usize::MAX; n];
    let mut last_parent = vec![usize::MAX; n];
    let mut active = Vec::with_capacity(n);
    let mut stack = Vec::with_capacity(n);
    let mut parts: Vec<Component> = Vec::with_capacity(n);
    let mut arcs = Vec::with_capacity(n);
    let mut serial = 0usize;

    for &(root, goal) in requests {
        if root == goal || index[root] != 0 {
            continue;
        }
        // Frame holds vertex, next arc, and component count on entry.
        stack.push((root, 0, parts.len()));
        while let Some((u, next, base)) = stack.last_mut() {
            let v = *u;
            if *next == 0 {
                serial += 1;
                index[v] = serial;
                low[v] = serial;
                active.push(v);
            }
            if let Some(&w) = graph[v].get(*next) {
                *next += 1;
                if index[w] == 0 {
                    stack.push((w, 0, parts.len()));
                } else if owner[w] == usize::MAX {
                    low[v] = low[v].min(index[w]);
                }
                continue;
            }

            // Every component completed during this DFS subtree is reachable.
            let mut solid = *base;
            stack.pop();
            if let Some(&(p, _, _)) = stack.last() {
                low[p] = low[p].min(low[v]);
            }
            if low[v] != index[v] {
                continue;
            }
            let id = parts.len();
            let mut least = id;
            let begin = arcs.len();
            loop {
                let x = active.pop().unwrap();
                owner[x] = id;
                for &w in &graph[x] {
                    let child = owner[w];
                    if child < id && last_parent[child] != id {
                        last_parent[child] = id;
                        arcs.push(child);
                        least = least.min(parts[child].least);
                        // Extend a known interval only across adjacent or overlapping spans.
                        if child + 1 >= solid {
                            solid = solid.min(parts[child].solid);
                        }
                    }
                }
                if x == v {
                    break;
                }
            }
            parts.push(Component {
                arcs: begin..arcs.len(),
                least,
                solid,
            });
        }
    }
    (owner, parts, arcs)
}

fn merge(dst: &mut [u64], src: &[u64]) {
    for (out, word) in dst.iter_mut().zip(src) {
        *out |= *word;
    }
}

pub fn solve(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
    let Some(&(first, goal)) = requests.iter().find(|&&(s, t)| s != t) else {
        return vec![true; requests.len()];
    };
    if requests.iter().all(|&(s, t)| s == first || s == t) {
        let mut seen = vec![false; graph.len()];
        seen[first] = true;
        let mut stack = vec![first];
        while let Some(v) = stack.pop() {
            if requests.len() == 1 && seen[goal] {
                break;
            }
            for &w in &graph[v] {
                if !seen[w] {
                    seen[w] = true;
                    stack.push(w);
                }
            }
        }
        return requests.iter().map(|&(s, t)| s == t || seen[t]).collect();
    }

    let (owner, parts, arcs) = condense(graph, requests);
    let n = parts.len();
    let mut result = vec![false; requests.len()];
    let mut sources = vec![0usize; n];
    let mut targets = vec![0usize; n];
    let mut pending = Vec::new();
    for (i, &(s, t)) in requests.iter().enumerate() {
        if s == t {
            result[i] = true;
            continue;
        }
        let (a, b) = (owner[s], owner[t]);
        // An unvisited target has the largest possible ID.
        if b > a || b < parts[a].least {
            continue;
        }
        if b >= parts[a].solid {
            result[i] = true;
        } else {
            sources[a] = 1;
            targets[b] = 1;
            pending.push((i, a, b));
        }
    }
    if pending.is_empty() {
        return result;
    }

    // Number only the smaller set of endpoints, in propagation order.
    let forward = sources.iter().sum::<usize>() < targets.iter().sum::<usize>();
    let mut marks = if forward { sources } else { targets };
    let order = (0..n).map(|i| if forward { n - 1 - i } else { i });
    let mut offsets = vec![0usize; n + 1];
    let mut count = 0;
    for v in order.clone() {
        if marks[v] != 0 {
            count += 1;
            marks[v] = count; // one-based, leaving zero for unmarked vertices
        }
        offsets[v + 1] = (count + 63) / 64;
    }
    for v in 0..n {
        offsets[v + 1] += offsets[v];
    }

    let mut bits = vec![0u64; offsets[n]];
    for v in order {
        let (earlier, rest) = bits.split_at_mut(offsets[v]);
        let row = &mut rest[..offsets[v + 1] - offsets[v]];
        if row.is_empty() {
            continue;
        }
        if marks[v] != 0 {
            let k = marks[v] - 1;
            row[k / 64] |= 1 << (k % 64);
        }
        for &w in &arcs[parts[v].arcs.clone()] {
            let other = &mut earlier[offsets[w]..offsets[w + 1]];
            if forward {
                merge(other, row);
            } else {
                merge(row, other);
            }
        }
    }
    for (i, a, b) in pending {
        let (mark, probe) = if forward { (a, b) } else { (b, a) };
        let k = marks[mark] - 1;
        result[i] = bits[offsets[probe] + k / 64] & (1 << (k % 64)) != 0;
    }
    result
}

#[cfg(test)]
mod tests {
    use super::solve;
    use std::collections::VecDeque;

    fn oracle(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
        requests
            .iter()
            .map(|&(s, t)| {
                let mut queue = VecDeque::from([s]);
                let mut seen = vec![false; graph.len()];
                seen[s] = true;
                while let Some(u) = queue.pop_front() {
                    if u == t {
                        return true;
                    }
                    for &v in &graph[u] {
                        if !seen[v] {
                            queue.push_back(v);
                            seen[v] = true;
                        }
                    }
                }
                false
            })
            .collect()
    }

    #[test]
    fn reflexive_and_single_source() {
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[vec![]], &[(0, 0)]), [true]);
        let g = [vec![2, 2], vec![], vec![0, 3], vec![3]];
        assert_eq!(solve(&g, &[(0, 3)]), [true]);
        assert_eq!(solve(&g, &[(3, 0)]), [false]);
        assert_eq!(
            solve(&g, &[(0, 1), (1, 1), (0, 3), (0, 1)]),
            [false, true, true, false]
        );
    }

    #[test]
    fn cycles_and_disconnected_targets() {
        let g = [
            vec![1, 1],
            vec![2, 3],
            vec![0, 4],
            vec![4],
            vec![3],
            vec![5],
            vec![],
        ];
        let r = [
            (0, 4),
            (4, 2),
            (1, 0),
            (2, 6),
            (4, 3),
            (0, 4),
            (5, 5),
            (5, 0),
        ];
        assert_eq!(
            solve(&g, &r),
            [true, false, true, false, true, true, true, false]
        );
    }

    #[test]
    fn seeded_differential() {
        fn draw(state: &mut u64, limit: usize) -> usize {
            *state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
            (*state >> 32) as usize % limit
        }
        for seed in 1..=320u64 {
            let mut state = seed;
            let n = 1 + draw(&mut state, 18);
            let mut g = vec![vec![]; n];
            for _ in 0..draw(&mut state, 6 * n + 1) {
                let u = draw(&mut state, n);
                let v = draw(&mut state, n);
                match seed % 4 {
                    0 => g[u.min(v)].push(u.max(v)),
                    1 if u % 2 != v % 2 => continue,
                    2 if u == v => g[u].extend([v, v]),
                    _ => g[u].push(v),
                }
            }
            let mut r = Vec::new();
            for _ in 0..draw(&mut state, 3 * n + 1) {
                r.push((draw(&mut state, n), draw(&mut state, n)));
            }
            assert_eq!(solve(&g, &r), oracle(&g, &r), "partial seed {seed}");
            r.extend((0..n).flat_map(|s| (0..n).map(move |t| (s, t))));
            assert_eq!(solve(&g, &r), oracle(&g, &r), "full seed {seed}");
        }
    }

    #[test]
    fn both_directions_across_word_boundaries() {
        for (sources, targets) in [(65, 130), (131, 65), (129, 129)] {
            // Visit the sinks first. Their parent leaves a gap before the chain.
            let hub = targets;
            let mut g = vec![vec![]; targets];
            g.push((0..targets).collect());
            for i in 0..sources {
                let mut edges = vec![0, 1 + i % (targets - 1), 0];
                if i > 0 {
                    edges.push(hub + i);
                }
                g.push(edges);
            }
            let mut r = vec![(hub, 0)];
            for j in 0..sources.max(targets) {
                let s = hub + 1 + j % sources;
                r.extend([
                    (s, j % targets),
                    (s, (j + 1) % targets),
                    (s, (j + 3) % targets),
                ]);
            }
            assert_eq!(solve(&g, &r), oracle(&g, &r));
        }
    }

    #[test]
    fn full_depth_and_parallel_edges() {
        let n = 8192;
        let mut g: Vec<_> = (0..n).map(|i| vec![(i + 1).min(n - 1); 6]).collect();
        let r: Vec<_> = (0..n).map(|i| (i, n - 1 - i)).collect();
        let expected: Vec<_> = r.iter().map(|&(s, t)| s <= t).collect();
        assert_eq!(solve(&g, &r), expected);
        g[n - 1] = vec![0; 6];
        assert_eq!(solve(&g, &r), vec![true; n]);
    }
}
