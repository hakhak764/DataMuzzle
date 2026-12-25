# Private AI with proof

**For companies that want AI on real work but cannot send client, patient, contract or financial data to an outside API.**

## The problem
- Staff already paste sensitive text into public AI tools. Nobody can show what left the company.
- Generic redaction tools are built mainly for English; the most used open-source one has no Arabic model out of the box and flags 4 of 5 harmless Arabic news sentences. It also misses fewer names than our rules alone, so we do not claim to be better at names ([BENCHMARK.md](../../BENCHMARK.md)). Names in Gulf, Egyptian, Levantine and Maghrebi Arabic, Arabizi and mixed-language messages are where a measured, per-language approach matters.
- "We take privacy seriously" is not evidence. Auditors, regulators and boards ask for evidence.

## What you get
1. **A gateway in your own environment** (your cloud region, your VM or on-premises). One API for staff and applications.
2. **A private model for everything sensitive.** If personal data, secrets (keys, passwords) or terms the client has listed are detected, or a detection layer you switched on does not answer, the request is answered on your infrastructure and is not sent out. A value the detector misses can still leave: see point 6.
3. **Frontier models only for hard, non-sensitive work**, after redaction, and only when you enable it. Off by default.
4. **Fail-closed by design.** If the context layer that finds names and places is down, nothing is sent out.
5. **A proof report you can re-check yourself**, produced from a tamper-evident log: what stayed private, what left (a keyed fingerprint and size of every external payload), and machine-checked invariants such as "no request with *detected* personal data was sent externally". **If** the client keeps the anchor (a short hash) outside the server and the audit key stays out of the operator's hands, rewriting or deleting history becomes detectable; without that, it is not guaranteed.
6. **Detection measured on *your* language and *your* formats** — with the miss rate reported, not hidden. Today's published numbers and their limits: [05-claims-register.md](05-claims-register.md).

## What it is not
- Not a compliance certificate and not legal advice; it is technical evidence your counsel and auditors can use. It helps you respect rules such as GDPR, it is not enough by itself, and a lawyer should confirm before you rely on it with a client's data.
- Not anonymisation. Masked text is *pseudonymised*: a job, a salary, a date or a company name stays readable, can point to one person, and is still personal data.
- Not ready for real payroll or health data. On our invented payroll texts the rules hide about half of the values completely; salaries and illness stay visible ([docs/28](../28-office-numbers.md)).
- Not a promise of 100% detection. Detection is measured on a sample and the leak rate is reported; residual risk is stated in every report.
- Not a replacement for access control, DLP or staff training.

## Engagement
| Step | What | Price |
|---|---|---|
| Mini-audit | You write ~20 sample prompts with **invented data only**; we return a one-page rules-only report of what would have left (the private model and names/places layer run during the pilot) | Free |
| Pilot (2 weeks) | See [02-pilot-scope.md](02-pilot-scope.md) | USD 350. Fully credited against Production if signed within 30 days of the pilot's end |
| Production | Hardened deployment in your environment, handover, runbook, short staff training | USD 1,000 (one-time) |
| Monitoring | Monthly proof report, detector re-measurement, updates, business-hours support | USD 150 / month, 3-month minimum, then 1 month notice |

Prices are in US dollars, the same in every market, and exclude VAT. Not included: the client's server or VM, the client's external model API usage, compliance certification or legal opinion, 24/7 support. Larger scopes (several use cases, many staff, several servers) are quoted separately.

## Why trust the claims
Run the demo yourself: `python demo/run_demo.py`. It uses the real gateway code, captures every payload that would leave the machine, searches it for the sensitive values, and then tries to tamper with the log. Its limits are printed at the end.
