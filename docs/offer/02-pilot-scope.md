# Pilot — 2 weeks

**Goal:** measure on the client's own kind of text what stays private and what is missed, and give the client a proof report they can verify without trusting us.

## What we need from the client (before day 1)
- An NDA, and a named technical contact.
- **100–300 sample prompts or document excerpts written with invented data**, in the languages, formats and layouts actually used. No real document, not even one whose names were replaced. They are used only for measurement and are deleted at the end unless agreed otherwise.
- A place to deploy: a VM ([sizing to confirm: the lab server has 1 GB and runs only a 0.5B model; RAM needed for the model the client wants is not measured here]) in the client's cloud account or on-premises, with outbound access only to the external model API if that route is wanted.
- A list of what counts as sensitive for them (ID formats, account numbers, internal project names).

## Before any real personal data
For now everything runs on invented data, the pilot included. Real traffic starts only when all of this is settled in writing:
1. **A data-processing agreement with us.** Once we receive a real sample or can log in to a server that handles real data, we are a processor under GDPR (article 28).
2. **The consent of the client's own customer**, when the data is theirs: an accounting office in Tunisia needs the French company's written authorisation, naming the AI service used.
3. **The transfer out of the EU**, when the data comes from there: standard contractual clauses and a transfer assessment. Local rules too, such as the authorisation in article 52 of the Tunisian law 2004-63.
4. **A business account with a contract** at the external AI service, if that route is switched on.
5. **The known gaps closed**, or accepted by the client in writing: bare surnames, salaries and health for payroll texts ([docs/28](../28-office-numbers.md)). The same goes for the miss rate measured on the client's own formats.
6. **A lawyer's confirmation.** This list is a technical reading, not legal advice.

## What we deliver
| Week | Deliverable |
|---|---|
| 1 | Gateway deployed, hardened (non-root service, sandboxing, TLS, per-client keys), private model running. Detector measured on the sample: recall per entity type and **leak rate** (share of sensitive samples where nothing was detected). |
| 2 | Tuning for client-specific formats; routing rules agreed; staff/app integration through the HTTP API for one use case; **first proof report** from the pilot's traffic (invented data, or real once the conditions above are met), verified together with the client; written findings and residual risks. |

## Acceptance criteria (agreed in writing at the start)
1. Proof-report invariants I1–I4 hold over the whole pilot (no request with detected personal data sent externally; every external call accounted for; log chain intact against an off-box anchor; metadata-only log).
2. Leak rate on the client sample ≤ **[threshold, agreed after the baseline — we do not promise 0%]**.
3. The client can re-verify the log with the delivered command and their own copy of the anchor.
4. Written list of what was missed, with examples, and what each miss would have cost.

## Out of scope
Compliance certification or legal opinion; fine-tuning models; integrations beyond the HTTP API; 24/7 SLA; guarantees about third-party model providers; data classification of documents at rest.

## Known limits we state up front
- Detection quality outside Arabic-script/French/English/Brazilian formats, or for names absent from lexicons, depends on the local-model layer and must be measured on the client sample.
- Rules alone catch only part of the names; the gateway therefore refuses to send anything outside unless the local-model layer is running.
- The audit log cannot yet be shortened: deleting its oldest entries breaks the check of the chain, so a retention period has to be agreed before real use.
- A fully compromised server can stop logging. Key custody and the off-box anchor limit what can be rewritten, not what can be prevented.

## Risks to the pilot
Invented samples arrive late or do not look like the real texts · client cannot provision a VM · private model too weak for the client's languages (then we measure and recommend a larger one) · expectations of "100% detection".
