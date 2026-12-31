use std::collections::HashMap;

struct Group {
    left: usize,
    right: usize,
    head: usize,
}

// Optional directory of sorted positions for single bytes or adjacent pairs.
struct Directory {
    width: usize,
    offsets: Vec<usize>,
    positions: Vec<usize>,
}

fn code(token: &[u8]) -> usize {
    if token.len() == 1 {
        token[0] as usize
    } else {
        u16::from_be_bytes([token[0], token[1]]) as usize
    }
}

impl Directory {
    fn build(data: &[u8], width: usize) -> Self {
        let mut offsets = vec![0; (1 << (8 * width)) + 1];
        for token in data.windows(width) {
            offsets[code(token)] += 1;
        }
        let mut total = 0;
        for end in &mut offsets {
            total += *end;
            *end = total;
        }
        // Filling backwards turns bucket ends into starts without extra cursors.
        let mut positions = vec![0; total];
        for (i, token) in data.windows(width).enumerate().rev() {
            let end = &mut offsets[code(token)];
            *end -= 1;
            positions[*end] = i;
        }
        Self {
            width,
            offsets,
            positions,
        }
    }

    fn get(&self, token: &[u8]) -> &[usize] {
        let k = code(token);
        &self.positions[self.offsets[k]..self.offsets[k + 1]]
    }
}

fn between(positions: &[usize], left: usize, stop: usize) -> &[usize] {
    let a = positions.partition_point(|&p| p < left);
    let b = positions.partition_point(|&p| p < stop);
    &positions[a..b]
}

fn visit(
    data: &[u8],
    word: &[u8],
    l: usize,
    r: usize,
    index: Option<&Directory>,
    mut emit: impl FnMut(usize),
) {
    let m = word.len();
    let stop = r + 1 - m;
    if m == 1 {
        for (i, &byte) in data[l..r].iter().enumerate() {
            if byte == word[0] {
                emit(l + i);
            }
        }
        return;
    }
    if stop - l <= 32 {
        for (i, window) in data[l..r].windows(m).enumerate() {
            if window == word {
                emit(l + i);
            }
        }
        return;
    }

    if let Some(index) = index {
        // Every match contains this token at exactly this offset.
        let (shift, list) = word
            .windows(index.width)
            .map(|s| index.get(s))
            .enumerate()
            .min_by_key(|(_, list)| list.len())
            .unwrap();
        let candidates = between(list, l + shift, stop + shift);
        if candidates.len() * 8 <= stop - l {
            for &p in candidates {
                let start = p - shift;
                if &data[start..start + m] == word {
                    emit(start);
                }
            }
            return;
        }
    }

    // Shift-And keeps all matching prefix lengths alive, including overlaps.
    let mut masks = [0u64; 256];
    for (i, &byte) in word.iter().enumerate() {
        masks[byte as usize] |= 1u64 << i;
    }
    let last = 1u64 << (m - 1);
    let mut state = 0u64;
    for (i, &byte) in data[l..r].iter().enumerate() {
        state = ((state << 1) | 1) & masks[byte as usize];
        if state & last != 0 {
            emit(l + i + 1 - m);
        }
    }
}

