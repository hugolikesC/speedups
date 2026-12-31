use std::collections::VecDeque;

// State zero is the root. A missing edge or output is also encoded as zero.
#[derive(Default)]
struct Node {
    first: u32,
    sibling: u32,
    fail: u32,
    output: u32,
    dense: u16,
    degree: u8,
    byte: u8,
}

#[derive(Default)]
struct Terminal {
    suffix: u32,
    total: u32,
    pending: u32,
}

struct Automaton {
    nodes: Vec<Node>,
    rows: Vec<[u32; 256]>,
    words: Vec<Terminal>,
}

impl Automaton {
    fn new(letters: usize) -> Self {
        let mut nodes = Vec::with_capacity(letters + 1);
        nodes.push(Node {
            dense: 1,
            ..Node::default()
        });
        Self {
            nodes,
            rows: vec![[0; 256]],
            words: vec![Terminal::default()],
        }
    }

    fn edge(&self, state: u32, byte: u8) -> u32 {
        let node = &self.nodes[state as usize];
        if node.dense != 0 {
            return self.rows[node.dense as usize - 1][byte as usize];
        }
        let mut child = node.first;
        while child != 0 {
            let next = &self.nodes[child as usize];
            if next.byte == byte {
                return child;
            }
            child = next.sibling;
        }
        0
    }

    fn insert(&mut self, word: &[u8]) -> usize {
        let mut state = 0;
        for &byte in word {
            let child = self.edge(state, byte);
            if child != 0 {
                state = child;
                continue;
            }
            let id = self.nodes.len() as u32;
            self.nodes.push(Node {
                byte,
                sibling: self.nodes[state as usize].first,
                ..Node::default()
            });
            let parent = &mut self.nodes[state as usize];
            parent.first = id;
            if parent.dense != 0 {
                self.rows[parent.dense as usize - 1][byte as usize] = id;
            } else {
                parent.degree += 1;
                // Nine children consume at least eight units of the leaf budget.
                if parent.degree == 9 {
                    parent.dense = (self.rows.len() + 1) as u16;
                    let mut row = [0; 256];
                    let mut at = id;
                    while at != 0 {
                        let node = &self.nodes[at as usize];
                        row[node.byte as usize] = at;
                        at = node.sibling;
                    }
                    self.rows.push(row);
                }
            }
            state = id;
        }
        let terminal = &mut self.nodes[state as usize].output;
        if *terminal == 0 {
            *terminal = self.words.len() as u32;
            self.words.push(Terminal::default());
        }
        *terminal as usize
    }

    fn advance(&self, mut state: u32, byte: u8) -> u32 {
        while state != 0 {
            let child = self.edge(state, byte);
            if child != 0 {
                return child;
            }
            state = self.nodes[state as usize].fail;
        }
        self.rows[0][byte as usize]
    }

    fn link(&mut self) {
        let mut queue = VecDeque::from([0u32]);
        while let Some(state) = queue.pop_front() {
            let parent = &self.nodes[state as usize];
            let fallback = parent.fail;
            let mut child = parent.first;
            while child != 0 {
                let byte = self.nodes[child as usize].byte;
                let fail = if state == 0 {
                    0
                } else {
                    self.advance(fallback, byte)
                };
                let suffix = self.nodes[fail as usize].output;
                let node = &mut self.nodes[child as usize];
                node.fail = fail;
                if node.output == 0 {
                    node.output = suffix;
                } else {
                    self.words[node.output as usize].suffix = suffix;
                }
                queue.push_back(child);
                child = node.sibling;
            }
        }
    }
}

// Between boundaries, equal longest matches share a single suffix walk.
fn flush(words: &mut [Terminal], touched: &mut Vec<u32>) {
    for mut id in touched.drain(..) {
        let hits = std::mem::take(&mut words[id as usize].pending);
        while id != 0 {
            let word = &mut words[id as usize];
            word.total += hits;
            id = word.suffix;
        }
    }
}

