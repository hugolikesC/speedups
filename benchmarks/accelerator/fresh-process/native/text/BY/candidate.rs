/// Count overlapping byte matches with fresh search state per request.
pub fn solve(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
    requests
        .iter()
        .map(|(left, right, word)| count(&data[*left..*right], word))
        .collect()
}

fn count(text: &[u8], word: &[u8]) -> u32 {
    if text.len() < word.len() {
        return 0;
    }
    match word.len() {
        1 => text.iter().map(|&b| u32::from(b == word[0])).sum(),
        2 => short::<2>(text, word),
        3 => short::<3>(text, word),
        4 => short::<4>(text, word),
        5 => short::<5>(text, word),
        6 => short::<6>(text, word),
        7 => short::<7>(text, word),
        8 => short::<8>(text, word),
        _ if text.len() - word.len() < 8 => few(text, word),
        _ => skip_pairs(text, word),
    }
}

fn few(text: &[u8], word: &[u8]) -> u32 {
    text.windows(word.len()).map(|w| u32::from(w == word)).sum()
}

// A fixed number of independent comparisons, with no early exit per window.
#[inline]
fn short<const N: usize>(text: &[u8], word: &[u8]) -> u32 {
    let pattern: &[u8; N] = word.try_into().unwrap();
    text.windows(N)
        .map(|w| {
            let mut same = true;
            for i in 0..N {
                same &= w[i] == pattern[i];
            }
            u32::from(same)
        })
        .sum()
}

#[inline]
fn tag(a: u8, b: u8) -> usize {
    (a.rotate_left(3) ^ b) as usize
}

fn skip_pairs(text: &[u8], word: &[u8]) -> u32 {
    let m = word.len();
    // Each tag keeps the distance to its rightmost pair before the suffix.
    let mut skip = [(m - 1) as u8; 256];
    for i in 1..m - 1 {
        skip[tag(word[i - 1], word[i])] = (m - 1 - i) as u8;
    }
    let suffix = tag(word[m - 2], word[m - 1]);
    let after = skip[suffix] as usize;
    skip[suffix] = 0;

    let mut hits = 0;
    let mut end = m;
    let cap = (2 * m) as isize;
    let mut credit = cap;
    while end <= text.len() {
        let mut step = skip[tag(text[end - 2], text[end - 1])] as usize;
        if step == 0 {
            hits += u32::from(&text[end - m..end] == word);
            credit -= m as isize;
            step = after;
        }
        end += step;
        // Pay for each probe and full comparison from actual forward progress.
        credit = (credit + step as isize - 4).min(cap);
        if credit < 0 && end <= text.len() {
            return hits + dense(&text[end - m..], word);
        }
    }
    hits
}

