"""Optional live chain-health probe against a public Subtensor RPC.

Read-only JSON-RPC (system_health / chain_getHeader /
chain_getFinalizedHead / state_getRuntimeVersion). No wallet, no key.
Default endpoint is the public Finney entrypoint; override with
--endpoint or SUBNET_PULSE_RPC. Fails gracefully offline.
"""
from __future__ import annotations
import json, os, time, urllib.request

DEFAULT = "https://entrypoint-finney.opentensor.ai:443"

def _call(endpoint: str, method: str, params=None, timeout: float = 10.0):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params or []}).encode()
    req = urllib.request.Request(endpoint, data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    if "error" in data:
        raise RuntimeError(f"{method}: {data['error']}")
    return data.get("result"), round((time.time() - t0) * 1000, 1)

def chain_health(endpoint: str | None = None, timeout: float = 10.0) -> dict:
    ep = endpoint or os.environ.get("SUBNET_PULSE_RPC", DEFAULT)
    health, ms1 = _call(ep, "system_health", timeout=timeout)
    header, ms2 = _call(ep, "chain_getHeader", timeout=timeout)
    finalized, ms3 = _call(ep, "chain_getFinalizedHead", timeout=timeout)
    version, ms4 = _call(ep, "state_getRuntimeVersion", timeout=timeout)
    head_block = int(header["number"], 16) if header and "number" in header else None
    return {"endpoint": ep, "peers": (health or {}).get("peers"),
            "is_syncing": (health or {}).get("isSyncing"),
            "head_block": head_block, "finalized_head": finalized,
            "spec_name": (version or {}).get("specName"),
            "spec_version": (version or {}).get("specVersion"),
            "latency_ms": {"system_health": ms1, "chain_getHeader": ms2,
                           "chain_getFinalizedHead": ms3,
                           "state_getRuntimeVersion": ms4}}
