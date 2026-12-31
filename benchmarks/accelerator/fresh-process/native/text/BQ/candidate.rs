// Offline overlapping substring counts with a sparse failure automaton.

#[derive(Default)]
struct State {
    first: u32,
    fail: u32,
    degree: u16,
    report: u16,
    label: u8,
}

struct Machine {
    nodes: Vec<State>,
    root: [u32; 256],
}

impl Machine {
    #[inline]
    fn step(&self, mut at: u32, byte: u8) -> u32 {
        while at != 0 {
            let state = &self.nodes[at as usize];
            let first = state.first as usize;
            if state.degree == 1 {
                if self.nodes[first].label == byte {
                    return state.first;
                }
            } else if state.degree > 1 {
                let edges = &self.nodes[first..first + state.degree as usize];
                if let Ok(i) = edges.binary_search_by_key(&byte, |node| node.label) {
                    return state.first + i as u32;
                }
            }
            at = state.fail;
        }
        self.root[byte as usize]
    }

    // Each live prefix owns a contiguous range of distinct sorted words.
    // Breadth-first construction completes all shallower edges before use.
    fn build(words: &[&[u8]]) -> (Self, Vec<Vec<usize>>) {
        let cap = 1 + words.iter().map(|word| word.len()).sum::<usize>();
        let mut machine = Self {
            nodes: Vec::with_capacity(cap),
            root: [0; 256],
        };
        machine.nodes.push(State::default());
        let mut children = vec![Vec::new(); words.len() + 1];
        let mut layer = vec![(0u32, 0, words.len())];
        let mut next = Vec::new();
        let mut depth = 0;
        while !layer.is_empty() {
            for (parent, mut i, end) in layer.drain(..) {
                let base = machine.nodes.len();
                while i < end {
                    let label = words[i][depth];
                    let mut j = i + 1;
                    while j < end && words[j][depth] == label {
                        j += 1;
                    }
                    let id = machine.nodes.len() as u32;
                    let fail = if parent == 0 {
                        machine.root[label as usize] = id;
                        0
                    } else {
                        machine.step(machine.nodes[parent as usize].fail, label)
                    };
                    let mut report = machine.nodes[fail as usize].report;
                    // A word ending at this prefix sorts before every extension.
                    if words[i].len() == depth + 1 {
                        children[report as usize].push(i + 1);
                        report = (i + 1) as u16;
                        i += 1;
                    }
                    machine.nodes.push(State {
                        label,
                        fail,
                        report,
                        ..State::default()
                    });
                    if i < j {
                        next.push((id, i, j));
                    }
                    i = j;
                }
                let degree = machine.nodes.len() - base;
                let state = &mut machine.nodes[parent as usize];
                state.first = base as u32;
                state.degree = degree as u16;
            }
            std::mem::swap(&mut layer, &mut next);
            depth += 1;
        }
        (machine, children)
    }
}

// Number only trees containing a proper suffix relation. An isolated
// terminal keeps a direct counter and has interval (0, 0).
fn intervals(children: &[Vec<usize>]) -> (Vec<(usize, usize)>, usize) {
    let mut bounds = vec![(0, 0); children.len()];
    let mut stack = Vec::new();
    let mut time = 0;
    for &root in &children[0] {
        if children[root].is_empty() {
            continue;
        }
        stack.push((root, false));
        while let Some((v, leave)) = stack.pop() {
            if leave {
                bounds[v].1 = time;
            } else {
                bounds[v].0 = time;
                time += 1;
                stack.push((v, true));
                stack.extend(children[v].iter().map(|&w| (w, false)));
            }
        }
    }
    (bounds, time)
}

fn prefix(bit: &[u32], mut i: usize) -> u32 {
    let mut total = 0;
    while i > 0 {
        total += bit[i];
        i &= i - 1;
    }
    total
}

fn direct(text: &[u8], word: &[u8]) -> u32 {
    text.windows(word.len())
        .filter(|&part| part == word)
        .count() as u32
}