// A large dictionary can cost more to build than checking a few possible
// starts. Use this shortcut only when the entire occurrence list fits.
#[derive(Clone, Default)]
struct Pair {
    positions: [u32; 4],
    count: usize,
}

fn pair_index(bytes: &[u8]) -> usize {
    u16::from_be_bytes([bytes[0], bytes[1]]) as usize
}

fn resolve_rare(
    data: &[u8],
    requests: &[(usize, usize, Vec<u8>)],
    active: &mut Vec<usize>,
    answers: &mut [u32],
) {
    let mut pairs = vec![Pair::default(); 1 << 16];
    for (i, bytes) in data.windows(2).enumerate() {
        let pair = &mut pairs[pair_index(bytes)];
        if let Some(slot) = pair.positions.get_mut(pair.count) {
            *slot = i as u32;
        }
        pair.count += 1;
    }
    active.retain(|&i| {
        let (l, r, ref word) = requests[i];
        if word.len() < 2 {
            return true;
        }
        for offset in [0, word.len() - 2] {
            let pair = &pairs[pair_index(&word[offset..])];
            if pair.count <= pair.positions.len() {
                for &pos in &pair.positions[..pair.count] {
                    let pos = pos as usize;
                    if pos >= l + offset
                        && pos - offset + word.len() <= r
                        && data[pos - offset..].starts_with(word)
                    {
                        answers[i] += 1;
                    }
                }
                return false;
            }
        }
        true
    });
}

