// Events hold a normalized key, a request or position tag, and a row weight.
type Event = (u32, u32, i32);

fn order(events: &mut Vec<Event>, span: u32) {
    // Stability keeps both kinds of query boundary ahead of equal-key rows.
    if events.len() < 256 {
        events.sort_by_key(|e| e.0);
        return;
    }
    let mut scratch = vec![(0, 0, 0); events.len()];
    for shift in [0, 8, 16, 24] {
        if span >> shift == 0 {
            break;
        }
        let digit = |key: u32| ((key >> shift) & 255) as usize;
        let mut next = [0usize; 256];
        for &(key, _, _) in events.iter() {
            next[digit(key)] += 1;
        }
        if next.contains(&events.len()) {
            continue;
        }
        let mut offset = 0;
        for slot in &mut next {
            let count = *slot;
            *slot = offset;
            offset += count;
        }
        for &event in events.iter() {
            let slot = &mut next[digit(event.0)];
            scratch[*slot] = event;
            *slot += 1;
        }
        std::mem::swap(events, &mut scratch);
    }
}

fn range(tree: &[(u32, i64)], mut left: usize, mut right: usize) -> (u32, i64) {
    // Stop where the two Fenwick prefix paths meet. Their common part cancels.
    let (mut count, mut weight) = (0, 0);
    while right > left {
        let cell = tree[right - 1];
        count += cell.0;
        weight += cell.1;
        right &= right - 1;
    }
    while left > right {
        let cell = tree[left - 1];
        count -= cell.0;
        weight -= cell.1;
        left &= left - 1;
    }
    (count, weight)
}

fn scan(rows: &[(i32, i32)], lo: i32, hi: i32) -> (u32, i64) {
    let (mut count, mut sum) = (0, 0);
    for &(key, weight) in rows {
        if lo <= key && key < hi {
            count += 1;
            sum += i64::from(weight);
        }
    }
    (count, sum)
}