pub fn solve(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
    let mut answers = vec![0; requests.len()];
    let mut order = Vec::new();
    let (mut start, mut end) = (data.len(), 0);
    let mut work = 0u64;
    for (i, (l, r, word)) in requests.iter().enumerate() {
        if r - l < word.len() {
            continue;
        }
        let starts = r - l - word.len() + 1;
        if starts <= 8 {
            answers[i] = direct(&data[*l..*r], word);
            continue;
        }
        start = start.min(*l);
        end = end.max(*r);
        work += starts as u64;
        order.push(i);
    }
    if order.is_empty() {
        return answers;
    }
    // Avoid building a trie for a few queries or widely separated windows.
    if work <= 2 * (end - start) as u64 {
        for i in order {
            let (l, r, word) = &requests[i];
            answers[i] = direct(&data[*l..*r], word);
        }
        return answers;
    }

    // Event 2*i stores the lower prefix count. Event 2*i+1 subtracts it.
    let nil = 2 * requests.len();
    let mut heads = vec![nil; end - start + 1];
    let mut links = vec![(nil, 0); nil];
    let mut words = Vec::new();
    order.sort_unstable_by_key(|&i| requests[i].2.as_slice());
    for i in order {
        let (l, r, word) = &requests[i];
        if words.last().copied() != Some(word.as_slice()) {
            words.push(word.as_slice());
        }
        let id = words.len();
        for (event, t) in [(2 * i, l + word.len() - 1), (2 * i + 1, *r)] {
            // The first possible match in this scan ends at start + word.len().
            if t < start + word.len() {
                continue;
            }
            let head = &mut heads[t - start];
            links[event] = (*head, id);
            *head = event;
        }
    }

    let (machine, children) = Machine::build(&words);
    let (bounds, size) = intervals(&children);
    let mut bit = vec![0u32; size + 1];
    let mut counts = vec![0u32; words.len() + 1];
    let mut state = 0;
    for (pos, &byte) in data[start..end].iter().enumerate() {
        state = machine.step(state, byte);
        let hit = machine.nodes[state as usize].report as usize;
        if hit != 0 {
            let (left, right) = bounds[hit];
            if right == 0 {
                counts[hit] += 1;
            } else {
                let mut i = left + 1;
                while i <= size {
                    bit[i] += 1;
                    i += i & i.wrapping_neg();
                }
            }
        }
        let mut event = heads[pos + 1];
        while event != nil {
            let (next, id) = links[event];
            let (left, right) = bounds[id];
            let total = if right == 0 {
                counts[id]
            } else {
                prefix(&bit, right) - prefix(&bit, left)
            };
            let answer = &mut answers[event / 2];
            *answer = if event % 2 == 0 {
                total
            } else {
                total - *answer
            };
            event = next;
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    type Query = (usize, usize, Vec<u8>);

    fn oracle(text: &[u8], requests: &[Query]) -> Vec<u32> {
        requests
            .iter()
            .map(|(l, r, word)| {
                let mut count = 0;
                for i in *l..*r {
                    if i + word.len() <= *r && text[i..i + word.len()] == word[..] {
                        count += 1;
                    }
                }
                count
            })
            .collect()
    }

    #[test]
    fn overlaps_and_boundaries() {
        assert_eq!(solve(b"", &[]), Vec::<u32>::new());
        assert_eq!(solve(b"", &[(0, 0, vec![0])]), [0]);
        let text = b"aaaaaaaaaaaaaaaa";
        let queries = [
            (0, 16, b"a".to_vec()),
            (0, 16, b"aa".to_vec()),
            (1, 16, b"aa".to_vec()),
            (4, 15, b"aaa".to_vec()),
            (0, 16, b"aaaa".to_vec()),
            (4, 15, b"aaa".to_vec()),
            (12, 16, b"aaaa".to_vec()),
            (0, 16, b"b".to_vec()),
            (2, 2, b"a".to_vec()),
            (0, 16, vec![b'a'; 17]),
        ];
        assert_eq!(solve(text, &queries), [16, 15, 14, 9, 13, 9, 1, 0, 0, 0]);
        assert_eq!(solve(b"ababa", &[(0, 5, b"aba".to_vec())]), [2]);
        let sparse = [(0, 13, vec![7; 3]), (90, 100, vec![7; 2])];
        assert_eq!(solve(&[7; 100], &sparse), [11, 9]);
    }

    #[test]
    fn deep_suffixes_and_large_counts() {
        let queries: Vec<Query> = (1..=64).map(|k| (7, 174, vec![0; k])).collect();
        let text = vec![0; 180];
        assert_eq!(solve(&text, &queries), oracle(&text, &queries));
        let n = 131072;
        let long = vec![255; n];
        let queries = [
            (0, n, vec![255]),
            (0, n, vec![255; 64]),
            (5, n, vec![255; 32]),
        ];
        assert_eq!(solve(&long, &queries), [131072, 131009, 131036]);
    }

    #[test]
    fn inherited_reports_and_cropped_windows() {
        // The nonterminal "xab" reports "ab" and its suffix "b".
        let text = b"---xabxabxabxabxabxab---";
        let queries = [
            (3, 21, b"xabad".to_vec()),
            (3, 21, b"ab".to_vec()),
            (3, 21, b"b".to_vec()),
            (5, 21, b"ab".to_vec()),
            (3, 20, b"b".to_vec()),
            (5, 20, b"ab".to_vec()),
        ];
        assert_eq!(solve(text, &queries), [0, 6, 6, 5, 5, 4]);
    }

    #[test]
    fn maximum_terminal_and_request_ids() {
        let text = [127, 255].repeat(10);
        let queries: Vec<Query> = (0u16..32768)
            .map(|id| (0, text.len(), id.to_be_bytes().to_vec()))
            .collect();
        let got = solve(&text, &queries);
        assert_eq!(got.len(), 32768);
        assert_eq!(got[32767], 10);
        assert!(got[..32767].iter().all(|&count| count == 0));
    }

    #[test]
    fn all_bytes_and_wide_nodes() {
        let mut text = Vec::new();
        for x in 0..=255 {
            text.extend([42, x]);
        }
        let mut queries = Vec::new();
        for x in 0..=255 {
            queries.push((0, text.len(), vec![42, x]));
            queries.push((0, text.len(), vec![x]));
            queries.push((1, text.len() - 1, vec![x, 42]));
        }
        assert_eq!(solve(&text, &queries), oracle(&text, &queries));
    }

    fn draw(seed: &mut u64, bound: usize) -> usize {
        *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
        ((*seed >> 32) as usize) % bound
    }

    #[test]
    fn differential() {
        for seed in 1..=240 {
            let mut rng = seed;
            let n = draw(&mut rng, 123);
            let alphabet = [1, 2, 4, 7, 32, 256][draw(&mut rng, 6)];
            let data: Vec<_> = (0..n).map(|_| draw(&mut rng, alphabet) as u8).collect();
            let mut queries: Vec<Query> = Vec::new();
            for i in 0..48 {
                let a = draw(&mut rng, n + 1);
                let b = draw(&mut rng, n + 1);
                let (l, r) = if i % 3 == 0 {
                    (0, n)
                } else {
                    (a.min(b), a.max(b))
                };
                let word = if i % 5 == 4 {
                    queries[i - 1].2.clone()
                } else if n > 0 && i % 4 != 3 {
                    let offset = draw(&mut rng, n);
                    let len = 1 + draw(&mut rng, (n - offset).min(64));
                    data[offset..offset + len].to_vec()
                } else {
                    let len = 1 + draw(&mut rng, 64);
                    (0..len).map(|_| draw(&mut rng, alphabet) as u8).collect()
                };
                queries.push((l, r, word));
            }
            assert_eq!(
                solve(&data, &queries),
                oracle(&data, &queries),
                "seed {seed}"
            );
        }
    }
}
