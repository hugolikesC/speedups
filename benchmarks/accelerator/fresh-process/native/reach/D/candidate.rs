// Tarjan pops sinks first. Every emitted edge (a, b) has a > b, and
// the edges are grouped by increasing a.
fn condense(
    graph: &[Vec<usize>],
    requests: &[(usize, usize)],
) -> (Vec<usize>, usize, Vec<(usize, usize)>) {
    let n = graph.len();
    let mut discovery = vec![n; n];
    let mut low = vec![0; n];
    let mut component = vec![n; n];
    let mut seen_from = vec![n; n];
    let mut active = Vec::new();
    let mut stack = Vec::new();
    let mut arcs = Vec::new();
    let (mut serial, mut count) = (0, 0);

    for &(s, t) in requests {
        if s == t || discovery[s] != n {
            continue;
        }
        stack.push((s, 0));
        while let Some((node, next)) = stack.last_mut() {
            let u = *node;
            if *next == 0 {
                discovery[u] = serial;
                low[u] = serial;
                serial += 1;
                active.push(u);
            }
            if let Some(&v) = graph[u].get(*next) {
                *next += 1;
                if discovery[v] == n {
                    stack.push((v, 0));
                } else if component[v] == n {
                    low[u] = low[u].min(discovery[v]);
                }
                continue;
            }

            stack.pop();
            if let Some(&(parent, _)) = stack.last() {
                low[parent] = low[parent].min(low[u]);
            }
            if low[u] == discovery[u] {
                loop {
                    let member = active.pop().unwrap();
                    component[member] = count;
                    for &v in &graph[member] {
                        let child = component[v];
                        if child < count && seen_from[child] != count {
                            arcs.push((count, child));
                            seen_from[child] = count;
                        }
                    }
                    if member == u {
                        break;
                    }
                }
                count += 1;
            }
        }
    }
    (component, count, arcs)
}

#[derive(Clone, Copy)]
struct Row {
    offset: usize,
    first: usize,
    end: usize,
}

