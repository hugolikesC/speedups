use std::collections::HashMap;
use std::iter::once;

#[derive(Clone, Copy, Default)]
struct Label {
    root: u16,
    first: u16,
    last: u16,
    block: u16,
}

impl Label {
    fn reaches(self, target: Self) -> Option<bool> {
        if self.block < target.block {
            Some(false)
        } else if self.first <= target.first && target.first <= self.last {
            Some(true)
        } else {
            None
        }
    }
}

// Close a block of finished vertices only when no back edge still leads
// to an open ancestor. Open ancestors nest, so the earliest exits last.
fn forest(edges: &[&[usize]], pivot: usize) -> Vec<Label> {
    let mut labels = vec![Label::default(); edges.len()];
    let mut stack = Vec::new();
    let mut tick = 0;
    let mut block = 0;
    let mut barrier = u16::MAX;
    for root in once(pivot).chain(0..edges.len()) {
        if labels[root].first != 0 {
            continue;
        }
        stack.push((root, false));
        while let Some((u, exit)) = stack.pop() {
            if exit {
                labels[u].last = tick;
                labels[u].block = block;
                if barrier == labels[u].first {
                    barrier = u16::MAX;
                }
                if barrier == u16::MAX {
                    block += 1;
                }
            } else if labels[u].first == 0 {
                tick += 1;
                labels[u].first = tick;
                labels[u].root = root as u16;
                stack.push((u, true));
                for &v in edges[u].iter().rev() {
                    if labels[v].first == 0 {
                        stack.push((v, false));
                    } else if v != u && labels[v].last == 0 {
                        barrier = barrier.min(labels[v].first);
                    }
                }
            }
        }
    }
    labels
}

struct Front<'a> {
    edges: Vec<&'a [usize]>,
    labels: Vec<Label>,
    queue: Vec<usize>,
    head: usize,
    work: usize,
}

impl<'a> Front<'a> {
    fn new(edges: Vec<&'a [usize]>, pivot: usize) -> Self {
        let labels = forest(&edges, pivot);
        Self {
            edges,
            labels,
            queue: Vec::new(),
            head: 0,
            work: 0,
        }
    }

    fn reset(&mut self, u: usize) {
        self.queue.clear();
        self.queue.push(u);
        self.head = 0;
        self.work = self.edges[u].len();
    }

    fn decide(&self, other: &Self, s: usize, t: usize) -> Option<bool> {
        let from = other.labels[s];
        let to = self.labels[t];
        // A common root gives a path from s to the root and on to t.
        if from.root == to.root {
            Some(true)
        } else {
            self.labels[s]
                .reaches(to)
                .or_else(|| other.labels[t].reaches(from))
        }
    }

    fn expand(&mut self, other: &Self, seen: &mut [i16], stamp: i16) -> bool {
        let end = self.queue.len();
        let goal = other.queue[0];
        self.work = 0;
        for i in self.head..end {
            for &v in self.edges[self.queue[i]] {
                if seen[v] == stamp {
                    continue;
                }
                if seen[v] == -stamp {
                    return true;
                }
                seen[v] = stamp;
                if self.edges[v].is_empty() {
                    continue;
                }
                match self.decide(other, v, goal) {
                    Some(true) => return true,
                    Some(false) => continue,
                    None => {
                        self.work += self.edges[v].len();
                        self.queue.push(v);
                    }
                }
            }
        }
        self.head = end;
        false
    }

    fn meets(&mut self, back: &mut Self, s: usize, t: usize, seen: &mut [i16], stamp: i16) -> bool {
        self.reset(s);
        back.reset(t);
        seen[s] = stamp;
        seen[t] = -stamp;
        while self.work != 0 && back.work != 0 {
            let met = if self.work <= back.work {
                self.expand(back, seen, stamp)
            } else {
                back.expand(self, seen, -stamp)
            };
            if met {
                return true;
            }
        }
        false
    }
}

fn direct(graph: &[Vec<usize>], s: usize, t: usize) -> bool {
    if s == t || graph[s].is_empty() {
        return s == t;
    }
    let mut stack = vec![s];
    let mut seen = vec![false; graph.len()];
    seen[s] = true;
    while let Some(u) = stack.pop() {
        for &v in &graph[u] {
            if v == t {
                return true;
            }
            if !seen[v] {
                seen[v] = true;
                stack.push(v);
            }
        }
    }
    false
}