pub fn solve(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
    let mut answers = vec![0; requests.len()];
    if data.is_empty() || requests.is_empty() {
        return answers;
    }
    if let [(l, r, word)] = requests {
        if r - l >= word.len() {
            visit(data, word, *l, *r, None, |_| answers[0] += 1);
        }
        return answers;
    }
    let mut groups = HashMap::<&[u8], Group>::new();
    // Link request indices per word, with no separate allocation per group.
    let mut next = vec![usize::MAX; requests.len()];
    for (i, &(l, r, ref word)) in requests.iter().enumerate() {
        if r - l < word.len() {
            continue;
        }
        let g = groups.entry(word).or_insert(Group {
            left: l,
            right: r,
            head: usize::MAX,
        });
        next[i] = g.head;
        g.head = i;
        g.left = g.left.min(l);
        g.right = g.right.max(r);
    }

    // Charge index setup against the total number of possible start positions.
    let mut singles = 0u64;
    let mut longer = 0u64;
    for (word, g) in &groups {
        let span = (g.right - g.left + 1 - word.len()) as u64;
        if word.len() == 1 {
            singles += span;
        } else if span > 32 {
            // Short direct scans alone should never pay to build a directory.
            longer += span;
        }
    }
    let n = data.len() as u64;
    let pairs = (longer > 8 * (n + 65536)).then(|| Directory::build(data, 2));
    if pairs.is_none() {
        singles += longer;
    }
    let bytes = (singles > 8 * (n + 256)).then(|| Directory::build(data, 1));

    let mut hits = Vec::new();
    for (word, g) in groups {
        let m = word.len();
        let index = if m == 1 {
            bytes.as_ref()
        } else {
            pairs.as_ref().or(bytes.as_ref())
        };
        let starts = if let Some(exact) = index.filter(|d| d.width == m) {
            exact.get(word)
        } else if next[g.head] == usize::MAX {
            let mut count = 0;
            visit(data, word, g.left, g.right, index, |_| count += 1);
            answers[g.head] = count;
            continue;
        } else {
            hits.clear();
            visit(data, word, g.left, g.right, index, |p| hits.push(p));
            &hits[..]
        };
        let mut i = g.head;
        while i != usize::MAX {
            let (l, r, _) = requests[i];
            answers[i] = between(starts, l, r + 1 - m).len() as u32;
            i = next[i];
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn reference(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
        requests
            .iter()
            .map(|(l, r, word)| {
                let mut count = 0;
                for start in *l..*r {
                    if start + word.len() > *r {
                        break;
                    }
                    if word.iter().enumerate().all(|(j, &b)| data[start + j] == b) {
                        count += 1;
                    }
                }
                count
            })
            .collect()
    }

    #[test]
    fn overlap_and_boundaries() {
        assert!(solve(b"", &[]).is_empty());
        assert_eq!(solve(b"", &[(0, 0, vec![0])]), vec![0]);
        assert_eq!(solve(b"ababa", &[(0, 5, b"aba".to_vec())]), vec![2]);
        let aa = b"aa".to_vec();
        let requests = [
            (1, 5, aa.clone()),
            (5, 5, aa.clone()),
            (0, 5, aa.clone()),
            (1, 2, aa.clone()),
            (2, 4, aa.clone()),
            (0, 5, aa),
            (1, 4, vec![b'a']),
            (0, 5, b"bb".to_vec()),
        ];
        assert_eq!(solve(b"aaaaa", &requests), vec![3, 0, 4, 0, 1, 4, 3, 0]);
        let raw = [0, 255, 0, 255, 0];
        let word = vec![0, 255, 0];
        let requests = [(1, 5, word.clone()), (0, 5, word.clone()), (1, 4, word)];
        assert_eq!(solve(&raw, &requests), vec![1, 2, 0]);
    }

    #[test]
    fn maximum_sizes() {
        let n = 131072;
        let text = vec![255; n];
        let requests = [
            (0, n, vec![255; 64]),
            (n - 64, n, vec![255; 64]),
            (0, 63, vec![255; 64]),
            (0, 65, vec![255; 64]),
            (0, n, vec![255]),
            (0, n, vec![255; 63]),
        ];
        assert_eq!(
            solve(&text, &requests),
            vec![131009, 1, 0, 2, 131072, 131010]
        );
        let repeated = vec![(1, 7, b"xy".to_vec()); 32768];
        assert_eq!(solve(b"xyxyxyxy", &repeated), vec![2; 32768]);
    }

    #[test]
    fn sparse_and_dense_anchors() {
        let mut data = vec![0; 4096];
        for (i, b) in data[..256].iter_mut().enumerate() {
            *b = i as u8;
        }
        data[1500] = 1;
        data[1502] = 255;
        data[3050..3052].fill(255);
        data[4095] = 255;
        let mut long_word = vec![0; 64];
        long_word[63] = 255;
        let mut queries = vec![
            (0, 4096, vec![0, 0, 255]),
            (0, 4095, vec![0, 0, 255]),
            (4093, 4096, vec![0, 0, 255]),
            (0, 4096, vec![0; 64]),
            (20, 4000, vec![0; 64]),
            (100, 4096, vec![255, 255]),
            (4032, 4096, long_word.clone()),
            (0, 4095, long_word),
        ];
        for i in 0..16 {
            queries.push((0, 4096, vec![i]));
        }
        assert_eq!(solve(&data, &queries), reference(&data, &queries));
        for i in 0..150 {
            queries.push((0, 4096, vec![i, i + 1]));
        }
        assert_eq!(solve(&data, &queries), reference(&data, &queries));
    }

    #[test]
    fn differential() {
        for seed in 1u64..=256 {
            let mut state = seed;
            let mut draw = |bound: usize| {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                ((state >> 32) as usize) % bound
            };
            let alphabet = [1, 2, 7, 256][seed as usize % 4];
            let n = draw(165);
            let data: Vec<u8> = (0..n).map(|_| draw(alphabet) as u8).collect();
            let mut queries: Vec<(usize, usize, Vec<u8>)> = Vec::new();
            for i in 0..48 {
                let word = if i % 4 == 3 {
                    queries[draw(i)].2.clone()
                } else if i % 4 < 2 && n > 0 {
                    let m = 1 + draw(n.min(64));
                    let first = draw(n + 1 - m);
                    data[first..first + m].to_vec()
                } else {
                    (0..1 + draw(64)).map(|_| draw(alphabet) as u8).collect()
                };
                let a = draw(n + 1);
                let b = draw(n + 1);
                let (l, r) = if i % 3 == 0 {
                    (0, n)
                } else {
                    (a.min(b), a.max(b))
                };
                queries.push((l, r, word));
            }
            assert_eq!(
                solve(&data, &queries),
                reference(&data, &queries),
                "seed {seed}"
            );
        }
    }
}