pub fn solve(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
    if requests.iter().all(|&(s, t)| s == t) {
        return vec![true; requests.len()];
    }
    let (id, count, arcs) = condense(graph, requests);
    let mut answers = vec![false; requests.len()];
    let mut sources = vec![false; count];
    let mut targets = vec![false; count];
    for (answer, &(s, t)) in answers.iter_mut().zip(requests) {
        let (a, b) = (id[s], id[t]);
        *answer = a == b;
        // An unvisited target has ID graph.len(), above every real ID.
        if a > b {
            sources[a] = true;
            targets[b] = true;
        }
    }
    let ns = sources.iter().filter(|&&x| x).count();
    let nt = targets.iter().filter(|&&x| x).count();
    if ns == 0 {
        return answers;
    }

    // Bits travel from selected sources, or backwards from selected targets.
    // Allocate each row only through the bits seeded so far in that order.
    let forward = ns < nt;
    let selected = if forward { sources } else { targets };
    let empty = Row {
        offset: 0,
        first: usize::MAX,
        end: 0,
    };
    let mut rows = vec![empty; count];
    let mut label = vec![0; count];
    let (mut bits, mut words) = (0, 0);
    for i in 0..count {
        let u = if forward { count - 1 - i } else { i };
        rows[u].offset = words;
        if selected[u] {
            label[u] = bits;
            rows[u].first = bits / 64;
            rows[u].end = bits / 64 + 1;
            bits += 1;
        }
        words += (bits + 63) / 64;
    }
    let mut data = vec![0u64; words];
    for u in 0..count {
        if selected[u] {
            data[rows[u].offset + label[u] / 64] = 1 << (label[u] % 64);
        }
    }

    let mut transfer = |from: usize, to: usize| {
        let src = rows[from];
        if src.end == 0 {
            return;
        }
        let dst = &mut rows[to];
        dst.first = dst.first.min(src.first);
        dst.end = dst.end.max(src.end);
        let len = src.end - src.first;
        let a = src.offset + src.first;
        let b = dst.offset + src.first;
        // Earlier rows are disjoint from and no wider than later rows.
        let (past, future) = data.split_at_mut(b);
        for (out, &input) in future[..len].iter_mut().zip(&past[a..a + len]) {
            *out |= input;
        }
    };
    if forward {
        for &(a, b) in arcs.iter().rev() {
            transfer(a, b);
        }
    } else {
        for &(a, b) in &arcs {
            transfer(b, a);
        }
    }

    for (answer, &(s, t)) in answers.iter_mut().zip(requests) {
        let (a, b) = (id[s], id[t]);
        if a > b {
            let (row, bit) = if forward {
                (b, label[a])
            } else {
                (a, label[b])
            };
            *answer = data[rows[row].offset + bit / 64] & (1 << (bit % 64)) != 0;
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn reachable(graph: &[Vec<usize>], s: usize, t: usize) -> bool {
        let mut seen = vec![false; graph.len()];
        let mut pending = vec![s];
        seen[s] = true;
        while let Some(u) = pending.pop() {
            if u == t {
                return true;
            }
            for &v in &graph[u] {
                if !seen[v] {
                    seen[v] = true;
                    pending.push(v);
                }
            }
        }
        false
    }

    fn compare(graph: &[Vec<usize>], requests: &[(usize, usize)]) {
        let expected: Vec<bool> = requests
            .iter()
            .map(|&(s, t)| reachable(graph, s, t))
            .collect();
        assert_eq!(solve(graph, requests), expected);
    }

    #[test]
    fn boundaries_and_cycles() {
        assert!(solve(&[], &[]).is_empty());
        assert!(solve(&[vec![0]], &[]).is_empty());
        assert_eq!(solve(&[vec![]], &[(0, 0)]), [true]);
        let graph = vec![
            vec![1, 1],
            vec![2, 3],
            vec![0, 2, 3],
            vec![4],
            vec![3, 5],
            vec![5],
            vec![],
            vec![7, 6],
            vec![8],
        ];
        let requests = [
            (0, 5),
            (1, 0),
            (3, 2),
            (5, 3),
            (6, 6),
            (6, 7),
            (7, 6),
            (0, 8),
            (8, 8),
            (0, 5),
        ];
        assert_eq!(
            solve(&graph, &requests),
            [true, true, false, false, true, false, true, false, true, true]
        );
        compare(&graph, &requests);
    }

    #[test]
    fn all_three_vertex_graphs() {
        let pairs: Vec<_> = (0..3).flat_map(|a| (0..3).map(move |b| (a, b))).collect();
        for mask in 0..512 {
            let mut graph = vec![Vec::new(); 3];
            for (i, &(a, b)) in pairs.iter().enumerate() {
                if mask & (1 << i) != 0 {
                    graph[a].push(b);
                }
            }
            compare(&graph, &pairs);
        }
    }

    fn pick(state: &mut u64, limit: usize) -> usize {
        *state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
        ((*state >> 32) as usize) % limit
    }

    #[test]
    fn seeded_differential() {
        for seed in 1..=256 {
            let mut state = seed;
            let n = 1 + pick(&mut state, 32);
            let mut graph = vec![Vec::new(); n];
            for _ in 0..pick(&mut state, 4 * n + 1) {
                let a = pick(&mut state, n);
                let b = pick(&mut state, n);
                if seed % 3 == 0 {
                    graph[a.min(b)].push(a.max(b));
                } else {
                    graph[a].push(b);
                }
            }
            let requests: Vec<_> = (0..pick(&mut state, 48))
                .map(|_| (pick(&mut state, n), pick(&mut state, n)))
                .collect();
            compare(&graph, &requests);
        }
    }

    #[test]
    fn both_directions_across_word_boundaries() {
        let mut graph = vec![Vec::new(); 320];
        for u in 0..318 {
            graph[u].extend([u + 2, u + 2]);
        }
        for k in [1, 63, 64, 65, 127, 128, 129] {
            let mut few_sources = Vec::new();
            let mut few_targets = Vec::new();
            for u in 0..k {
                for j in 0..3 {
                    few_sources.push((u, u + 144 + j));
                    few_targets.push((u + j, u + 144));
                }
            }
            compare(&graph, &few_sources);
            compare(&graph, &few_targets);
        }
    }

    #[test]
    fn maximum_depth_and_parallel_edges() {
        let n = 8192;
        let mut graph: Vec<_> = (0..n).map(|u| vec![(u + 1).min(n - 1); 6]).collect();
        let to_end: Vec<_> = (0..n).map(|u| (u, n - 1)).collect();
        let from_start: Vec<_> = (0..n).map(|u| (0, u)).collect();
        let adjacent: Vec<_> = (0..n - 1).map(|u| (u, u + 1)).collect();
        assert_eq!(solve(&graph, &adjacent), vec![true; n - 1]);
        assert_eq!(solve(&graph, &to_end), vec![true; n]);
        assert_eq!(solve(&graph, &from_start), vec![true; n]);
        assert_eq!(solve(&graph, &[(n - 1, 0); 8192]), vec![false; n]);
        graph[n - 1].fill(0);
        assert_eq!(solve(&graph, &[(n - 1, 0); 8192]), vec![true; n]);
    }
}