pub fn solve(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
    let mut answers = vec![(0, 0); requests.len()];
    let mut active = Vec::new();
    let (mut first, mut last) = (rows.len(), 0);
    let (mut floor, mut ceiling) = (i32::MAX, i32::MIN);
    let mut visits = 0u64;
    for (id, &(l, r, lo, hi)) in requests.iter().enumerate() {
        if l == r || lo >= hi {
            continue;
        }
        if r - l <= 32 {
            answers[id] = scan(&rows[l..r], lo, hi);
            continue;
        }
        active.push(id);
        first = first.min(l);
        last = last.max(r);
        floor = floor.min(lo);
        ceiling = ceiling.max(hi);
        visits += (r - l) as u64;
    }
    if active.is_empty() || visits <= 8 * (last - first) as u64 {
        for id in active {
            let (l, r, lo, hi) = requests[id];
            answers[id] = scan(&rows[l..r], lo, hi);
        }
        return answers;
    }

    // A common key band needs only one positional prefix scan.
    if active
        .iter()
        .all(|&id| requests[id].2 == floor && requests[id].3 == ceiling)
    {
        let mut prefix = Vec::with_capacity(last - first + 1);
        let mut acc = (0u32, 0i64);
        prefix.push(acc);
        for &(key, weight) in &rows[first..last] {
            if floor <= key && key < ceiling {
                acc.0 += 1;
                acc.1 += i64::from(weight);
            }
            prefix.push(acc);
        }
        for id in active {
            let (l, r, _, _) = requests[id];
            let (a, b) = (prefix[l - first], prefix[r - first]);
            answers[id] = (b.0 - a.0, b.1 - a.1);
        }
        return answers;
    }

    // Positions between successive request endpoints are indistinguishable.
    let mut cuts = vec![0u32; last - first + 1];
    let mut events = Vec::with_capacity(2 * active.len() + last - first);
    // Widen first. Even MAX - MIN fits exactly in a u32.
    let encode = |key: i32| (i64::from(key) - i64::from(floor)) as u32;
    for id in active {
        let (l, r, lo, hi) = requests[id];
        cuts[l - first] = 1;
        cuts[r - first] = 1;
        // The floor has an empty prefix since smaller rows are discarded.
        if lo != floor {
            events.push((encode(lo), id as u32, 0));
        }
        events.push((encode(hi), id as u32, 0));
    }
    let mut rank = 0;
    for cut in &mut cuts {
        rank += *cut;
        *cut = rank - 1;
    }
    let base = requests.len() as u32;
    for (&(key, weight), &cell) in rows[first..last].iter().zip(&cuts) {
        if floor <= key && key < ceiling {
            events.push((encode(key), base + cell, weight));
        }
    }
    order(&mut events, encode(ceiling));

    let mut tree = vec![(0u32, 0i64); (rank - 1) as usize];
    let mut i = 0;
    while i < events.len() {
        let (_, tag, weight) = events[i];
        i += 1;
        if tag < base {
            let id = tag as usize;
            let (l, r, _, _) = requests[id];
            let (count, sum) = range(&tree, cuts[l - first] as usize, cuts[r - first] as usize);
            // The lower boundary stores a prefix. The upper subtracts it.
            let old = answers[id];
            answers[id] = (count - old.0, sum - old.1);
        } else {
            // Combine adjacent updates to one interval until a query intervenes.
            let mut count = 1;
            let mut sum = i64::from(weight);
            while i < events.len() && events[i].1 == tag {
                count += 1;
                sum += i64::from(events[i].2);
                i += 1;
            }
            let mut cell = (tag - base) as usize;
            while cell < tree.len() {
                tree[cell].0 += count;
                tree[cell].1 += sum;
                cell |= cell + 1;
            }
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::{range, solve};

    type Query = (usize, usize, i32, i32);

    fn oracle(rows: &[(i32, i32)], queries: &[Query]) -> Vec<(u32, i64)> {
        queries
            .iter()
            .map(|&(l, r, lo, hi)| {
                let mut answer = (0, 0);
                for (pos, &(value, weight)) in rows.iter().enumerate() {
                    if (l..r).contains(&pos) && (lo..hi).contains(&value) {
                        answer.0 += 1;
                        answer.1 += weight as i64;
                    }
                }
                answer
            })
            .collect()
    }

    #[test]
    fn hand_checked_boundaries() {
        let (lo, hi) = (i32::MIN, i32::MAX);
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0, lo, hi)]), vec![(0, 0)]);
        let rows = [(lo, lo), (-1, -7), (0, hi), (0, 13), (2, -17), (hi, 150)];
        let queries = [
            (0, 6, lo, hi),
            (2, 4, 0, 1),
            (1, 5, -1, 0),
            (0, 4, 0, 0),
            (0, 5, 3, -3),
            (4, 4, lo, hi),
            (0, 1, lo, lo + 1),
            (5, 6, hi - 1, hi),
        ];
        assert_eq!(
            solve(&rows, &queries),
            vec![
                (5, -12),
                (2, hi as i64 + 13),
                (1, -7),
                (0, 0),
                (0, 0),
                (0, 0),
                (1, lo as i64),
                (0, 0),
            ]
        );
    }

    #[test]
    fn equal_keys_and_signed_totals() {
        let mut queries = Vec::new();
        for i in 1..32 {
            queries.extend([(i, 512 - i, 7, 8), (i, 512 - i, -1, 7), (1, 511, 6, 8)]);
        }
        for weight in [i32::MIN, -1, 0, i32::MAX] {
            let rows = vec![(7, weight); 513];
            assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
        }
    }

    #[test]
    fn common_band_with_offset_and_exceptions() {
        let rows: Vec<_> = (0..220).map(|i| (i % 7 - 3, i * 2 - 160)).collect();
        let mut queries: Vec<_> = (11..50).map(|i| (i, 199 - i, -2, 2)).collect();
        queries.extend([(0, 5, 1, 3), (20, 220, 7, 1), (0, 0, -1, 0)]);
        assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
    }

    #[test]
    fn sparse_scan_and_shared_low_bytes() {
        let step = 1 << 24;
        let rows: Vec<_> = (0..300).map(|i| ((i % 9 - 4) * step, i - 160)).collect();
        let queries: Vec<_> = (0..18)
            .map(|i| {
                let lo = (i as i32 % 7 - 4) * step;
                (i, 300 - i, lo, lo + 2 * step)
            })
            .collect();
        for batch in [&queries[..1], &queries[..]] {
            assert_eq!(solve(&rows, batch), oracle(&rows, batch));
        }
    }

    #[test]
    fn shared_prefix_paths() {
        let sum = |a: usize, b: usize| {
            (a..b).fold((0u32, 0i64), |(count, sum), p| {
                (count + (p % 4) as u32, sum + p as i64 - 30)
            })
        };
        let tree: Vec<_> = (1..=65).map(|i| sum(i & (i - 1), i)).collect();
        for r in 0..=tree.len() {
            for l in 0..=r {
                assert_eq!(range(&tree, l, r), sum(l, r));
            }
        }
    }

    #[test]
    fn seeded_comparisons() {
        for seed in 1..=240u64 {
            let mut state = seed;
            let mut draw = || {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                (state >> 32) as u32
            };
            let n = if seed % 5 == 0 {
                draw() as usize % 33
            } else {
                64 + draw() as usize % 192
            };
            let rows: Vec<_> = (0..n)
                .map(|_| {
                    let key = match seed % 3 {
                        0 => draw() as i32,
                        1 => (draw() % 11) as i32 - 5,
                        _ => [i32::MIN, -1, 0, 1, i32::MAX][draw() as usize % 5],
                    };
                    (key, draw() as i32)
                })
                .collect();
            let bands = [
                (i32::MIN, i32::MAX),
                (i32::MIN, 0),
                (0, i32::MAX),
                (-4, 3),
                (-2, 5),
            ];
            let mut queries = Vec::new();
            for j in 0..64 {
                let x = draw() as usize % (n + 1);
                let y = draw() as usize % (n + 1);
                if j < 20 {
                    let (lo, hi) = bands[j % bands.len()];
                    queries.push((x / 8, n - y / 8, lo, hi));
                } else {
                    queries.push((x.min(y), x.max(y), draw() as i32, draw() as i32));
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