pub fn solve(graph: &[Vec<usize>], requests: &[(usize, usize)]) -> Vec<bool> {
    if requests.len() <= 4 {
        return requests.iter().map(|&(s, t)| direct(graph, s, t)).collect();
    }
    let n = graph.len();
    let mut uses = vec![0; n];
    for &(s, t) in requests {
        uses[s] += 1;
        uses[t] += 1;
    }
    let pivot = (0..n).max_by_key(|&v| uses[v]).unwrap();
    let mut front = Front::new(graph.iter().map(Vec::as_slice).collect(), pivot);

    // Defer the reverse graph until the forward forest leaves a query open.
    let mut answers = Vec::with_capacity(requests.len());
    answers.extend(
        requests
            .iter()
            .map_while(|&(s, t)| front.labels[s].reaches(front.labels[t])),
    );
    if answers.len() == requests.len() {
        return answers;
    }

    // Construct incoming lists in a single flat buffer.
    let mut offsets = vec![0; n + 1];
    for &v in graph.iter().flatten() {
        offsets[v] += 1;
    }
    for i in 1..=n {
        offsets[i] += offsets[i - 1];
    }
    let mut incoming = vec![0; offsets[n]];
    for (u, neighbors) in graph.iter().enumerate().rev() {
        for &v in neighbors {
            offsets[v] -= 1;
            incoming[offsets[v]] = u;
        }
    }
    let reverse = offsets.windows(2).map(|w| &incoming[w[0]..w[1]]).collect();
    let mut back = Front::new(reverse, pivot);
    let mut memo = HashMap::new();
    let mut seen = vec![0i16; n];
    for (i, &(s, t)) in requests.iter().enumerate().skip(answers.len()) {
        if let Some(answer) = front.decide(&back, s, t) {
            answers.push(answer);
        } else {
            // At most 8192 queries. Opposite signs distinguish the searches.
            let stamp = (i + 1) as i16;
            let answer = memo
                .entry((s, t))
                .or_insert_with(|| front.meets(&mut back, s, t, &mut seen, stamp));
            answers.push(*answer);
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::{forest, solve};

    #[test]
    fn empty_cycles_and_isolates() {
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[vec![]], &[(0, 0)]), [true]);
        let graph = [
            vec![1, 1, 0],
            vec![2],
            vec![1, 3],
            vec![],
            vec![5],
            vec![4],
            vec![6],
            vec![],
        ];
        let queries = [
            (7, 7),
            (0, 3),
            (1, 0),
            (2, 1),
            (3, 2),
            (6, 4),
            (5, 4),
            (4, 3),
            (7, 6),
            (0, 3),
        ];
        let want = [
            true, true, false, true, false, false, true, false, false, true,
        ];
        for end in 0..=queries.len() {
            assert_eq!(solve(&graph, &queries[..end]), want[..end]);
        }
    }

    #[test]
    fn cross_edges_and_last_query_stamp() {
        // Both forests visit destinations before their other possible parents.
        let graph = [
            vec![1, 7, 6, 5, 4, 3, 2],
            vec![],
            vec![1, 4],
            vec![1, 5, 6],
            vec![1, 6],
            vec![1, 7],
            vec![1, 7],
            vec![1],
        ];
        let mut queries = vec![(0, 0); 8192 - 6];
        queries.extend([(3, 4), (3, 7), (2, 5), (3, 4), (3, 7), (2, 7)]);
        let answers = solve(&graph, &queries);
        assert_eq!(answers.len(), 8192);
        assert!(answers[..8192 - 6].iter().all(|&x| x));
        assert_eq!(answers[8192 - 6..], [false, true, false, false, true, true]);
    }

    #[test]
    fn deep_chain_at_graph_limits() {
        let mut graph: Vec<_> = (0..8192).map(|u| vec![(u + 1).min(8191); 6]).collect();
        let queries = [(0, 8191), (8191, 0), (3, 1), (18, 18), (0, 8190)];
        assert_eq!(solve(&graph, &queries), [true, false, false, true, true]);
        graph[8191][0] = 0;
        assert_eq!(solve(&graph, &queries), [true; 5]);
    }

    // Boolean transitive closure for small graphs, using one bit per target.
    fn closure(graph: &[Vec<usize>]) -> Vec<u64> {
        let mut rows = vec![0; graph.len()];
        for (u, edges) in graph.iter().enumerate() {
            rows[u] = 1 << u;
            for &v in edges {
                rows[u] |= 1 << v;
            }
        }
        for k in 0..graph.len() {
            let through = rows[k];
            for row in &mut rows {
                if *row & (1 << k) != 0 {
                    *row |= through;
                }
            }
        }
        rows
    }

    fn draw(seed: &mut u64, bound: usize) -> usize {
        *seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (*seed >> 32) as usize % bound
    }

    #[test]
    fn seeded_all_pairs() {
        for case in 0..256 {
            let mut seed = 0x7c20_65fd_e938_8d4a ^ case;
            let n = 1 + draw(&mut seed, 17);
            let mut graph = vec![Vec::new(); n];
            for (u, edges) in graph.iter_mut().enumerate() {
                let bound = if case % 4 == 0 { 4 } else { n + 1 };
                for _ in 0..draw(&mut seed, bound) {
                    let v = draw(&mut seed, n);
                    match case % 4 {
                        1 if v <= u => continue,
                        2 if v % 2 != u % 2 => continue,
                        _ => edges.push(v),
                    }
                }
            }
            let reach = closure(&graph);
            let mut queries: Vec<_> = (0..n).flat_map(|u| (0..n).map(move |v| (u, v))).collect();
            for i in (1..queries.len()).rev() {
                queries.swap(i, draw(&mut seed, i + 1));
            }
            let short = queries.len().min(4);
            queries.extend_from_within(..short);
            let want: Vec<_> = queries
                .iter()
                .map(|&(u, v)| reach[u] & (1 << v) != 0)
                .collect();
            assert_eq!(solve(&graph, &queries), want, "case {case}");
            assert_eq!(
                solve(&graph, &queries[..short]),
                want[..short],
                "case {case}"
            );

            let slices: Vec<_> = graph.iter().map(Vec::as_slice).collect();
            let labels = forest(&slices, draw(&mut seed, n));
            for &(u, v) in &queries {
                if reach[u] & (1 << v) != 0 {
                    assert!(labels[u].block >= labels[v].block, "case {case}");
                }
            }
        }
    }
}
