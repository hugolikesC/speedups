type Summary = (i32, i32, i64);
const EMPTY: Summary = (i32::MAX, i32::MIN, 0);

#[inline]
fn single(x: i32) -> Summary {
    (x, x, i64::from(x))
}

#[inline]
fn merge(a: Summary, b: Summary) -> Summary {
    (a.0.min(b.0), a.1.max(b.1), a.2 + b.2)
}

/// Return the minimum, maximum and exact sum for each half-open window.
pub fn solve(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
    if requests.is_empty() {
        return Vec::new();
    }

    // Leave individual values in the input. Only complete pairs need leaves.
    let base = values.len() / 2;
    let mut tree = Vec::with_capacity(2 * base);
    tree.resize(base, EMPTY);
    for pair in values.chunks_exact(2) {
        tree.push(merge(single(pair[0]), single(pair[1])));
    }
    for i in (1..base).rev() {
        tree[i] = merge(tree[2 * i], tree[2 * i + 1]);
    }

    requests
        .iter()
        .map(|&(mut l, mut r)| {
            if l == r {
                return EMPTY;
            }
            // Peel incomplete pairs, including any unpaired final value.
            let mut answer = EMPTY;
            if l & 1 != 0 {
                answer = single(values[l]);
                l += 1;
            }
            if r & 1 != 0 {
                r -= 1;
                answer = merge(answer, single(values[r]));
            }
            l = base + l / 2;
            r = base + r / 2;
            while l < r {
                if l & 1 != 0 {
                    answer = merge(answer, tree[l]);
                    l += 1;
                }
                if r & 1 != 0 {
                    r -= 1;
                    answer = merge(answer, tree[r]);
                }
                // The rest consists of complete sibling pairs.
                l /= 2;
                r /= 2;
            }
            answer
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
        requests
            .iter()
            .map(|&(l, r)| {
                let slice = &values[l..r];
                (
                    slice.iter().copied().min().unwrap_or(i32::MAX),
                    slice.iter().copied().max().unwrap_or(i32::MIN),
                    slice.iter().map(|&x| i64::from(x)).sum(),
                )
            })
            .collect()
    }

    #[test]
    fn boundaries_and_repeated_requests() {
        let empty = (i32::MAX, i32::MIN, 0);
        assert!(solve(&[], &[]).is_empty());
        assert!(solve(&[7], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0)]), vec![empty]);
        assert_eq!(solve(&[-3], &[(0, 1), (1, 1)]), vec![(-3, -3, -3), empty]);
        assert_eq!(
            solve(
                &[7, -5, 2, -5, 11],
                &[(0, 5), (1, 4), (1, 1), (4, 5), (0, 2), (1, 2), (1, 4)]
            ),
            vec![
                (-5, 11, 10),
                (-5, 2, -8),
                empty,
                (11, 11, 11),
                (-5, 7, 2),
                (-5, -5, -5),
                (-5, 2, -8),
            ]
        );
    }

    #[test]
    fn wide_sums() {
        let (lo, hi) = (i32::MIN, i32::MAX);
        assert_eq!(
            solve(&[hi, hi, lo, lo], &[(0, 2), (2, 4), (0, 4)]),
            vec![
                (hi, hi, 4_294_967_294),
                (lo, lo, -4_294_967_296),
                (lo, hi, -2)
            ]
        );
    }

    #[test]
    fn every_window_in_small_trees() {
        for n in 0..=35 {
            let values: Vec<_> = (0..n).map(|i| (i * 7 % 11) as i32 - 5).collect();
            let requests: Vec<_> = (0..=n).flat_map(|r| (0..=r).map(move |l| (l, r))).collect();
            assert_eq!(
                solve(&values, &requests),
                oracle(&values, &requests),
                "n={n}"
            );
        }
    }

    #[test]
    fn seeded_batches() {
        for seed in 0..256u64 {
            let mut state = seed;
            let mut next = || {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (state >> 32) as u32
            };
            let n = next() as usize % 97;
            let values: Vec<_> = (0..n)
                .map(|_| match next() % 8 {
                    0 => i32::MIN,
                    1 => i32::MAX,
                    2 => 0,
                    _ => next() as i32,
                })
                .collect();
            let mut requests = vec![(0, n), (n, n), (0, n)];
            for _ in 0..next() % 64 {
                let a = next() as usize % (n + 1);
                let b = next() as usize % (n + 1);
                requests.push((a.min(b), a.max(b)));
            }
            assert_eq!(
                solve(&values, &requests),
                oracle(&values, &requests),
                "seed={seed}"
            );
        }
    }
}
