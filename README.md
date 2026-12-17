# Subnet Pulse

**Read-only subnet health & anomaly CLI for Bittensor operators.**
Built for the 2026 Bittensor Global Hackathon — Track 2: Developer Tools
and Infrastructure (monitoring and analytics / performance evaluation).

Subnet owners, validators and miners currently eyeball explorers to answer
"is my subnet healthy, who stopped updating, and is stake/incentive
concentrating?" Subnet Pulse answers that deterministically from a
metagraph snapshot — no wallet, no keys, no signing, no paid API, Python
standard library only.

## What it does

- `analyze` — health score (0–100, documented weights), active ratio,
  validator count, stake/incentive/emission concentration (HHI, Gini,
  top-5 share), stale neurons (>7,200 blocks ≈ 24 h without update),
  divergent validators (consensus − trust > 0.3, a weight-copying flag),
  active-but-unpaid miners. Markdown or JSON output, alert list included.
- `diff` — compare two snapshots: UIDs joined/left, top incentive movers,
  health-score change.
- `chain` — optional live probe of a public Subtensor RPC
  (`system_health`, `chain_getHeader`, `chain_getFinalizedHead`,
  `state_getRuntimeVersion`): peers, syncing, head block, spec version,
  per-method latency. Default endpoint is the public Finney entrypoint;
  override with `--endpoint` or `SUBNET_PULSE_RPC`.

## Quick start (zero install)

```bash
cd bittensor-hackathon
PYTHONPATH=src python3 -m subnet_pulse.cli analyze examples/snapshot-a.json
PYTHONPATH=src python3 -m subnet_pulse.cli analyze examples/snapshot-a.json --json
PYTHONPATH=src python3 -m subnet_pulse.cli diff examples/snapshot-a.json examples/snapshot-b.json
PYTHONPATH=src python3 -m subnet_pulse.cli chain          # needs network
PYTHONPATH=src python3 -m unittest discover -s tests      # 12 tests
```

Example fixtures in `examples/` are **synthetic and labelled as such** —
they demonstrate the pipeline offline; they are not live chain data.

## Snapshot schema

```json
{"netuid": 1, "block": 9700000, "captured_at": "2026-12-17T04:00:00Z",
 "neurons": [{"uid": 0, "hotkey": "5...", "stake": 123.4,
   "incentive": 0.01, "emission": 0.5, "trust": 0.9, "consensus": 0.8,
   "validator_permit": true, "active": true, "last_update": 9699900,
   "rank": 0.02}]}
```

Export a real snapshot with the Bittensor SDK on any machine that has it
(see `docs/export-snapshot.md`), then run `analyze` anywhere — the
analytics core has no SDK dependency, so it runs in CI, cron, or a
Telegram/Discord alert bot.

## Health score

Starts at 100; subtracts 30×(1−active_ratio), 20×stake HHI,
20×incentive HHI, up to 15 for stale share, up to 15 for divergent
validators. Deterministic: same snapshot, same score, auditable alerts.

## Roadmap to final submission

1. Live snapshot exporter wired to public RPC (no SDK) + scheduled watch mode.
2. Alert sinks (webhook/Telegram) and per-subnet history (SQLite).
3. Cross-subnet ranking report; validator weight-update latency tracking.

## Disclosure

Built from scratch during the hackathon (17 Dec 2026). No pre-existing
code. MIT licence.
