use std::ffi::OsStr;
use std::io::{Read, Write};

fn read(file: &OsStr, limit: u64) -> Result<Vec<u8>, String> {
    let mut raw = Vec::new();
    std::fs::File::open(file)
        .and_then(|f| f.take(limit + 1).read_to_end(&mut raw))
        .map_err(|e| e.to_string())?;
    if raw.len() as u64 > limit {
        return Err("input too long".into());
    }
    Ok(raw)
}

fn integer(s: &OsStr) -> Result<i64, String> {
    let text = s.to_str().ok_or("integer required")?;
    let digits = text.strip_prefix('-').unwrap_or(text);
    if digits.len() > 19 || digits.is_empty() || !digits.bytes().all(|x| x.is_ascii_digit()) {
        return Err("expected a signed decimal integer".into());
    }
    text.parse()
        .map_err(|_| "integer outside signed 64-bit range".into())
}

fn answer() -> Result<(), String> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let mut a = args.as_slice();
    let report = a.first().is_some_and(|s| s == "--report");
    if report {
        a = &a[1..];
    }
    let syntax="usage: firststep [--report] range FILE NAME [INT ...] | bytes FILE NAME DATA SEED | step FILE SEED TICKS";
    let (mode, path, name, params, data) = match a {
        [cmd, file, func, rest @ ..] if cmd == "range" && rest.len() <= 16 => (
            0,
            file,
            func.to_str().ok_or(syntax)?,
            rest.iter().map(|v| integer(v)).collect::<Result<_, _>>()?,
            Vec::new(),
        ),
        [cmd, file, func, bytes, seed] if cmd == "bytes" => (
            1,
            file,
            func.to_str().ok_or(syntax)?,
            vec![integer(seed)?],
            read(bytes, 100_000_000)?,
        ),
        [cmd, file, seed, n] if cmd == "step" => {
            (2, file, "", vec![integer(seed)?, integer(n)?], Vec::new())
        }
        _ => return Err(syntax.into()),
    };
    let source = read(path, 131072)?;
    let out = evaluate(mode, &source, name.as_bytes(), &params, &data)
        .ok_or("unsupported input or invalid arithmetic")?;
    let mut stdout = std::io::stdout().lock();
    if report {
        let meta = out[18..]
            .iter()
            .map(i64::to_string)
            .collect::<Vec<_>>()
            .join(" ");
        writeln!(stdout, "{meta}").map_err(|e| e.to_string())?;
    }
    let value = if out[1] == 0 {
        out[2].to_string()
    } else {
        let fields = out[2..2 + out[0] as usize]
            .iter()
            .map(i64::to_string)
            .collect::<Vec<_>>()
            .join(", ");
        let comma = if out[0] == 1 { "," } else { "" };
        format!("({fields}{comma})")
    };
    writeln!(stdout, "{value}")
        .and_then(|_| stdout.flush())
        .map_err(|e| e.to_string())
}

fn main() -> std::process::ExitCode {
    if let Err(problem) = answer() {
        eprintln!("firststep: {problem}");
        std::process::ExitCode::FAILURE
    } else {
        std::process::ExitCode::SUCCESS
    }
}
