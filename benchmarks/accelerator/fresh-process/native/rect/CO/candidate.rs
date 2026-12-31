// Weighted range queries with selective square-root decomposition.

struct Block {
    keys: Vec<i32>,
    prefix: Vec<i64>,
    min: i32,
    max: i32,
    total: i64,
}

impl Block {
    fn build(scratch: &mut [(i32, i32)]) -> Self {
        scratch.sort_unstable_by_key(|row| row.0);
        let mut keys = Vec::with_capacity(scratch.len());
        let mut prefix = Vec::with_capacity(scratch.len() + 1);
        let mut total = 0i64;
        prefix.push(0);
        for &(key, weight) in scratch.iter() {
            keys.push(key);
            total += i64::from(weight);
            prefix.push(total);
        }
        Self {
            min: keys[0],
            max: keys[keys.len() - 1],
            keys,
            prefix,
            total,
        }
    }

    #[inline]
    fn below(&self, bound: i32) -> (usize, i64) {
        if bound <= self.min {
            return (0, 0);
        }
        if bound > self.max {
            return (self.keys.len(), self.total);
        }
        let i = self.keys.partition_point(|&key| key < bound);
        (i, self.prefix[i])
    }
}

#[inline]
fn scan(rows: &[(i32, i32)], lo: i32, hi: i32) -> (u32, i64) {
    let mut count = 0u32;
    let mut sum = 0i64;
    for &(key, weight) in rows {
        let take = (lo <= key) & (key < hi);
        count += u32::from(take);
        sum += if take { i64::from(weight) } else { 0 };
    }
    (count, sum)
}

