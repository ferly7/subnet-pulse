# Pitch script — Subnet Pulse (~90 seconds)

1. **Problem (15s):** "Subnet teams lose emission quietly. A validator
   stops updating, stake concentrates, weights get copied — and nobody
   notices until rewards dip. Explorers show raw numbers, not a verdict."
2. **Product (30s):** "Subnet Pulse turns one metagraph snapshot into a
   graded health score with named alerts: stake, incentive and emission
   concentration via HHI, Gini and top-5 share; stale neurons; divergent
   validators; active-but-unpaid miners. Deterministic — same snapshot,
   same score, with a per-component breakdown you can audit."
3. **Proof (25s):** "Zero install, Python standard library only, no
   wallet and no keys. 43 unit tests pass. The chain probe is live:
   on 20 December 2026 it read the public Finney endpoint — 129 peers,
   not syncing, head block 9,762,542, spec version 600. Example
   fixtures are synthetic and labelled; we never dress them up as live."
4. **Use + GTM (20s):** "Run it in CI with --fail-under as a health gate,
   or in cron next to your validator. The CLI is free and open source;
   hosted watch mode with history and Telegram alerts is the paid layer.
   Repo: github.com/ferly7/subnet-pulse."