fn dense(text: &[u8], word: &[u8]) -> u32 {
    let starts = text.len() - word.len() + 1;
    if starts <= 8 {
        return few(text, word);
    }
    // Shift-And with the complete match at bit 63, even for shorter words.
    let first = 1u64 << (64 - word.len());
    let mut masks = [0u64; 256];
    for (i, &byte) in word.iter().enumerate() {
        masks[byte as usize] |= first << i;
    }

    // The lanes count disjoint starts and share m - 1 bytes.
    let half = starts / 2;
    let left = &text[..half + word.len() - 1];
    let mut a = 0u64;
    let mut b = 0u64;
    let mut hits = 0;
    for (&x, &y) in left.iter().zip(&text[half..]) {
        a = ((a << 1) | first) & masks[x as usize];
        b = ((b << 1) | first) & masks[y as usize];
        hits += (a >> 63) as u32 + (b >> 63) as u32;
    }
    if starts % 2 != 0 {
        hits += u32::from(text.ends_with(word));
    }
    hits
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(data: &[u8], left: usize, right: usize, word: &[u8]) -> u32 {
        let mut hits = 0;
        for start in left..right {
            if start + word.len() > right {
                break;
            }
            if word.iter().enumerate().all(|(i, &b)| data[start + i] == b) {
                hits += 1;
            }
        }
        hits
    }

    fn check(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) {
        let expected: Vec<u32> = requests
            .iter()
            .map(|(l, r, w)| oracle(data, *l, *r, w))
            .collect();
        assert_eq!(solve(data, requests), expected);
    }

    #[test]
    fn bounded_overlaps() {
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0, vec![255])]), vec![0]);
        let requests = [
            (0, 7, b"aba".to_vec()),
            (1, 6, b"aba".to_vec()),
            (1, 6, b"bab".to_vec()),
            (0, 2, b"aba".to_vec()),
            (2, 2, b"a".to_vec()),
            (0, 7, b"a".to_vec()),
            (0, 7, b"aba".to_vec()),
        ];
        assert_eq!(solve(b"abababa", &requests), vec![3, 1, 2, 0, 0, 4, 3]);
        let repeated = vec![0xff; 131072];
        let queries = [
            (0, repeated.len(), vec![0xff]),
            (0, repeated.len(), vec![0xff; 64]),
            (3, 66, vec![0xff; 64]),
        ];
        assert_eq!(solve(&repeated, &queries), vec![131072, 131009, 0]);
    }

    #[test]
    fn widths_and_overlapping_lanes() {
        let bytes: Vec<u8> = (0..=255u8).cycle().take(529).collect();
        let mut requests = Vec::new();
        for m in 1..=64 {
            requests.push((0, bytes.len(), bytes[243..243 + m].to_vec()));
            requests.push((244, bytes.len(), bytes[243..243 + m].to_vec()));
        }
        check(&bytes, &requests);
        for period in [1, 2, 3, 7] {
            let tape: Vec<u8> = (0..period).cycle().take(239).collect();
            let mut queries = Vec::new();
            for m in 1..=64 {
                for length in [m - 1, m, m + 1, m + 7, m + 8, m + 11, 217, 218] {
                    queries.push((1, 1 + length, tape[..m].to_vec()));
                }
            }
            check(&tape, &queries);
        }
    }

    #[test]
    fn all_initial_shifts() {
        let data: Vec<u8> = (0..=200).collect();
        for m in 9..=64 {
            let cases: Vec<_> = (0..=m)
                .map(|offset| {
                    let start = 3 + offset;
                    (3, 3 + 2 * m, data[start..start + m].to_vec())
                })
                .collect();
            check(&data, &cases);
        }
    }

    #[test]
    fn colliding_pairs_and_change_in_density() {
        // (0, 85) and (170, 0) share a tag. Only the full word can decide.
        let mut text = vec![2; 257];
        let mut word = vec![3; 20];
        word.extend([170, 0]);
        for _ in 0..7 {
            text.extend([3; 20]);
            text.extend([0, 85]);
        }
        text.extend_from_slice(&word);
        text.extend([0; 230]);
        let n = text.len();
        check(
            &text,
            &[(0, n, word), (7, n, vec![0; 64]), (0, n, vec![3; 13])],
        );
    }

    fn draw(state: &mut u64, bound: usize) -> usize {
        *state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
        ((*state >> 32) as usize) % bound
    }

    #[test]
    fn seeded_differential() {
        for seed in 1..=256 {
            let mut state = seed as u64;
            let alphabet = [1, 2, 3, 5, 26, 256][seed % 6];
            let n = draw(&mut state, 260);
            let data: Vec<u8> = (0..n).map(|_| draw(&mut state, alphabet) as u8).collect();
            let mut requests = Vec::new();
            for j in 0..24 {
                let a = draw(&mut state, n + 1);
                let b = draw(&mut state, n + 1);
                let (l, r) = if j % 3 == 0 {
                    (0, n)
                } else {
                    (a.min(b), a.max(b))
                };
                let m = 1 + draw(&mut state, 64);
                let needle = if j % 2 == 0 && m <= r - l {
                    let start = l + draw(&mut state, r - l - m + 1);
                    data[start..start + m].to_vec()
                } else {
                    (0..m).map(|_| draw(&mut state, alphabet) as u8).collect()
                };
                requests.push((l, r, needle));
            }
            check(&data, &requests);
        }
    }
}
