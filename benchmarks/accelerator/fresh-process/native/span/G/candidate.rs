type Bounds = (i32, i32);

fn merge(a: Bounds, b: Bounds) -> Bounds {
    (a.0.min(b.0), a.1.max(b.1))
}

fn scan(values: &[i32]) -> (i32, i32, i64) {
    values
        .iter()
        .fold((i32::MAX, i32::MIN, 0), |(lo, hi, sum), &x| {
            (lo.min(x), hi.max(x), sum + i64::from(x))
        })
}

// At a cut between elements, the left and right summaries end at the
// nearest block edges. At a block boundary they describe different blocks.
struct Cut {
    left: Bounds,
    right: Bounds,
    sum: i64,
}

enum Fringes {
    BlockSums(Vec<i64>),
    Cuts(Vec<Cut>),
}

fn summarize(data: &[i32], width: usize, count: usize) -> (Vec<Bounds>, Fringes) {
    let chunks = data.chunks(width);
    let mut blocks = Vec::with_capacity(chunks.len());
    let mut sum = 0_i64;

    // With few queries, scanning two fringes per query costs at most
    // two passes over the span. Keep only the block boundary sums.
    if count < chunks.len() {
        let mut sums = Vec::with_capacity(chunks.len() + 1);
        sums.push(0);
        for chunk in chunks {
            let (lo, hi, part) = scan(chunk);
            blocks.push((lo, hi));
            sum += part;
            sums.push(sum);
        }
        return (blocks, Fringes::BlockSums(sums));
    }

    let identity = (i32::MAX, i32::MIN);
    let mut cuts = Vec::with_capacity(data.len() + 1);
    cuts.push(Cut {
        left: identity,
        right: identity,
        sum,
    });
    for chunk in chunks {
        let start = cuts.len() - 1;
        let mut left = identity;
        for &x in chunk {
            sum += i64::from(x);
            left = merge(left, (x, x));
            cuts.push(Cut {
                left,
                right: identity,
                sum,
            });
        }
        blocks.push(left);
        let mut right = identity;
        let edges = &mut cuts[start..start + chunk.len()];
        for (cut, &x) in edges.iter_mut().zip(chunk).rev() {
            right = merge(right, (x, x));
            cut.right = right;
        }
    }
    (blocks, Fringes::Cuts(cuts))
}

fn sparse_table(blocks: Vec<Bounds>, max_inside: usize) -> Vec<Vec<Bounds>> {
    let mut levels = vec![blocks];
    let mut half = 1;
    while 2 * half <= max_inside {
        let prev = levels.last().unwrap();
        let next = prev
            .iter()
            .zip(&prev[half..])
            .map(|(&a, &b)| merge(a, b))
            .collect();
        levels.push(next);
        half *= 2;
    }
    levels
}