pub fn solve(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
    // Round the square root down to a power of two, then scale for search costs.
    let shift = (rows.len().max(1).ilog2() / 2 + 2).max(6);
    let width = 1usize << shift;
    let block_count = (rows.len() + width - 1) >> shift;
    let whole = |l: usize, r: usize| {
        let first = (l + width - 1) >> shift;
        // A short final block is complete only at the end of the input.
        let end = if r == rows.len() {
            block_count
        } else {
            r >> shift
        };
        first..end
    };
    let threshold = 2 * shift as i32;
    let mut blocks = Vec::new();
    if rows.len() >= width && requests.len() >= threshold as usize {
        // Count uses of entire blocks with one range addition per request.
        let mut changes = vec![0i32; block_count + 1];
        for &(l, r, lo, hi) in requests {
            let covered = whole(l, r);
            if lo < hi && !covered.is_empty() {
                changes[covered.start] += 1;
                changes[covered.end] -= 1;
            }
        }
        let mut uses = 0;
        let mut scratch = Vec::new();
        blocks.reserve_exact(block_count);
        for (i, chunk) in rows.chunks(width).enumerate() {
            uses += changes[i];
            blocks.push((uses >= threshold).then(|| {
                scratch.clear();
                scratch.extend_from_slice(chunk);
                Block::build(&mut scratch)
            }));
        }
    }

    requests
        .iter()
        .map(|&(l, r, lo, hi)| {
            if l == r || lo >= hi {
                return (0, 0);
            }
            if blocks.is_empty() {
                return scan(&rows[l..r], lo, hi);
            }
            let (mut count, mut sum) = (0u32, 0i64);
            let mut cursor = l;
            for i in whole(l, r) {
                if let Some(block) = &blocks[i] {
                    let start = i << shift;
                    if cursor < start {
                        let (c, s) = scan(&rows[cursor..start], lo, hi);
                        count += c;
                        sum += s;
                    }
                    let (a, sa) = block.below(lo);
                    let (b, sb) = block.below(hi);
                    count += (b - a) as u32;
                    sum += sb - sa;
                    cursor = start + block.keys.len();
                }
            }
            // The cursor also covers intervening blocks that were never indexed.
            let (c, s) = scan(&rows[cursor..r], lo, hi);
            (count + c, sum + s)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn check(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) {
        let expected: Vec<_> = requests
            .iter()
            .map(|&(l, r, lo, hi)| {
                let mut answer = (0u32, 0i64);
                for &(key, weight) in &rows[l..r] {
                    if (lo..hi).contains(&key) {
                        answer.0 += 1;
                        answer.1 += i64::from(weight);
                    }
                }
                answer
            })
            .collect();
        assert_eq!(solve(rows, requests), expected);
    }

    #[test]
    fn endpoints_and_ties() {
        const MIN: i32 = i32::MIN;
        const MAX: i32 = i32::MAX;
        let rows = [(MIN, MIN), (-3, 7), (-3, -8), (0, 0), (9, MAX), (MAX, -41)];
        let requests = [
            (0, 6, MIN, MAX),
            (1, 5, -3, 0),
            (2, 5, -3, 9),
            (0, 1, MIN, MIN + 1),
            (4, 6, 9, MAX),
            (0, 6, MAX, MIN),
            (6, 6, MIN, MAX),
            (1, 4, -3, -3),
        ];
        assert_eq!(
            solve(&rows, &requests),
            vec![
                (5, -2),
                (2, -1),
                (2, -8),
                (1, i64::from(MIN)),
                (1, i64::from(MAX)),
                (0, 0),
                (0, 0),
                (0, 0),
            ]
        );
        check(&[], &[]);
        check(&[], &[(0, 0, MIN, MAX)]);
        check(&rows, &[]);
        check(&rows[5..], &[(0, 1, MIN, MAX)]);
    }

    #[test]
    fn extreme_keys_at_block_boundaries() {
        let bounds = [i32::MIN, i32::MIN + 1, -1, 0, 1, i32::MAX - 1, i32::MAX];
        for n in [63, 64, 65, 1023, 1024, 1025] {
            let rows: Vec<_> = (0..n)
                .map(|i| (bounds[i % bounds.len()], i as i32 - 200))
                .collect();
            let mut queries = Vec::new();
            for lo in bounds {
                for hi in bounds {
                    queries.push((0, n, lo, hi));
                    queries.push((1, n - 1, lo, hi));
                }
            }
            check(&rows, &queries);
        }
    }

    #[test]
    fn indexed_and_unindexed_gaps() {
        let rows: Vec<_> = (0..519).map(|i| (i % 11 - 5, (i - 200) * 17)).collect();
        let mut requests = vec![(64, 128, -2, 2); 12];
        requests.extend([(256, 384, -5, 5); 20]);
        requests.extend([(448, 512, 0, 4); 15]);
        requests.extend([
            (19, 519, -3, 4),
            (0, 519, -6, 6),
            (63, 257, -4, -3),
            (129, 321, 2, 1),
            (65, 130, -10, 10),
            (127, 128, 0, 1),
            (128, 448, -9, -5),
            (1, 512, 6, 7),
            (519, 519, 0, 9),
        ]);
        check(&rows, &requests);
        for copies in [11, 12, 13] {
            check(&rows, &vec![(0, 519, -2, 3); copies]);
        }
    }

    #[test]
    fn wide_sums_and_constant_blocks() {
        for weight in [i32::MIN, i32::MAX] {
            let rows = [(4, weight); 513];
            let requests = [(0, 513, 4, 5), (1, 512, 3, 4), (0, 512, 5, 6)].repeat(20);
            check(&rows, &requests);
            assert_eq!(solve(&rows, &requests)[0], (513, 513 * i64::from(weight)));
        }
    }

    struct Draw(u64);

    impl Draw {
        fn next(&mut self) -> u32 {
            self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1);
            (self.0 >> 32) as u32
        }

        fn number(&mut self) -> i32 {
            match self.next() % 8 {
                0 => i32::MIN,
                1 => i32::MAX,
                2 | 3 => self.next() as i32,
                _ => (self.next() % 17) as i32 - 8,
            }
        }
    }

    #[test]
    fn differential() {
        for seed in 0..256 {
            let mut rng = Draw(seed);
            let n = (rng.next() % 521) as usize;
            let rows: Vec<_> = (0..n).map(|_| (rng.number(), rng.number())).collect();
            let mut requests = Vec::new();
            for i in 0..96 {
                let a = rng.next() as usize % (n + 1);
                let b = rng.next() as usize % (n + 1);
                let (l, r) = if i % 2 == 0 {
                    (0, n)
                } else {
                    (a.min(b), a.max(b))
                };
                let x = rng.number();
                let y = rng.number();
                let (lo, hi) = if i % 3 == 0 {
                    (x, y)
                } else {
                    (x.min(y), x.max(y))
                };
                requests.push((l, r, lo, hi));
            }
            check(&rows, &requests);
        }
    }
}
