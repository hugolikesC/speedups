const WIDTH: usize = 16;
const EMPTY: (i32, i32, i64) = (i32::MAX, i32::MIN, 0);

#[inline]
fn scan(part: &[i32]) -> (i32, i32, i64) {
    part.iter().fold(EMPTY, |(lo, hi, sum), &v| {
        (lo.min(v), hi.max(v), sum + i64::from(v))
    })
}

fn first_block(left: usize) -> usize {
    (left + WIDTH - 1) / WIDTH
}

struct Node {
    key: i32,
    link: usize,
}

// A live node links backward down the monotone stack. Once popped,
// the same slot links forward to the block that superseded it.
struct MinStack {
    nodes: Vec<Node>,
}

impl MinStack {
    fn new(blocks: usize) -> Self {
        let mut nodes = Vec::with_capacity(blocks + 1);
        nodes.push(Node {
            key: i32::MIN,
            link: 0,
        });
        Self { nodes }
    }

    fn push(&mut self, key: i32) {
        let id = self.nodes.len();
        let mut top = id - 1;
        while self.nodes[top].key > key {
            let previous = self.nodes[top].link;
            self.nodes[top].link = id;
            top = previous;
        }
        self.nodes.push(Node { key, link: top });
    }

    fn minimum_from(&mut self, mut id: usize) -> i32 {
        while self.nodes[id].link > id {
            let next = self.nodes[id].link;
            // Halve the path without following a live backward link.
            let jump = next.max(self.nodes[next].link);
            self.nodes[id].link = jump;
            id = jump;
        }
        self.nodes[id].key
    }
}

pub fn solve(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
    let mut base = values.len() / WIDTH;
    let mut end = 0;
    let mut visits = 0;
    for &(l, r) in requests {
        if r - l >= 2 * WIDTH {
            let a = first_block(l);
            let b = r / WIDTH;
            base = base.min(a);
            end = end.max(b);
            visits += b - a;
        }
    }

    // For sparse requests it can take less work to scan the slices directly.
    if visits == 0 || visits <= 2 * (end - base) {
        return requests.iter().map(|&(l, r)| scan(&values[l..r])).collect();
    }

    let blocks = end - base;
    // Request indices form a list at each right boundary, terminated by q.
    let q = requests.len();
    let mut head = vec![q; blocks + 1];
    let mut next = vec![q; q];
    let mut answers = vec![EMPTY; q];
    for (i, &(l, r)) in requests.iter().enumerate() {
        if r - l < 2 * WIDTH {
            answers[i] = scan(&values[l..r]);
        } else {
            let b = r / WIDTH - base;
            next[i] = head[b];
            head[b] = i;
        }
    }

    let mut low = MinStack::new(blocks);
    let mut high = MinStack::new(blocks);
    let mut prefix = vec![0i64; blocks + 1];
    for b in 1..=blocks {
        let stop = (base + b) * WIDTH;
        let (lo, hi, sum) = scan(&values[stop - WIDTH..stop]);
        low.push(lo);
        high.push(!hi); // Complement reverses signed order even at i32::MIN.
        prefix[b] = prefix[b - 1] + sum;

        let mut i = head[b];
        while i < q {
            let (l, r) = requests[i];
            let a = first_block(l) - base;
            let left = scan(&values[l..(base + a) * WIDTH]);
            let right = scan(&values[stop..r]);
            answers[i] = (
                left.0.min(right.0).min(low.minimum_from(a + 1)),
                left.1.max(right.1).max(!high.minimum_from(a + 1)),
                left.2 + right.2 + prefix[b] - prefix[a],
            );
            i = next[i];
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::{solve, WIDTH};

    fn verify(data: &[i32], queries: &[(usize, usize)]) {
        let expected: Vec<_> = queries
            .iter()
            .map(|&(l, r)| {
                let s = &data[l..r];
                let lo = s.iter().min().copied().unwrap_or(i32::MAX);
                let hi = s.iter().max().copied().unwrap_or(i32::MIN);
                let sum = s.iter().map(|&x| i64::from(x)).sum::<i64>();
                (lo, hi, sum)
            })
            .collect();
        assert_eq!(solve(data, queries), expected);
    }

    #[test]
    fn examples() {
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0)]), vec![(i32::MAX, i32::MIN, 0)]);
        let a = [7, -4, 9, -4, 0];
        assert_eq!(
            solve(&a, &[(1, 4), (3, 3), (0, 5), (0, 1), (1, 4)]),
            vec![
                (-4, 9, 1),
                (i32::MAX, i32::MIN, 0),
                (-4, 9, 8),
                (7, 7, 7),
                (-4, 9, 1)
            ]
        );
        verify(&[i32::MAX; 65], &[(1, 65), (0, 64), (62, 62)]);
    }

    #[test]
    fn every_pair_of_boundaries() {
        let a: Vec<_> = (0..103).map(|i| (i * 13) % 83 - 42).collect();
        let queries: Vec<_> = (0..=a.len())
            .flat_map(|l| (l..=a.len()).rev().map(move |r| (l, r)))
            .collect();
        verify(&a, &queries);
    }

    #[test]
    fn all_six_block_orders_with_three_levels() {
        let queries: Vec<_> = (0..6)
            .flat_map(|l| ((l + 1)..=6).map(move |r| (l * WIDTH, r * WIDTH)))
            .collect();
        for mut digits in 0..729 {
            let mut a = [0; 6 * WIDTH];
            for chunk in a.chunks_exact_mut(WIDTH) {
                chunk.fill(digits % 3 - 1);
                digits /= 3;
            }
            verify(&a, &queries);
        }
    }

    #[test]
    fn offset_chains_and_extremes() {
        let mut q = vec![(39, 1019); 12];
        for i in 0..58 {
            q.push((33 + i * 16, 1008));
            q.push((33, 64 + i * 16));
        }
        let mut a: Vec<i32> = (0..1025).collect();
        verify(&a, &q);
        a.reverse();
        verify(&a, &q);
        a.fill(i32::MIN);
        verify(&a, &q);
        a.fill(i32::MAX);
        verify(&a, &q);
        a[47] = i32::MIN;
        a[977] = i32::MIN;
        verify(&a, &q);
    }

    #[test]
    fn seeded_batches() {
        for seed in 1..=256u64 {
            let mut state = seed;
            let mut draw = || {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                (state >> 32) as u32
            };
            let n = draw() as usize % 273;
            let data: Vec<_> = (0..n)
                .map(|_| match seed % 3 {
                    0 => draw() as i32,
                    1 => (draw() % 13) as i32 - 6,
                    _ => match draw() % 10 {
                        0 => i32::MIN,
                        1 => i32::MAX,
                        _ => draw() as i32,
                    },
                })
                .collect();
            let q = draw() % 75;
            let queries: Vec<_> = (0..q)
                .map(|_| {
                    let l = draw() as usize % (n + 1);
                    let r = draw() as usize % (n + 1);
                    (l.min(r), l.max(r))
                })
                .collect();
            verify(&data, &queries);
        }
    }
}
