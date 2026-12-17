# Exporting a real metagraph snapshot

On a machine with the Bittensor SDK installed (`pip install bittensor`),
read-only, no wallet needed:

```python
import bittensor as bt, json
sub = bt.Subtensor(network="finney")
mg = sub.metagraph(netuid=1)
snap = {"netuid": 1, "block": int(mg.block),
        "neurons": [{"uid": int(u), "hotkey": mg.hotkeys[u],
                     "stake": float(mg.S[u]), "incentive": float(mg.I[u]),
                     "emission": float(mg.E[u]), "trust": float(mg.T[u]),
                     "consensus": float(mg.C[u]),
                     "validator_permit": bool(mg.validator_permit[u]),
                     "active": bool(mg.active[u]),
                     "last_update": int(mg.last_update[u]),
                     "rank": float(mg.R[u])} for u in range(mg.n)]}
json.dump(snap, open("snapshot.json", "w"), indent=1)
```

Then: `PYTHONPATH=src python3 -m subnet_pulse.cli analyze snapshot.json`

Note: field names follow the SDK metagraph object; verify against your
SDK version. This exporter is documented, not bundled, so the analytics
core stays dependency-free. Live-RPC snapshot export is roadmap item 1.
