//! Independent comparison on the same valid input domain and JSON output.
use aho_corasick::AhoCorasick;
use std::{
    env,
    error::Error,
    fs,
    io::{self, Write},
    path::Path,
};

fn read(path: &Path, limit: usize) -> Result<Vec<u8>, Box<dyn Error>> {
    let meta = fs::metadata(path)?;
    if !meta.is_file() || meta.len() > limit as u64 {
        return Err("limit".into());
    }
    let data = fs::read(path)?;
    if data.len() as u64 != meta.len() {
        return Err("size changed".into());
    }
    Ok(data)
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut inputs = env::args_os().skip(1);
    let query = inputs.next().ok_or("missing terms file")?;
    let data = read(Path::new(&query), (256 << 10) + 8192)?;
    let mut words = Vec::new();
    let mut rest = data.as_slice();
    while !rest.is_empty() {
        let word = match rest.iter().position(|&x| x == b'\n') {
            Some(i) => {
                let line = &rest[..i];
                rest = &rest[i + 1..];
                line.strip_suffix(b"\r").unwrap_or(line)
            }
            None => {
                let line = rest;
                rest = &[];
                line
            }
        };
        if !(1..=1024).contains(&word.len()) {
            return Err("invalid line".into());
        }
        words.push(word);
    }
    if !(1..=4096).contains(&words.len())
        || words.iter().map(|s| s.len()).sum::<usize>() > 256 << 10
    {
        return Err("invalid terms".into());
    }
    let mut files = Vec::new();
    let mut left = 128 << 20;
    for path in inputs {
        if files.len() == 16384 {
            return Err("file limit".into());
        }
        let data = read(Path::new(&path), left.min(16 << 20))?;
        left -= data.len();
        files.push(data);
    }
    if files.is_empty() {
        return Err("supply files".into());
    }
    let machine = AhoCorasick::new(&words)?;
    let mut output = Vec::<u8>::new();
    output.push(b'[');
    let mut seen = vec![false; words.len()];
    for (i, file) in files.iter().enumerate() {
        if i > 0 {
            output.push(b',')
        }
        output.push(b'[');
        seen.fill(false);
        let mut count = 0;
        for m in machine.find_overlapping_iter(file) {
            let k = m.pattern().as_usize();
            if !seen[k] {
                seen[k] = true;
                count += 1;
                if count == words.len() {
                    break;
                }
            }
        }
        let mut first = true;
        for (k, matched) in seen.iter().copied().enumerate() {
            if !matched {
                continue;
            }
            if !first {
                output.push(b',')
            }
            write!(&mut output, "{}", k + 1)?;
            first = false;
        }
        output.push(b']');
    }
    output.extend_from_slice(b"]\n");
    io::stdout().lock().write_all(&output)?;
    Ok(())
}
