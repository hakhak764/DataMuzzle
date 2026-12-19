//! redact-bench: run the Rust filter on a JSON array of texts read from stdin.
//!   redact-bench detect        -> JSON array, one list of [type, start, end] per text (char offsets)
//!   redact-bench time ROUNDS   -> JSON timing summary (every text, ROUNDS times)
use std::io::Read;
use std::time::Instant;

fn main() {
    let mut input = String::new();
    std::io::stdin().read_to_string(&mut input).unwrap();
    let texts: Vec<String> = serde_json::from_str(&input).expect("stdin must be a JSON array of strings");
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("detect") => {
            let out: Vec<Vec<(String, usize, usize)>> = texts
                .iter()
                .map(|t| redact::detect(t).into_iter().map(|e| (e.etype.to_string(), e.start, e.end)).collect())
                .collect();
            println!("{}", serde_json::to_string(&out).unwrap());
        }
        Some("time") => {
            let rounds: usize = args.get(2).and_then(|x| x.parse().ok()).unwrap_or(5);
            let t_init = Instant::now();
            redact::detect("warm up");
            let init_ms = t_init.elapsed().as_secs_f64() * 1e3;
            for t in &texts {
                redact::detect(t);
            }
            let mut lat = Vec::with_capacity(texts.len() * rounds);
            let t0 = Instant::now();
            for _ in 0..rounds {
                for t in &texts {
                    let a = Instant::now();
                    std::hint::black_box(redact::detect(std::hint::black_box(t)));
                    lat.push(a.elapsed().as_secs_f64());
                }
            }
            let total = t0.elapsed().as_secs_f64();
            lat.sort_by(|a, b| a.partial_cmp(b).unwrap());
            let q = |p: f64| lat[((lat.len() as f64 * p) as usize).min(lat.len() - 1)] * 1e6;
            println!(
                "{}",
                serde_json::json!({"messages": lat.len(), "total_s": total, "msgs_per_s": lat.len() as f64 / total,
                    "median_us": q(0.5), "p99_us": q(0.99), "max_us": lat[lat.len() - 1] * 1e6, "startup_ms": init_ms})
            );
        }
        _ => eprintln!("usage: redact-bench detect|time [ROUNDS] < texts.json"),
    }
}
