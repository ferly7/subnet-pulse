# Subnet Pulse

![Subnet Pulse logo](assets/logo.png)

**Read-only subnet health & anomaly CLI for Bittensor operators.**
Built for the 2026 Bittensor Global Hackathon — Track 2: Developer Tools
and Infrastructure (monitoring and analytics / performance evaluation).

Subnet owners, validators and miners currently eyeball explorers to answer
"is my subnet healthy, who stopped updating, and is stake/incentive
concentrating?" Subnet Pulse answers that deterministically from a
metagraph snapshot — no wallet, no keys, no signing, no paid API, Python
standard library only.

- Demo (checkpoint #2): https://youtu.be/a49narnKU1Y
- Live chain-probe evidence: [`docs/chain-probe-evidence.md`](docs/chain-probe-evidence.md)
- Final-submission checklist: [`FINAL-CHECKLIST.md`](FINAL-CHECKLIST.md)

## What it does

- `analyze` — health score (0–100 + letter grade, documented weights with
  per-component breakdown), active ratio, validator/miner counts,
  validator stake share, stake/incentive/emission concentration
  (HHI, Gini, top-1/top-5 share, medians), stale neurons (>7,200 blocks
  ≈ 24 h without update), divergent validators (consensus − trust > 0.3,
  a weight-copying flag), active-but-unpaid miners. Alerts carry severity
  (`critical` / `warning` / `info`). Markdown or JSON output.
- `diff` — compare two snapshots: UIDs joined/left, top incentive/stake/
  emission movers, health/active/validator deltas, and which alerts are
  new, resolved, or persistent.
- `validate` — strict snapshot validation (types, ranges, duplicate UIDs,
  non-finite numbers, last_update after snapshot block) with exact field
  paths in error messages.
- `chain` — optional live probe of a public Subtensor RPC
  (`system_health`, `chain_getHeader`, `chain_getFinalizedHead`,
  `state_getRuntimeVersion`): peers, syncing, head block, spec version,
  per-method latency. Default endpoint is the public Finney entrypoint;
  override with `--endpoint` or `SUBNET_PULSE_RPC`. Network failures are
  one clean error line, never a traceback.

## Quick start (zero install)

```bash
cd bittensor-hackathon
PYTHONPATH=src python3 -m subnet_pulse.cli analyze examples/snapshot-a.json
PYTHONPATH=src python3 -m subnet_pulse.cli analyze examples/snapshot-a.json --json
PYTHONPATH=src python3 -m subnet_pulse.cli diff examples/snapshot-a.json examples/snapshot-b.json
PYTHONPATH=src python3 -m subnet_pulse.cli validate examples/snapshot-a.json
cat examples/snapshot-a.json | PYTHONPATH=src python3 -m subnet_pulse.cli analyze - --json
PYTHONPATH=src python3 -m subnet_pulse.cli analyze examples/snapshot-a.json --fail-under 80 -o report.md
PYTHONPATH=src python3 -m subnet_pulse.cli chain          # needs network
PYTHONPATH=src python3 -m unittest discover -s tests      # 43 tests
```

`--fail-under SCORE` exits with code 2 when health drops below SCORE —
drop it into CI or cron as a subnet-health gate. `-o FILE` writes the
report to a file instead of stdout. `-` as the snapshot path reads stdin.

Example fixtures in `examples/` are **synthetic and labelled as such** —
they demonstrate the pipeline offline; they are not live chain data.
The `chain` probe output in `docs/chain-probe-evidence.md` **is** live
(20 Dec 2026: peers 129, not syncing, head block 9,762,542,
spec node-subtensor v600).

## Example output (real run on the synthetic fixture)

```
$ python3 -m subnet_pulse.cli analyze examples/snapshot-a.json
# Subnet Pulse — SN1 @ block 9700000

**Health score: 83.9/100 (grade B)**

| Metric | Value |
|---|---|
| neurons | 64 |
| active_ratio | 0.7812 |
| validators | 8 |
| validator_stake_share | 0.9541 |
| stake_hhi | 0.1883 |
| stake_top5_share | 0.8015 |
| incentive_hhi | 0.0212 |
| emission_hhi | 0.0204 |
| stale_neurons | 1 |
| divergent_validators | 1 |
... (full table in the CLI output)

## Score components (deductions from 100)
| activity | -6.56 |
| stake_concentration | -3.77 |
| incentive_concentration | -0.42 |
| emission_concentration | -0.2 |
| stale | -0.16 |
| divergent_validators | -5 |

## Alerts
- ⚠️ [warning] STAKE_CONCENTRATION top5=0.8015 (>0.80)
- ℹ️ [info] VALIDATOR_STAKE_DOMINANT validator_stake_share=0.9541 (>0.95)
- ⚠️ [warning] STALE_NEURONS count=1 uids=[60]
- ⚠️ [warning] DIVERGENT_VALIDATORS uids=[2] (consensus-trust>0.3)
```

`diff` on the two fixtures reports health 83.9 → 84.4 (Δ +0.5),
active 50 → 51, validators 8 → 8, UID 64 joined / 63 left, and
`STAKE_CONCENTRATION` resolved while `STALE_NEURONS` and
`DIVERGENT_VALIDATORS` persist.

## Architecture

```
snapshot JSON ──► core.Snapshot.from_dict (strict validation)
                      │
                      ├─► core.analyze()  metrics + alerts + score breakdown
                      ├─► core.diff()     deltas + alert transitions
                      └─► core.render_markdown()
public RPC ─────► rpc.chain_health()  read-only JSON-RPC, RpcError wrapping
cli.py            analyze | diff | validate | chain, exit codes 0/1/2
```

- `src/subnet_pulse/core.py` — analytics + validation, no I/O, no SDK.
- `src/subnet_pulse/rpc.py` — optional live probe, stdlib `urllib` only.
- `src/subnet_pulse/cli.py` — argparse front-end (stdin, `--output`,
  `--fail-under`).
- `tests/test_core.py` — 43 unit tests (math, validation, analyze, diff,
  CLI, RPC error handling).

The analytics core has no SDK dependency, so it runs in CI, cron, or a
Telegram/Discord alert bot. Export a real snapshot with the Bittensor SDK
on any machine that has it (see `docs/export-snapshot.md`), then run
`analyze` anywhere.

## Snapshot schema

```json
{"netuid": 1, "block": 9700000, "captured_at": "2026-12-17T04:00:00Z",
 "neurons": [{"uid": 0, "hotkey": "5...", "stake": 123.4,
   "incentive": 0.01, "emission": 0.5, "trust": 0.9, "consensus": 0.8,
   "validator_permit": true, "active": true, "last_update": 9699900,
   "rank": 0.02}]}
```

## Health score

Starts at 100; subtracts 30×(1−active_ratio), 20×stake HHI,
20×incentive HHI, 10×emission HHI, up to 10 for stale share, up to 10
for divergent validators. Grades: A ≥90, B ≥80, C ≥70, D ≥60, F <60.
Deterministic: same snapshot, same score, auditable alerts and breakdown.

## Track 2 fit (Developer Tools & Infrastructure)

| Track 2 ask | Subnet Pulse |
|---|---|
| Monitoring & analytics for subnet health | `analyze` health score/grade, concentration (HHI/Gini/top-share/medians), stale & divergent detection |
| Performance evaluation | `diff` deltas (health/active/validators), alert transitions, top movers |
| Real-time / live component | `chain` public-RPC probe, live-verified 20 Dec 2026 (evidence doc) |
| Developer tooling, easy adoption | Zero-install stdlib CLI, stdin/`--output`/`--fail-under` for CI & cron, strict `validate` |
| Open source + docs | MIT, this README, exporter doc, 43 tests |

## Pitch / go-to-market

Subnet teams lose emission quietly: a validator stops updating, stake
concentrates, weights get copied — and nobody notices until rewards dip.
Subnet Pulse turns one snapshot into a graded health verdict with named
alerts in under a second, free and offline. The open-source CLI is the
wedge for subnet owners, validators and miners; the paid layer later is
hosted watch mode — scheduled snapshots, per-subnet history, and
Telegram/webhook alerts when health crosses a threshold. No wallet ever
touches the tool, so teams can run it in CI with zero key risk.

## Roadmap

1. Live snapshot exporter wired to public RPC (no SDK) + scheduled watch mode.
2. Alert sinks (webhook/Telegram) and per-subnet history (SQLite).
3. Cross-subnet ranking report; validator weight-update latency tracking.

## Disclosure

Built from scratch during the hackathon (17 Dec 2026), matured
20 Dec 2026. No pre-existing code. MIT licence. Example fixtures are
synthetic; only the chain-probe evidence is live data.
