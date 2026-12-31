//! Exact grouped join counts and sums on a tree. Trusted JT01 batches only.
#![forbid(unsafe_code)]
mod engines;
mod enumerate;
use engines::{Answer, Edge, Method, Table, METHODS};
use std::fs::File;
use std::io::{Read, Write};
use std::process::ExitCode;

const MAX_BYTES: u64 = 7 * 1024 * 1024;
const LIMIT: u128 = 1 << 120;
struct Reader<'a>(&'a [u8]);

impl<'a> Reader<'a> {
    fn take(&mut self, len: usize) -> Result<&'a [u8], &'static str> {
        let (part, next) = self.0.split_at_checked(len).ok_or("truncated input")?;
        self.0 = next;
        Ok(part)
    }
    fn byte(&mut self) -> Result<usize, &'static str> {
        Ok(self.take(1)?[0] as usize)
    }
}

fn decode(bytes: &[u8]) -> Result<(Vec<Table>, Vec<Edge>, usize), &'static str> {
    let mut src = Reader(bytes);
    if src.take(4)? != b"JT01" {
        return Err("expected JT01");
    }
    let n = src.byte()?;
    let g = src.byte()?;
    if !(1..=12).contains(&n) || !(1..=3).contains(&g) {
        return Err("invalid table count or grouping column");
    }
    let mut edges = Vec::with_capacity(n - 1);
    for c in 1..n {
        let (p, a, b) = (src.byte()?, src.byte()?, src.byte()?);
        if p >= c || !(1..=3).contains(&a) || !(1..=3).contains(&b) {
            return Err("invalid tree edge");
        }
        edges.push((p, a, b));
    }
    let mut data = Vec::with_capacity(n);
    let mut bound = 1u128;
    for _ in 0..n {
        let size = u32::from_le_bytes(src.take(4)?.try_into().unwrap()) as usize;
        if size > 32768 {
            return Err("too many rows");
        }
        let payload = src.take(size * 16)?;
        let mut table = Vec::with_capacity(size);
        let mut local = 0u128;
        for block in payload.chunks_exact(16) {
            let mut row = [0i32; 4];
            for (dst, part) in row.iter_mut().zip(block.chunks_exact(4)) {
                *dst = i32::from_le_bytes(part.try_into().unwrap());
            }
            local += row[0].unsigned_abs().max(1) as u128;
            table.push(row);
        }
        bound = bound.saturating_mul(local.max(1));
        if bound > LIMIT {
            return Err("arithmetic bound exceeds 2^120");
        }
        data.push(table);
    }
    if !src.0.is_empty() {
        return Err("trailing bytes");
    }
    Ok((data, edges, g))
}

fn packed(ans: Answer) -> Vec<u8> {
    let mut out = Vec::with_capacity(ans.len() * 36);
    for (label, count, total) in ans {
        out.extend(label.to_le_bytes());
        out.extend(count.to_le_bytes());
        out.extend(total.to_le_bytes());
    }
    out
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let mut out = std::io::stdout().lock();
    if args.len() == 1 && args[0] == "--verify" {
        let mut source = std::io::stdin().lock();
        let mut cases = 0;
        loop {
            let mut header = [0; 8];
            source.read_exact(&mut header)?;
            let n = u32::from_le_bytes(header[..4].try_into().unwrap()) as usize;
            let m = u32::from_le_bytes(header[4..].try_into().unwrap()) as usize;
            if n == 0 && m == 0 {
                break;
            }
            if n as u64 > MAX_BYTES || m > 36 * 32768 {
                return Err("bad test frame".into());
            }
            let mut encoded = vec![0; n];
            source.read_exact(&mut encoded)?;
            let mut expected = vec![0; m];
            source.read_exact(&mut expected)?;
            let (tables, edges, g) = decode(&encoded)?;
            for (tag, f) in METHODS {
                if packed(f(&tables, &edges, g)) != expected {
                    return Err(format!("wrong answer on case {cases} from {tag}").into());
                }
            }
            let mut combinations = 0u128;
            for row in expected.chunks_exact(36) {
                combinations = combinations
                    .saturating_add(u128::from_le_bytes(row[4..20].try_into().unwrap()));
            }
            if combinations <= 2_000_000 && packed(enumerate::solve(&tables, &edges, g)) != expected
            {
                return Err(format!("wrong ENUM on case {cases}").into());
            }
            cases += 1;
        }
        if source.read(&mut [0])? != 0 {
            return Err("unexpected test bytes".into());
        }
        writeln!(
            out,
            "Verified {cases} batches on all eight native implementations."
        )?;
        return Ok(());
    }
    if args.len() != 2 {
        return Err("expected METHOD FILE".into());
    }
    let method: Method = if args[0] == "ENUM" {
        enumerate::solve
    } else {
        METHODS
            .iter()
            .find(|(tag, _)| args[0] == *tag)
            .ok_or("unknown method")?
            .1
    };
    let file = File::open(&args[1])?;
    let len = file.metadata()?.len();
    if len > MAX_BYTES {
        return Err("input too long".into());
    }
    let mut buf = Vec::with_capacity(len as usize + 1);
    file.take(MAX_BYTES + 1).read_to_end(&mut buf)?;
    let (tables, edges, group) = decode(&buf)?;
    out.write_all(&packed(method(&tables, &edges, group)))?;
    out.flush()?;
    Ok(())
}
fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("join: {err}");
            ExitCode::FAILURE
        }
    }
}
