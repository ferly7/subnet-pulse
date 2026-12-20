# DRAFT — Checkpoint #2 submission (do not submit yet)

Hackathon: 2026 Bittensor Global Hackathon (HackQuest)
Track: 2 — Developer Tools and Infrastructure
Checkpoint #2 (working prototype) closes 22 Dec 2026 22:59 WIB
(UTC+8 per official page). Final submission deadline per official page:
19 Jan 2027 23:59 UTC+8 (some secondary listings say 12 Jan — verify in
the HackQuest dashboard before relying on either).

## Project name
Subnet Pulse — read-only subnet health & anomaly CLI

## One-liner
Deterministic health score, concentration metrics (HHI/Gini/top-5),
stale-neuron and divergent-validator alerts, and snapshot diffing for
Bittensor subnet operators. No wallet, no keys, no paid API, stdlib only.

## What was built during the hackathon
From scratch on 17 Dec 2026: analytics core (analyze/diff), CLI
(analyze/diff/chain), optional public-RPC chain-health probe, synthetic
labelled example fixtures, 12 passing unit tests, README + exporter docs.

## Links (fill before submitting)
- GitHub repo: <TO FILL — push ~/workspace/bittensor-hackathon first>
- Demo video: <TO FILL — record analyze + diff walkthrough>
- Pitch: this file's one-liner + README roadmap (go-to-market: free OSS
  core for subnet teams; hosted alerting/history as the paid layer later)

## Honest status / limitations
- Example fixtures are synthetic; live snapshot export currently via
  documented SDK snippet, RPC-native export is roadmap.
- `chain` probe is implemented but was not live-verified from the build
  machine (network approval pending); verify before demo recording.
- Testnet deployment not required for Track 2 (Track 1 only, per
  official submission requirements).

## Official requirements checklist (HackQuest page, fetched 17 Dec 2026)
- [x] Project overview & track selection
- [x] Working prototype / PoC
- [ ] Open-source GitHub repo with setup instructions (README ready, push pending)
- [ ] Demo video / walkthrough
- [x] Short pitch (draft above)
- n/a Testnet NetUID (Track 1 only)

## Update 20 Dec 2026 (maturation, after checkpoint #2 submitted)
Checkpoint #2 was submitted 20 Dec 2026; demo https://youtu.be/a49narnKU1Y.
Maturation run same day: strict validation, emission/incentive analytics,
severity alerts, grade + score breakdown, diff deltas/alert transitions,
CLI --fail-under/--output/stdin/validate, clean RPC errors, 43 tests
passing, live chain probe verified (docs/chain-probe-evidence.md),
logo, pitch.mp4 + PITCH-SCRIPT.md, FINAL-CHECKLIST.md.
Final deadline verified in dashboard: 19 Jan 2027 22:59 WIB.
Still needed for final: Ferly's public TAO wallet address, pitch video
upload link, X link if asked. Do not submit final before those exist.
