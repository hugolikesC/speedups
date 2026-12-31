// Difference of two Fenwick prefixes. Stop at their common ancestor.
fn between(tree: &[(u32, i64)], mut lo: usize, mut hi: usize) -> (u32, i64) {
    let (mut count, mut sum) = (0, 0);
    while hi > lo {
        let (c, w) = tree[hi - 1];
        count += c;
        sum += w;
        hi &= hi - 1;
    }
    // The last block added contains lo and starts at the new hi. Its
    // power-of-two alignment makes the prefix walk from lo land on hi.
    while lo > hi {
        let (c, w) = tree[lo - 1];
        count -= c;
        sum -= w;
        lo &= lo - 1;
    }
    (count, sum)
}

pub fn solve(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
    // Directly scan short windows and batches costing at most three passes
    // over the span of the remaining windows. These are setup heuristics.
    const SHORT: usize = 32;
    let mut answers = vec![(0, 0); requests.len()];
    let (mut start, mut stop) = (rows.len(), 0);
    let mut visits = 0u64;
    let mut pending = 0;
    if requests.len() > 3 {
        for &(l, r, lo, hi) in requests {
            if lo < hi && r - l > SHORT {
                start = start.min(l);
                stop = stop.max(r);
                visits += (r - l) as u64;
                pending += 1;
            }
        }
    }
    if pending != 0 && visits <= 3 * (stop - start) as u64 {
        pending = 0;
    }
    let mut endpoints = Vec::with_capacity(2 * pending);
    for (i, &(l, r, lo, hi)) in requests.iter().enumerate() {
        if l == r || lo >= hi {
            continue;
        }
        if pending == 0 || r - l <= SHORT {
            let (mut count, mut sum) = (0, 0);
            for &(key, weight) in &rows[l..r] {
                if lo <= key && key < hi {
                    count += 1;
                    sum += i64::from(weight);
                }
            }
            answers[i] = (count, sum);
        } else {
            endpoints.push((lo, 2 * i));
            endpoints.push((hi, 2 * i + 1));
        }
    }
    if endpoints.is_empty() {
        return answers;
    }

    // Compress keys by the cuts the requests can distinguish. Each endpoint
    // also represents an event at l (even) or r (odd), linked by position.
    endpoints.sort_unstable_by_key(|e| e.0);
    let mut cuts = Vec::with_capacity(endpoints.len());
    let mut heads = vec![usize::MAX; stop - start + 1];
    let mut next = vec![usize::MAX; 2 * requests.len()];
    let mut rank = vec![0; 2 * requests.len()];
    for (cut, e) in endpoints {
        if cuts.last() != Some(&cut) {
            cuts.push(cut);
        }
        rank[e] = cuts.len() - 1;
        let (l, r, _, _) = requests[e / 2];
        let pos = if e % 2 == 0 { l - start } else { r - start };
        next[e] = heads[pos];
        heads[pos] = e;
    }

    let bins = cuts.len() - 1;
    let mut tree = vec![(0, 0); bins];
    let mut active = 0usize;
    for (pos, mut event) in heads.into_iter().enumerate() {
        // All events at this position precede the corresponding row.
        while event != usize::MAX {
            let i = event / 2;
            let (count, sum) = between(&tree, rank[2 * i], rank[2 * i + 1]);
            if event % 2 == 0 {
                answers[i] = (count, sum);
                active += 1;
            } else {
                answers[i] = (count - answers[i].0, sum - answers[i].1);
                active -= 1;
            }
            event = next[event];
        }
        // Gap rows would cancel in every later prefix difference.
        // At the final position every interval has closed.
        if active == 0 {
            continue;
        }
        let (key, weight) = rows[start + pos];
        if key >= cuts[0] && key < cuts[bins] {
            let mut b = cuts[1..bins].partition_point(|&cut| cut <= key);
            while b < bins {
                tree[b].0 += 1;
                tree[b].1 += i64::from(weight);
                b |= b + 1;
            }
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
        requests
            .iter()
            .map(|&(l, r, lo, hi)| {
                let keys = lo..hi;
                rows[l..r]
                    .iter()
                    .filter(|&&(key, _)| keys.contains(&key))
                    .fold((0, 0), |(c, s), &(_, w)| (c + 1, s + i64::from(w)))
            })
            .collect()
    }

    #[test]
    fn boundaries_and_order() {
        let (min, max) = (i32::MIN, i32::MAX);
        let rows = [(min, min), (5, -4), (-2, 7), (5, 11), (max, -13), (6, max)];
        let queries = [
            (0, 6, min, max),
            (1, 4, 5, 6),
            (1, 3, -2, 5),
            (0, 1, min, min + 1),
            (3, 3, min, max),
            (0, 6, 6, 5),
            (0, 6, 5, 5),
            (4, 5, min, max),
            (1, 4, 5, 6),
        ];
        assert_eq!(
            solve(&rows, &queries),
            [
                (5, 13),
                (2, 7),
                (1, 7),
                (1, i64::from(min)),
                (0, 0),
                (0, 0),
                (0, 0),
                (0, 0),
                (2, 7)
            ]
        );
        assert!(solve(&rows, &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0, min, max)]), [(0, 0)]);
    }

    #[test]
    fn single_bin_wide_sums() {
        for w in [i32::MIN, i32::MAX] {
            assert_eq!(
                solve(&[(7, w); 96], &[(0, 96, 7, 8); 8]),
                [(96, 96 * i64::from(w)); 8]
            );
        }
    }

    #[test]
    fn extreme_keys_at_bin_edges() {
        let (min, max) = (i32::MIN, i32::MAX);
        let rows = [(min, 2), (min + 1, -5), (max - 1, 7), (max, 11)].repeat(16);
        let queries = [
            (0, 64, min, max),
            (0, 64, min, min + 1),
            (0, 64, min + 1, max - 1),
            (0, 64, max - 1, max),
            (0, 64, max, min),
        ];
        assert_eq!(
            solve(&rows, &queries),
            [(48, 64), (16, 32), (16, -80), (16, 112), (0, 0)]
        );
    }

    #[test]
    fn abutting_windows_and_gaps() {
        let rows: Vec<_> = (0..220).map(|i| (i % 17 - 8, i * 3 - 200)).collect();
        let queries = [
            (134, 198, -4, 7),
            (6, 54, -7, 7),
            (54, 102, -6, 3),
            (0, 32, -7, 8),
            (165, 198, i32::MIN, i32::MAX),
            (7, 54, 2, 4),
            (32, 32, -1, 8),
            (0, 220, 3, -1),
        ]
        .repeat(4);
        assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
    }

    #[test]
    fn all_pairs_of_cuts() {
        let rows: Vec<_> = (0..80).map(|i| (i % 21 - 10, i % 17 - 8)).collect();
        let mut queries = Vec::new();
        for lo in -13..=13 {
            for hi in -13..=13 {
                queries.push(((lo & 1) as usize, 80 - (hi & 1) as usize, lo, hi));
            }
        }
        assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
    }

    struct Rng(u64);

    impl Rng {
        fn draw(&mut self) -> u32 {
            self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1);
            (self.0 >> 32) as u32
        }

        fn below(&mut self, n: usize) -> usize {
            self.draw() as usize % n
        }

        fn signed(&mut self) -> i32 {
            match self.below(8) {
                0 => i32::MIN,
                1 => i32::MAX,
                2 => self.draw() as i32,
                _ => self.below(15) as i32 - 7,
            }
        }
    }

    #[test]
    fn seeded_differential() {
        for seed in 0..320 {
            let mut rng = Rng(seed);
            let n = if seed % 5 == 0 {
                rng.below(33)
            } else {
                48 + rng.below(81)
            };
            let q = if seed % 7 == 0 {
                rng.below(5)
            } else {
                16 + rng.below(49)
            };
            let rows: Vec<_> = (0..n).map(|_| (rng.signed(), rng.signed())).collect();
            let mut queries = Vec::new();
            for i in 0..q {
                if i % 3 == 0 {
                    let l = rng.below(n / 8 + 1);
                    let r = n - rng.below(n / 8 + 1);
                    queries.push((l, r, rng.below(8) as i32 - 8, rng.below(8) as i32 + 1));
                } else {
                    let a = rng.below(n + 1);
                    let b = rng.below(n + 1);
                    queries.push((a.min(b), a.max(b), rng.signed(), rng.signed()));
                }
            }
            assert_eq!(
                solve(&rows, &queries),
                oracle(&rows, &queries),
                "seed {seed}"
            );
        }
    }
}
