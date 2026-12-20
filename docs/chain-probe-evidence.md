# Live chain-probe evidence (read-only)

Command: `PYTHONPATH=src python3 -m subnet_pulse.cli chain`
Endpoint: public Finney entrypoint `https://entrypoint-finney.opentensor.ai:443`
No wallet, no key, no signing, no fee — plain JSON-RPC reads
(`system_health`, `chain_getHeader`, `chain_getFinalizedHead`,
`state_getRuntimeVersion`).

## Run 1 — 20 Dec 2026 ~12:07 WIB (audit run)
- peers: 129
- is_syncing: false
- head block: 9,761,567
- spec: node-subtensor, version 600
- finalized head: readable

## Run 2 — 20 Dec 2026 15:22 WIB (08:22 UTC, maturation run)
```json
{
  "endpoint": "https://entrypoint-finney.opentensor.ai:443",
  "peers": 129,
  "is_syncing": false,
  "head_block": 9762542,
  "finalized_head": "0x0fece7b09da09990f847fb20714fbe3396a210f12821a37972a13e07abd9409a",
  "spec_name": "node-subtensor",
  "spec_version": 600
}
```
Note: the first attempt in run 2 hit a dropped connection on
`state_getRuntimeVersion`; the CLI reported it as one clean error line
(no traceback) and the immediate retry succeeded — that failure mode is
covered by the RpcError wrapping.

The example fixtures in `examples/` remain **synthetic and labelled as
such**; they are not live chain data. Only this probe output is live.