pub fn solve(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
    const BLOCK: usize = 32;
    const EMPTY: (i32, i32, i64) = (i32::MAX, i32::MIN, 0);

    let (mut begin, mut end, mut longest) = (values.len(), 0, 0);
    let (mut count, mut work) = (0_usize, 0_u64);
    for &(l, r) in requests {
        if l != r {
            begin = begin.min(l);
            end = end.max(r);
            longest = longest.max(r - l);
            work += (r - l) as u64;
            count += 1;
        }
    }
    if count == 0 {
        return vec![EMPTY; requests.len()];
    }
    let data = &values[begin..end];
    // Every length is bounded by the envelope. Equality forces identical spans.
    if work == data.len() as u64 * count as u64 {
        let answer = scan(data);
        if count == requests.len() {
            return vec![answer; count];
        }
        return requests
            .iter()
            .map(|&(l, r)| if l == r { EMPTY } else { answer })
            .collect();
    }
    if longest <= BLOCK || work <= 3 * data.len() as u64 {
        return requests.iter().map(|&(l, r)| scan(&values[l..r])).collect();
    }

    let (blocks, fringes) = summarize(data, BLOCK, count);
    // Each crossing range takes at least one element from each end block.
    let levels = sparse_table(blocks, (longest - 2) / BLOCK);
    requests
        .iter()
        .map(|&(l, r)| {
            if l == r {
                return EMPTY;
            }
            let (l, r) = (l - begin, r - begin);
            let (first, last) = (l / BLOCK, (r - 1) / BLOCK);
            if first == last {
                return scan(&data[l..r]);
            }
            let (mut bounds, sum) = match &fringes {
                Fringes::Cuts(cuts) => {
                    let (a, b) = (&cuts[l], &cuts[r]);
                    (merge(a.right, b.left), b.sum - a.sum)
                }
                Fringes::BlockSums(sums) => {
                    let (a, b, x) = scan(&data[l..(first + 1) * BLOCK]);
                    let (c, d, y) = scan(&data[last * BLOCK..r]);
                    (
                        merge((a, b), (c, d)),
                        x + y + (sums[last] - sums[first + 1]),
                    )
                }
            };
            let inside = last - first - 1;
            if inside != 0 {
                let k = inside.ilog2() as usize;
                let level = &levels[k];
                let middle = merge(level[first + 1], level[last - (1 << k)]);
                bounds = merge(bounds, middle);
            }
            (bounds.0, bounds.1, sum)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn compare(data: &[i32], queries: &[(usize, usize)]) {
        let want: Vec<_> = queries
            .iter()
            .map(|&(l, r)| {
                let part = &data[l..r];
                (
                    part.iter().min().copied().unwrap_or(i32::MAX),
                    part.iter().max().copied().unwrap_or(i32::MIN),
                    part.iter().map(|&x| i64::from(x)).sum::<i64>(),
                )
            })
            .collect();
        assert_eq!(solve(data, queries), want);
    }

    #[test]
    fn examples() {
        let (low, high) = (i32::MIN, i32::MAX);
        let empty = (high, low, 0);
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0)]), vec![empty]);
        let values = [low, high, 9, -4, high];
        assert_eq!(
            solve(&values, &[(1, 5), (0, 2), (0, 0), (3, 4), (5, 5), (0, 2)]),
            vec![
                (-4, high, 4_294_967_299),
                (low, high, -1),
                empty,
                (-4, -4, -4),
                empty,
                (low, high, -1)
            ]
        );
        compare(&[-9], &[(0, 1), (0, 1), (1, 1)]);
        compare(&values, &[(1, 1), (0, 0), (5, 5)]);
        compare(&values, &[(0, 0), (1, 4), (5, 5), (1, 4)]);
    }

    #[test]
    fn cuts_and_partial_last_block() {
        let mut data: Vec<i32> = (0..564).map(|i| (i * 97) % 211 - 103).collect();
        data[7 + 31] = i32::MAX;
        data[7 + 64] = i32::MIN;
        let edges = [
            0, 1, 2, 15, 30, 31, 32, 33, 63, 64, 65, 95, 96, 97, 127, 128, 129, 255, 256, 257, 511,
            512, 513, 543, 544, 545, 549,
        ];
        let mut queries = vec![(0, 0), (data.len(), data.len())];
        for &i in &edges {
            for &j in &edges {
                if i <= j {
                    queries.push((7 + i, 7 + j));
                }
            }
        }
        compare(&data, &queries);
        for width in [31, 32, 33, 34, 65, 66, 98, 129, 130] {
            let ranges: Vec<_> = (0..66).map(|i| (i, i + width)).collect();
            compare(&data, &ranges);
        }
        compare(&data, &[(0, 1), (192, 241), (data.len() - 1, data.len())]);
    }

    #[test]
    fn every_window_across_four_blocks() {
        let data: Vec<i32> = (0..113).map(|i| (i * 53) % 113 - 56).collect();
        let mut ranges = Vec::new();
        for l in 0..=data.len() {
            for r in l..=data.len() {
                ranges.push((l, r));
            }
        }
        compare(&data, &ranges);
    }

    #[test]
    fn sparse_fringe_scans() {
        let mut data: Vec<i32> = (0..4111).map(|i| i - 1999).collect();
        data[39] = i32::MIN;
        data[3430] = i32::MAX;
        let ranges = [
            (7, 4095),
            (15, 4048),
            (39, 4039),
            (40, 4040),
            (100, 4027),
            (7, 39),
            (38, 40),
            (39, 103),
            (4092, 4095),
            (0, 0),
            (4111, 4111),
        ];
        compare(&data, &ranges);
        data.reverse();
        compare(&data, &ranges);
    }

    #[test]
    fn large_exact_totals() {
        let n = 131_072;
        let repeat = vec![(0, n); 32_768];
        for value in [i32::MIN, i32::MAX] {
            let data = vec![value; n];
            let dense: Vec<_> = (0..34).map(|i| (i, 1025 - i)).collect();
            compare(&data[..1025], &dense);
            let want = (value, value, i64::from(value) * n as i64);
            let result = solve(&data, &repeat);
            assert_eq!(result.len(), repeat.len());
            assert!(result.iter().all(|&a| a == want));
            let ranges = [(0, n), (1, n), (0, n - 1), (n, n), (2, n)];
            for ((l, r), got) in ranges.into_iter().zip(solve(&data, &ranges)) {
                if l == r {
                    assert_eq!(got, (i32::MAX, i32::MIN, 0));
                } else {
                    assert_eq!(got, (value, value, i64::from(value) * (r - l) as i64));
                }
            }
        }
    }

    #[test]
    fn seeded_differential() {
        for seed in 1..=256_u64 {
            let mut state = seed;
            let mut next = || {
                state = state
                    .wrapping_mul(6_364_136_223_846_793_005)
                    .wrapping_add(1);
                (state >> 32) as u32
            };
            let n = next() as usize % 401;
            let values: Vec<_> = (0..n)
                .map(|i| match seed % 4 {
                    0 => next() as i32,
                    1 => i as i32 - 200,
                    2 => (next() % 11) as i32 - 5,
                    _ => match next() % 12 {
                        0 => i32::MIN,
                        1 => i32::MAX,
                        2 => 0,
                        _ => next() as i32,
                    },
                })
                .collect();
            let mut requests = Vec::new();
            for i in 0..next() % 73 {
                let a = next() as usize % (n + 1);
                let b = next() as usize % (n + 1);
                requests.push(match i % 9 {
                    0 => (a, a),
                    1 => (0, n),
                    2 => (a, (a + 3).min(n)),
                    _ => (a.min(b), a.max(b)),
                });
            }
            compare(&values, &requests);
        }
    }
}