pub fn solve(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
    let mut answers = vec![0; requests.len()];
    let mut active = Vec::new();
    let mut letters = 0;
    let (mut begin, mut end) = (data.len(), 0);
    for (i, &(l, r, ref word)) in requests.iter().enumerate() {
        if r - l < word.len() {
            continue;
        }
        if requests.len() <= 2 || r - l - word.len() < 16 {
            answers[i] = data[l..r]
                .windows(word.len())
                .filter(|part| *part == word.as_slice())
                .count() as u32;
            continue;
        }
        active.push(i);
        letters += word.len();
        begin = begin.min(l);
        end = end.max(r);
    }
    if letters > data.len() + (1 << 16) {
        resolve_rare(data, requests, &mut active, &mut answers);
        letters = active.iter().map(|&i| requests[i].2.len()).sum();
    }
    if active.is_empty() {
        return answers;
    }

    let mut ac = Automaton::new(letters);
    let mut heads = vec![0usize; end - begin + 1];
    let mut events = Vec::with_capacity(2 * active.len() + 1);
    events.push((0, 0, 0));
    for i in active {
        let (l, r, ref word) = requests[i];
        let id = ac.insert(word);
        // Subtract the prefix before the first possible exclusive match end.
        for boundary in [l + word.len() - 1, r] {
            let head = &mut heads[boundary - begin];
            events.push((*head, i, id));
            *head = events.len() - 1;
        }
    }
    ac.link();
    let mut state = 0;
    let mut touched = Vec::new();
    // At begin all totals and saved lower bounds are already zero.
    for (&byte, &event) in data[begin..end].iter().zip(&heads[1..]) {
        state = ac.advance(state, byte);
        let id = ac.nodes[state as usize].output;
        if id != 0 {
            let word = &mut ac.words[id as usize];
            if word.pending == 0 {
                touched.push(id);
            }
            word.pending += 1;
        }
        if event != 0 {
            flush(&mut ac.words, &mut touched);
            let mut cursor = event;
            while cursor != 0 {
                let (next, i, id) = events[cursor];
                // First event saves the total. Second event takes the difference.
                answers[i] = ac.words[id].total - answers[i];
                cursor = next;
            }
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn direct(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
        requests
            .iter()
            .map(|(l, r, word)| (*l..*r).filter(|&i| data[i..*r].starts_with(word)).count() as u32)
            .collect()
    }

    #[test]
    fn boundaries_and_overlaps() {
        assert_eq!(solve(&[], &[]), Vec::<u32>::new());
        assert_eq!(solve(&[], &[(0, 0, vec![0])]), [0]);
        assert_eq!(solve(b"aaaaa", &[(0, 5, b"aaa".to_vec())]), [3]);
        let data = b"ab".repeat(50);
        let requests = [
            (0, 100, b"aba".to_vec()),
            (0, 100, b"ba".to_vec()),
            (1, 99, b"ab".to_vec()),
            (0, 99, b"a".to_vec()),
            (2, 100, b"aba".to_vec()),
            (0, 2, b"aba".to_vec()),
            (0, 100, b"aba".to_vec()),
            (14, 14, b"b".to_vec()),
        ];
        assert_eq!(solve(&data, &requests), [49, 49, 48, 50, 48, 0, 49, 0]);
    }

    #[test]
    fn all_bytes_and_branching() {
        let data: Vec<_> = (0..=255u8).flat_map(|b| [255, b, 0]).collect();
        let mut requests = vec![];
        for b in 0..=255u8 {
            requests.push((10, data.len() - 7, vec![255, b]));
            requests.push((10, data.len() - 7, vec![b]));
        }
        assert_eq!(solve(&data, &requests), direct(&data, &requests));
    }

    #[test]
    fn rare_pairs_and_automaton_together() {
        let mut data = vec![0; 96];
        for _ in 0..4 {
            data.extend(1u8..=64);
        }
        data.extend([1, 2]);
        data.extend([0; 96]);
        let n = data.len();
        let mut requests = vec![(0, n, vec![0]), (0, n, vec![1, 2]), (0, n, vec![2, 3])];
        // Four copies of a pair fit the index. Five require the automaton.
        for i in 0..1100 {
            let mut word = match i % 5 {
                0 => vec![0; 64],
                1 => data[64..128].to_vec(),
                2 | 3 => data[120..184].to_vec(),
                _ => vec![255; 64],
            };
            if i % 5 == 3 {
                word[27] ^= 128;
            }
            let l = [0, 64, 65, 120, 121, 159][i % 6];
            let r = [n, 311, 312, 313][i % 4];
            requests.push((l, r, word));
        }
        assert_eq!(solve(&data, &requests), direct(&data, &requests));
    }

    #[test]
    fn dense_overlaps_and_duplicate_queries() {
        let data = vec![0; 131072];
        let n = data.len();
        let mut requests: Vec<_> = (1..=64).map(|m| (0, n, vec![0; m])).collect();
        requests.resize(32768, (0, n, vec![0]));
        let answers = solve(&data, &requests);
        assert_eq!(answers.len(), requests.len());
        for (answer, (_, _, word)) in answers.iter().zip(&requests) {
            assert_eq!(*answer as usize, n + 1 - word.len());
        }
    }

    #[test]
    fn differential() {
        for seed in 1..=240u64 {
            let mut state = seed;
            let mut pick = |n: usize| {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                ((state >> 32) as usize) % n
            };
            let alphabet = [1, 2, 5, 32, 256][seed as usize % 5];
            let n = pick(193);
            let data: Vec<u8> = (0..n).map(|_| pick(alphabet) as u8).collect();
            let mut queries = Vec::new();
            for j in 0..pick(41) {
                let a = pick(n + 1);
                let b = pick(n + 1);
                let (l, r) = if j % 3 == 0 {
                    (0, n)
                } else {
                    (a.min(b), a.max(b))
                };
                let m = 1 + pick(if j % 2 == 0 { 64 } else { 6 });
                let word = if j % 4 != 0 && m <= n {
                    let at = pick(n - m + 1);
                    data[at..at + m].to_vec()
                } else {
                    (0..m).map(|_| pick(alphabet) as u8).collect()
                };
                queries.push((l, r, word));
            }
            assert_eq!(
                solve(&data, &queries),
                direct(&data, &queries),
                "seed {seed}"
            );
        }
    }
}
